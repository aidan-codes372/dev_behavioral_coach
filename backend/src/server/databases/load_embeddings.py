# gotta parse the documents in the interview bank into the database


import os
import re
from pathlib import Path
from openai import OpenAI
import psycopg2
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL")

'''
Algorithm:
- Import a library like frontmatter for markdown parsing.

for each file in questions folder and with type .md:
    - open the said .md file
    - category for all questions in file is the h1
    - open the said file
    - for any content under the subheader `Questions`
        - for question in questions:
            -  store question
            - store difficulty
            - store commonly_asked_at
            - sotre interviewer_looking_for
            - store source_file
            - store embedding
                - for embedding

'''

QUESTIONS_DIR = Path(__file__).resolve().parent.parent / "behavioral-interview-bank" / "source" / "questions"

CATEGORY_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
QUESTIONS_SECTION_RE = re.compile(r"^##\s+Questions\s*$(.*?)(?=^##\s+|\Z)", re.MULTILINE | re.DOTALL)
QUESTION_NUMBER_RE = re.compile(r"^\d+\.\s*")
DIFFICULTY_RE = re.compile(r"\*\*Difficulty\*\*:\s*(.+)")
COMMONLY_ASKED_RE = re.compile(r"\*\*Commonly asked at\*\*:\s*(.+)")
LOOKING_FOR_RE = re.compile(r"\*\*What the interviewer is looking for\*\*:\s*\n((?:^-.*\n?)+)", re.MULTILINE)


def parse_question_block(block: str, category: str, source_file: str) -> dict | None:
    """
    Takes the raw markdown text of one '### N. <question>' block plus its parent
    category and source filename, and returns a single row dict shaped like
    interview_bank_question (or None if the block is blank).
    Edge case not handled: a block missing one of the three bold fields
    (Difficulty / Commonly asked at / interviewer looking for) silently stores
    None/empty for that field instead of flagging the malformed source markdown.
    """
    block = block.strip()
    if not block:
        return None

    question = QUESTION_NUMBER_RE.sub("", block.splitlines()[0]).strip()

    difficulty_match = DIFFICULTY_RE.search(block)
    commonly_asked_match = COMMONLY_ASKED_RE.search(block)
    looking_for_match = LOOKING_FOR_RE.search(block)

    interviewer_looking_for = []
    if looking_for_match:
        for line in looking_for_match.group(1).splitlines():
            line = line.strip()
            if line.startswith("- "):
                interviewer_looking_for.append(line[2:].strip())

    return {
        "category": category,
        "question": question,
        "difficulty": difficulty_match.group(1).strip() if difficulty_match else None,
        "commonly_asked_at": commonly_asked_match.group(1).strip() if commonly_asked_match else None,
        "interviewer_looking_for": interviewer_looking_for,
        "source_file": source_file,
    }


def load_interview_bank_data():
    """
    Reads every .md file in QUESTIONS_DIR and returns a flat list of per-question
    row dicts, by finding each file's H1 category and Questions section and
    delegating each '### ' block within it to parse_question_block.
    Edge case not handled: a file with no H1 falls back to using its filename as
    the category, and a file with no (or a renamed) '## Questions' heading is
    silently skipped, contributing zero rows instead of raising.
    """
    rows = []

    for md_path in sorted(QUESTIONS_DIR.glob("*.md")):
        text = md_path.read_text(encoding="utf-8")

        category_match = CATEGORY_RE.search(text)
        category = category_match.group(1).strip() if category_match else md_path.stem

        section_match = QUESTIONS_SECTION_RE.search(text)
        if not section_match:
            continue

        for block in section_match.group(1).split("### ")[1:]:
            row = parse_question_block(block, category, md_path.name)
            if row:
                rows.append(row)

    return rows


'''
Algorithm
- get the question list
- for question in question list
-- metadata is going to be all the columns of a question
-- pass all the questions batch to the model below
-- use chatgpt model="text-embedding-3-small",
-- get embedding response
-- for indx, embedding
-- for insertion to database: content will be batch[indx], all columns, embedding will be the .embedding


'''
def generate_embeddings(batch_size=100):
    # Connect to Postgres
    conn = psycopg2.connect(
        host="localhost",
        port=5432,
        user="postgres",
        database="interview_bank"
    )
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT COUNT(*) FROM interview_bank_question")
        existing_count = cursor.fetchone()[0]
        if existing_count > 0:
            print(f"interview_bank_question already has {existing_count} rows — skipping (data is static).")
            return

        question_lst = load_interview_bank_data()

        # Process questions in batches
        for i in range(0, len(question_lst), batch_size):
            batch = question_lst[i:i + batch_size]
            batch_contents = [question['question'] for question in batch]

            # Create embeddings for the entire batch
            response = client.embeddings.create(
                model=EMBEDDING_MODEL,
                input=batch_contents
            )

            # Store each embedding with its metadata
            for j, embedding_data in enumerate(response.data):
                question = batch[j]
                embedding = embedding_data.embedding

                cursor.execute(
                    """INSERT INTO interview_bank_question
                       (category, question, difficulty, commonly_asked_at, interviewer_looking_for, source_file, embedding)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    (question['category'], question['question'], question['difficulty'],
                     question['commonly_asked_at'], question['interviewer_looking_for'],
                     question['source_file'], embedding)
                )
                print(f"Stored embedding for: {question['question'][:50]}...")

            print(f"Processed batch {i//batch_size + 1}/{(len(question_lst) + batch_size - 1)//batch_size}")

        conn.commit()
        print("All embeddings stored successfully!")

    except Exception as e:
        print("Error generating embeddings:", e)

    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    generate_embeddings()
