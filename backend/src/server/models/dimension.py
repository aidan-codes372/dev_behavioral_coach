from typing import Literal

from pydantic import BaseModel

DimensionName = Literal[
    "STAR Structure",
    "Specificity & Impact",
    "Clarity & Conciseness",
    "Relevance",
    "Ownership",
]

class Dimension(BaseModel):
    name: DimensionName
    description: str
    weight: float
    active: bool

