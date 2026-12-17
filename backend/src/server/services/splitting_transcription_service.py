from openai import OpenAI

from server.models.interview_turn import InterviewTurn, InterviewTurns


class SplittingTranscriptionService:
    def __init__(self, api_key: str, model: str) -> None:
        self.client: OpenAI = OpenAI(api_key=api_key)
        self.model: str = model

    def split(self, text_file) -> list[InterviewTurn]:
        response = self.client.responses.parse(
            model=self.model,
            input=[
                {"role": "system", "content": "Extract the question and answer pairs from this text"},
                {
                    "role": "user",
                    "content": text_file,
                },
            ],
            text_format=InterviewTurns,
        )
        return response.output_parsed.turns
