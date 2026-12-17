from pydantic import BaseModel

from server.models.interview_turn import InterviewTurn
from server.models.dimension_score import DimensionScore


class Score(BaseModel):
    interview_turn: InterviewTurn
    dimension_scores: list[DimensionScore]

    def generate_score(self) -> None:
        pass


class Scores(BaseModel):
    scores: list[Score]
