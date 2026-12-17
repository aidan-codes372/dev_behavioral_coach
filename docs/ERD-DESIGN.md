
- Users
-- id(pk)
-- local_id (unique) — MVP identifier, client-generated, no login yet
-- name (further down the line with auth)
-- email (further down the line with auth)
-- pwd (further down the line with auth)

- Interviews
-- id(pk)
-- user_id(fk) NOT NULL

- InterviewTurn
-- id(pk)
-- questionTurn
-- answerTurn
-- category
-- interview_id(fk) NOT NULL

- Score
-- id(pk)
-- interview_turn_id(fk) NOT NULL UNIQUE (at most one Score per InterviewTurn)

- Dimension (reference table — the rubric's fixed dimensions, kept as data so scoring can change without a schema migration)
-- id(pk)
-- name
-- description
-- weight
-- active

- DimensionScore (join table — Score to Dimension is many-to-many: a Score has many dimension values (5 currently), and a Dimension is reused across every Score ever recorded)
-- id(pk)
-- score_id(fk) NOT NULL
-- dimension_id(fk) NOT NULL
-- value
-- UNIQUE(score_id, dimension_id)

- Recommendation
-- id(pk)
-- content: str

- Report
-- id(pk)
-- interview_id(fk) NOT NULL UNIQUE

- RecommendationReport (join table — Recommendation to Report is many-to-many because of versioning: a report can be referenced by more than one recommendation over time, and a recommendation is built from many reports)
-- id(pk)
-- recommendation_id(fk) NOT NULL
-- report_id(fk) NOT NULL

