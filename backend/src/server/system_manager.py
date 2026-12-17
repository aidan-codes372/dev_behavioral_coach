"""SystemManager — the main orchestrator, coordinates the full interview pipeline."""

from __future__ import annotations

import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING
from openai import AsyncOpenAI

from server.databases.find_nearest_bank_question import find_nearest_bank_questions
import dotenv

from server.models.report import Report
from server.models.score import Scores
from server.services.transcription_service import TranscriptionService
from server.services.splitting_transcription_service import SplittingTranscriptionService

if TYPE_CHECKING:
    # Not stubbed yet — placeholders until their own files exist.
    from backend.chat_history import ChatHistory
    from backend.interview import Interview, InterviewTurn
    from backend.rag import RAG
    from backend.report import Report
    from backend.score import Score
    from backend.user_repository import UserRepository


class SystemManager:
    """
    Main orchestrator — holds the LLM client, chat history, RAG, user
    repository, and transcription/splitting services, and drives the pipeline
    end to end without doing retrieval, prompt formatting, or scoring itself.
    Takes a raw audio file and the resolved user, and produces a completed
    Report plus an updated Recommendation. Edge cases: failed/empty
    transcription, a turn with no matching answer, one turn's scoring failing
    without sinking the whole interview, and first-time users with no prior
    history to compare against.
    """

    def __init__(
        self,
        openai_client: AsyncOpenAI = None,
        chat_history: ChatHistory = None,
        rag: RAG = None,
        user_repos: UserRepository = None,
        transcription_service: TranscriptionService = None,
        splitting_service: SplittingTranscriptionService = None,
    ) -> None:
        self.openai_client = openai_client
        self.chat_history = chat_history
        self.curr_interview: Interview | None = None
        self.rag = rag
        self.user_repos = user_repos
        self.transcription_service = transcription_service
        self.splitting_service = splitting_service




    async def run(self, audio_path_str: str) -> Report:
        """
        Runs the full pipeline for one interview: transcribe -> segment -> score
        every turn concurrently -> aggregate into a Report.
        """
        audio_path = Path(audio_path_str)
        print(f"Processing: {audio_path}")

        with open(audio_path, "rb") as audio_file:
            transcription = self.transcription_service.transcribe(audio_file)

        if transcription:
            question_answer_pairs = self.splitting_service.split(transcription)

            # batch the questions
            embedding_response = await self.openai_client.embeddings.create(
                model=os.getenv("EMBEDDING_MODEL"),
                input=[qa_pair.question for qa_pair in question_answer_pairs]
            )
            embedded_questions = [item.embedding for item in embedding_response.data]

            similar_question_matches = find_nearest_bank_questions(embedded_questions)

            evaluation_items = []

            for qa_pair, similar_matches in zip(question_answer_pairs, similar_question_matches):
                evaluation_items.append({
                    "question": qa_pair.question,
                    "answer": qa_pair.answer,
                    "similar_bank_questions": similar_matches
                })

            response = await self.openai_client.responses.parse(
                model="gpt-4o-mini",
                input=[
                    {
                        "role": "system",
                        "content": """
            You are evaluating behavioral interview answers.

            For each interview question and answer:
            - use the retrieved similar bank questions as reference context
            - score the answer on EXACTLY these 5 dimensions, one DimensionScore each:
              1. STAR Structure: clear Situation / Task / Action / Result shape
              2. Specificity & Impact: concrete details and measurable outcomes vs. vague generalities
              3. Clarity & Conciseness: easy to follow, not rambling, not too thin
              4. Relevance: actually answers the question asked
              5. Ownership: the candidate's personal contribution is clear ("I" vs. "we")
            - score each dimension from 1 to 5
            - give one sentence of concise, actionable feedback per dimension
            - question categories (e.g. Conflict Resolution, Leadership) are NOT dimensions;
              never use them as dimension names

            Return one Score object per interview question, each with all 5 dimensions.
            """
                    },
                    {
                        "role": "user",
                        "content": str(evaluation_items)
                    }
                ],
                text_format=Scores
            )

            scores = response.output_parsed.scores

            # Aggregate scores into a Report
            report = Report.build(scores, similar_question_matches)
            print("\n=== REPORT ===")
            print(report.model_dump_json(indent=2))
            return report

        return None






    async def _score_turn(self, turn: InterviewTurn) -> Score:
        """
        Scores a single turn: RAG retrieval -> SystemPromptManager.build_prompt
        -> client.score_answer_for_question -> Score. Called concurrently for
        every turn in an interview (e.g. via asyncio.gather).
        """
        raise NotImplementedError


if __name__ == "__main__":
    dotenv.load_dotenv()
    transcription_service = TranscriptionService(api_key=os.getenv("OPENAI_API_KEY"))
    splitting_service = SplittingTranscriptionService(api_key=os.getenv("OPENAI_API_KEY"), model='gpt-5.6-luna')
    openai_client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    system_manager = SystemManager(openai_client=openai_client, transcription_service=transcription_service, splitting_service=splitting_service)
    asyncio.run(system_manager.run(interview=None))