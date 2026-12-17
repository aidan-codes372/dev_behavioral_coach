from pydantic import BaseModel

from server.models.dimension import Dimension


class DimensionScore(BaseModel):
    dimension: Dimension
    value: int
    feedback: str
