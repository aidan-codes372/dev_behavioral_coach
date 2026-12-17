class Interview:
  - status: Literal["Audio", "Transcribed", "Analyzed"]
  - interview_turns: list[InterviewTurn]
  - report: Report
  - import_audio_file(audio_file: IO[bytes]) -> None # to get the user's file in to the backend
  - get_interview_turns() -> list[InterviewTurn]


class Score:
  - interview_turn: InterviewTurn
  - dimension_scores: list[DimensionScore]
  - generate_score() -> None


class Dimension:
  - name: str
  - description: str
  - weight: float
  - active: bool


class DimensionScore:
  - score: Score
  - dimension: Dimension
  - value: int  # 1 | 3 | 5, per the fixed rubric scale


class InterviewBankClient:
  - connect_db() -> None
  - get_similar(embedding: list[float]) -> dict | None  # closest interview_bank row: category + criteria


class InterviewSetClient:
  - connect_db() -> None
  - get_similar(embedding: list[float], k: int) -> list[dict]  # top-k grounding Q&A pairs (v1.1)


class TranscriptionService:
  - transcribe(audio_file: IO[bytes]) -> str # using SpeechRecognition API library

class SplittingTranscriptionService:
  - client: Client(LLM)
  - split_transcription(text_file: str) -> list[InterviewTurn]


class InterviewTurn:
  - interview_answer: str
  - interview_question: str

  - category: str
  - score: Score


class Recommendation:
  - reports: list[Report]
  - report_repos: ReportRepository
  - give_recommendation(reports: list[Report], new_report: Report) -> dict # structured JSON, serialized into Recommendation.content
  - get_reports(user_id: str) -> list[Report]


class Client(LLM):
  - segment_transcript(transcript: str) -> dict # LLM splits transcript into Q&A turns, not speaker diarization
  - scoreAnswerForQuestion(prompt: Message) -> dict


class Report:
  -

class Messages:
  - formatter: TBD  # unclear whether this is a field (a format string/template) or a method — needs a decision

class ChatHistory:
  - history: list[Message]
  - add(message: Message) -> None
  - summarize(messages: list[Message]) -> Message # In case LLM context window becomes too large we need a way to summarize previous history


class SystemManager: # orchestrator — holds session state + external deps, coordinates the pipeline
  - client: LLMClient(OpenAI)
  - chat_history: ChatHistory
  - curr_interview: Interview
  - rag: RAG
  - user_repos: UserRepository
  - transcription_service: TranscriptionService
  - splitting_service: SplittingTranscriptionService
  # coordinates: transcription_service.transcribe(audio) -> splitting_service.split_transcription(text) -> rag.get_similar_Q&As/get_interviewer_intent -> system_prompt_manager.build_prompt(...) -> client.scoreAnswerForQuestion(prompt) -> chat_history.add(...)


class SystemPromptManager: # stateless builder — no fields, takes everything it needs as arguments
  - build_prompt(interview_turn: InterviewTurn, rag_output: dict, rubric: list[Dimension], chat_history: ChatHistory) -> Message


class RAG:
  - interview_bank_client: InterviewBankClient
  - interview_set_client: InterviewSetClient
  - get_similar_Q&As(interview_turns: list[InterviewTurn]) -> list[RetrievedTurn] # I am not sure how the model of data looks like in InterviewSet Database
  - get_interviewer_intent(question: str) -> tuple[str, str] # (category, intent)

class UserRepository: # Some of these are not necessary for initial MVP
  - connect_db() -> None
  - add_user(user_id: str) -> None
  - get_user(user_id: str) -> User
  - update_user(user_id: str, updates: dict) -> None
  - delete_user(user_id: str) -> None
