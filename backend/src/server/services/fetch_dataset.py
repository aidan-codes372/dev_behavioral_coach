from datasets import load_dataset
from openai import OpenAI
import os
from dotenv import load_dotenv

load_dotenv()

# Software engineering relevant roles
SE_ROLES = {
    "Software Engineer",
    "Backend Engineer",
    "Frontend Engineer",
    "Full Stack Engineer",
    "Data Engineer",
    "DevOps Engineer",
}

KEEP_DIFFICULTIES = {"Medium", "Hard"}
MAX_DATASET_SIZE = 50000
EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_BATCH_SIZE = 100

print("Loading dataset...")
dataset = load_dataset("Ankshi/hr-interview-dataset")
print(f"Original size: {len(dataset['train']):,} rows")
print()

# Filter by SE roles and difficulty first
print("Applying keyword filters (SE roles + difficulty)...")
initial_filter = dataset["train"].filter(
    lambda row: (
        row["role"] in SE_ROLES
        and row["difficulty"] in KEEP_DIFFICULTIES
    )
)
print(f"After SE role + difficulty filter: {len(initial_filter):,} rows")
print()

# Limit to first MAX_DATASET_SIZE for efficiency
limited_data = list(initial_filter)[:MAX_DATASET_SIZE]
print(f"Limited to first {len(limited_data):,} rows for embedding")
print()

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Generate embeddings for texts
print(f"Generating embeddings using {EMBEDDING_MODEL}...")
filtered = []
total_cost = 0

for i in range(0, len(limited_data), EMBEDDING_BATCH_SIZE):
    batch = limited_data[i:i+EMBEDDING_BATCH_SIZE]

    # Skip empty rows
    batch_with_text = []
    batch_indices = []
    for idx, row in enumerate(batch):
        question_text = row.get("question", "") or ""
        answer_text = row.get("answer", "") or ""
        combined_text = f"{question_text} {answer_text}".strip()
        if combined_text:
            batch_with_text.append(combined_text)
            batch_indices.append(idx)

    if not batch_with_text:
        continue

    try:
        response = client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=batch_with_text
        )

        # Add embeddings to rows
        for j, (idx, embedding_obj) in enumerate(zip(batch_indices, response.data)):
            row = dict(batch[idx])
            row["embedding"] = embedding_obj.embedding
            filtered.append(row)

        # Estimate cost (text-embedding-3-small: $0.02 per 1M tokens)
        # Rough estimate: 1 token ≈ 4 chars
        chars_processed = sum(len(t) for t in batch_with_text)
        tokens_processed = chars_processed // 4
        cost = (tokens_processed / 1_000_000) * 0.02
        total_cost += cost

        progress = min(i + EMBEDDING_BATCH_SIZE, len(limited_data))
        print(f"  Processed: {progress:,} | Embedded: {len(filtered):,} | Est. cost: ${total_cost:.3f}")
    except Exception as e:
        print(f"  Error embedding batch {i//EMBEDDING_BATCH_SIZE}: {e}")
        continue

print()
print(f"Total embedded: {len(filtered):,} rows")
print(f"Estimated cost: ${total_cost:.3f}")
print(f"Reduction from original: {100 * (1 - len(filtered) / len(dataset['train'])):.1f}% smaller")
print()

# Show sample rows
print("Sample rows from filtered dataset (with embeddings):")
for i in range(min(2, len(filtered))):
    sample = filtered[i]
    embedding_dims = len(sample.get("embedding", []))
    print(f"\nRow {i+1} (embedding dims: {embedding_dims}):")
    print(f"  Role: {sample.get('role')}")
    print(f"  Difficulty: {sample.get('difficulty')}")
    q = sample.get('question', '')[:80]
    print(f"  Question: {q}..." if len(sample.get('question', '')) > 80 else f"  Question: {q}")