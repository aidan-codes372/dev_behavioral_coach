"""LLM Client — the only class allowed to talk to the LLM provider directly."""

from __future__ import annotations

from openai import AsyncOpenAI


class LLMClient:
    """
    Thin wrapper around the OpenAI API — the only class allowed to call the LLM
    provider directly. Takes raw transcript text (segment_transcript), a batch
    of question strings (embed_questions), or an assembled prompt
    (score_answer_for_question) and returns raw JSON. Edge cases: API
    failures/timeouts, malformed non-JSON responses, and a dimension count
    that doesn't match the rubric.
    """

    def __init__(self, api_key: str, model: str = "gpt-4o", embedding_model: str | None = None) -> None:
        self.client: AsyncOpenAI = AsyncOpenAI(api_key=api_key)
        self.model: str = model
        self.embedding_model: str | None = embedding_model

    async def segment_transcript(self, transcript: str) -> dict:
        """LLM splits a transcript into interviewer/interviewee Q&A turns (no diarization)."""
        raise NotImplementedError

    async def embed_questions(self, questions: list[str]) -> list[list[float]]:
        """Embeds a batch of question strings in one call, preserving input order."""
        response = await self.client.embeddings.create(model=self.embedding_model, input=questions)
        return [item.embedding for item in response.data]

    async def score_answer_for_question(self, prompt) -> dict:
        """Sends an assembled prompt to the LLM, returns raw dimension-score JSON."""
        raise NotImplementedError
