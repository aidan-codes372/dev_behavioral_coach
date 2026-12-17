from datetime import datetime

from pydantic import BaseModel


class Report(BaseModel):
    interview_id: str
    timestamp: datetime

    # per dimension (5 total): name -> average score
    dimension_scores: dict[str, float]
    # per dimension: name -> list of feedback excerpts
    dimension_feedback: dict[str, list[str]]

    # per category (8 total): name -> average score
    category_scores: dict[str, float]

    # overall
    overall_score: float
    weakest_dimension: str
    weakest_category: str
    turn_count: int

    # per question: question, answer, category, score, dimension_scores, feedback
    turns: list[dict] = []

    @classmethod
    def build(cls, scores: list, bank_matches: list, interview_id: str = None) -> "Report":
        """
        Aggregates per-turn scores into per-dimension and per-category statistics,
        then returns a Report with overall score, weakest areas, etc.
        """
        dimension_scores_by_name = {}
        dimension_feedback_by_name = {}
        category_scores_by_name = {}
        turns = []

        for score, bank_match in zip(scores, bank_matches):
            category = bank_match["category"]

            turn_values = [ds.value for ds in score.dimension_scores]
            turns.append({
                "question": score.interview_turn.question,
                "answer": score.interview_turn.answer,
                "category": category,
                "overall_score": sum(turn_values) / len(turn_values),
                "dimension_scores": {ds.dimension.name: ds.value for ds in score.dimension_scores},
                "feedback": {ds.dimension.name: ds.feedback for ds in score.dimension_scores},
            })

            # Initialize category if not seen
            if category not in category_scores_by_name:
                category_scores_by_name[category] = []

            # Collect per-turn dimension scores and feedback
            for dim_score in score.dimension_scores:
                dim_name = dim_score.dimension.name

                if dim_name not in dimension_scores_by_name:
                    dimension_scores_by_name[dim_name] = []
                    dimension_feedback_by_name[dim_name] = []

                dimension_scores_by_name[dim_name].append(dim_score.value)
                dimension_feedback_by_name[dim_name].append(dim_score.feedback)

            # Collect per-turn category score (average of its dimensions for this turn)
            turn_dim_scores = [ds.value for ds in score.dimension_scores]
            category_scores_by_name[category].append(sum(turn_dim_scores) / len(turn_dim_scores))

        # Compute averages
        avg_dimension_scores = {
            name: sum(values) / len(values)
            for name, values in dimension_scores_by_name.items()
        }

        avg_category_scores = {
            name: sum(values) / len(values)
            for name, values in category_scores_by_name.items()
        }

        # Overall score (average of all dimension averages)
        overall_score = sum(avg_dimension_scores.values()) / len(avg_dimension_scores)

        # Weakest areas
        weakest_dimension = min(avg_dimension_scores, key=avg_dimension_scores.get)
        weakest_category = min(avg_category_scores, key=avg_category_scores.get)

        return cls(
            interview_id=interview_id or "mock-interview-1",
            timestamp=datetime.now(),
            dimension_scores=avg_dimension_scores,
            dimension_feedback=dimension_feedback_by_name,
            category_scores=avg_category_scores,
            overall_score=overall_score,
            weakest_dimension=weakest_dimension,
            weakest_category=weakest_category,
            turn_count=len(scores),
            turns=turns,
        )



