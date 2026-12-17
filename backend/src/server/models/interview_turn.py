from pydantic import BaseModel

class InterviewTurn(BaseModel):
    question: str
    answer: str
    #category: str but later
    #score:Score but later


    def __str__(self) -> str:
        return (
            f"Question: {self.question}\n"
            f"Answer: {self.answer}\n"
        )


class InterviewTurns(BaseModel):
    turns: list[InterviewTurn]


