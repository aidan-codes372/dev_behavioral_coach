import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

_FIND_NEAREST_QUERY = """
    SELECT category, question, difficulty, commonly_asked_at,
           interviewer_looking_for, source_file
    FROM interview_bank_question
    ORDER BY embedding <=> %s::vector
    LIMIT 1
"""


def _connect():
    return psycopg2.connect(
        host="localhost",
        port=5432,
        user="postgres",
        database="interview_bank",
    )


def _row_to_dict(row) -> dict:
    category, question, difficulty, commonly_asked_at, interviewer_looking_for, source_file = row
    return {
        "category": category,
        "question": question,
        "difficulty": difficulty,
        "commonly_asked_at": commonly_asked_at,
        "interviewer_looking_for": interviewer_looking_for,
        "source_file": source_file,
    }


def find_nearest_bank_question(embedding: list[float]) -> dict | None:
    """
    Takes a single query embedding (e.g. an interviewee's transcribed question,
    embedded with the same EMBEDDING_MODEL as the bank) and returns the closest
    interview_bank_question row by pgvector cosine distance (<=>), or None if
    the table is empty.
    Edge case not handled: ties in distance are broken arbitrarily by whatever
    order Postgres returns them in, since there's no secondary sort key.
    """
    conn = _connect()
    cursor = conn.cursor()

    try:
        cursor.execute(_FIND_NEAREST_QUERY, (embedding,))
        row = cursor.fetchone()
        return _row_to_dict(row) if row else None
    finally:
        cursor.close()
        conn.close()


def find_nearest_bank_questions(embeddings: list[list[float]]) -> list[dict | None]:
    """
    Takes a batch of query embeddings (one interview's worth of transcribed
    questions, all embedded with the same EMBEDDING_MODEL as the bank) and
    returns the closest interview_bank_question row per embedding, in the same
    order as the input, over a single reused connection — callers never open a
    connection themselves.
    Edge case not handled: one embedding's lookup failing (bad vector, DB error
    mid-batch) isn't isolated from the rest — the whole batch raises rather
    than returning partial results with a None/error marker for that position.
    """
    conn = _connect()
    cursor = conn.cursor()

    try:
        matches = []
        for embedding in embeddings:
            cursor.execute(_FIND_NEAREST_QUERY, (embedding,))
            row = cursor.fetchone()
            matches.append(_row_to_dict(row) if row else None)
        return matches
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    from openai import OpenAI

    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    test_question = "Tell me about a time you disagreed with a teammate's technical approach."

    response = client.embeddings.create(
        model=os.getenv("EMBEDDING_MODEL"),
        input=[test_question],
    )
    match = find_nearest_bank_question(response.data[0].embedding)
    print(f"Query: {test_question}\n")
    print(match)
