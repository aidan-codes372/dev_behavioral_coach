# Behavioral Interview Coach — Requirements (MVP)

## 1. Overview
An application where a user uploads an audio recording of a behavioral tech interview.
The app transcribes it, evaluates each answer against a fixed rubric, and returns
per-question feedback plus an overall report. If the user has prior interviews, the
app also compares this session to their history and recommends what to focus on
practicing next.

## 2. Goals for MVP
- Accept a single audio upload containing one full interview (interviewer + interviewee).
- Transcribe and split the transcript into question/answer turns.
- Score every answer against a fixed, consistent rubric.
- Ground feedback using a curated interview question bank (and, in a later pass,
  a larger real-world Q&A dataset).
- Track history per user (no login) and surface improvement/regression over time.
- Recommend focus areas for the next week's practice.

## 3. Out of Scope for MVP
- Real accounts/auth or multi-device sync.
- Live/real-time coaching during the interview itself.
- Video input.
- Non-English audio/transcripts.
- Speaker diarization infrastructure (the LLM infers question/answer turns from
  the transcript instead).
- A scheduled/weekly cron job — the "practice for next week" recommendation is
  generated inline right after each interview is processed, not on a calendar trigger.
- Manual transcript correction/editing by the user.

## 4. User & Session Model
- No authentication for MVP. A client-generated local/session ID identifies the
  user and groups their interviews for history tracking.

## 5. Input Constraints & Validation
- One audio file = one interview per upload (user clicks to upload the file).
- Max audio length: 45 minutes.
- English only.
- Accepted formats: common audio formats such as `.mp3` / `.mp4` / `.wav`
  (exact list TBD, aligned to whichever transcription provider is chosen).
- Edge case: if the user uploads a non-audio/unsupported file type, reject it
  and tell them what formats are accepted rather than silently failing.

## 6. End-to-End Flow (Happy Path)
1. User uploads an audio file. Backend immediately returns a job/interview ID
   with status `processing` (see §8 — this is asynchronous, not a blocking call).
2. Backend transcribes the audio to text.
3. An LLM segments the transcript into interviewer-question / interviewee-answer
   turns (no diarization).
4. For each Q&A pair, **processed concurrently across all questions in the
   interview**: (RAG)
   a. Match the question against `interview_bank` → category tag + "what the
      interviewer is looking for" criteria.
   b. (v1.1) Semantic search `interview_dataset` → top-k similar real Q&A pairs
      as grounding examples.
      *(a) and (b) run concurrently with each other, not sequentially.)*
   c. LLM scores the answer against the 5 fixed rubric dimensions (§7) and
      writes short per-dimension feedback.
5. Backend aggregates all question scores into an overall interview report
   (per-dimension averages, overall score, weakest dimensions/categories).
6. Backend compares this report against the user's prior interview(s) on the
   same local ID → flags improved vs. still-weak dimensions/categories →
   produces a practice recommendation for the next week.
7. Job status updates to `complete`; client polls/fetches the full report.

## 7. Rubric (Scoring Model)
Every answer is scored on **5 fixed dimensions**, each rated **1 / 3 / 5**,
weighted equally (overall answer score = average of the 5):

| Dimension | What it measures |
|---|---|
| STAR structure | Clear Situation/Task/Action/Result shape |
| Specificity / quantified impact | Concrete details and measurable outcomes vs. vague generalities |
| Clarity & conciseness | Easy to follow, appropriately paced (not rambling, not too thin) |
| Relevance | Actually answers the question asked |
| Ownership / impact | Personal contribution is clear ("I" vs. "we") |

**Category** (one of the bank's 8 competencies — Leadership & Influence, Teamwork
& Collaboration, Problem Solving & Analytical, Communication, Adaptability &
Learning, Conflict Resolution, Time Management & Prioritization, Initiative &
Ownership) is recorded per question as metadata for reporting, but is **not**
itself scored — it's used to say things like "you're consistently weaker on
Conflict Resolution questions specifically."

## 8. Processing Model (Non-functional)
- **Asynchronous, job-based.** Upload returns immediately with a job/interview
  ID; the client polls (or checks back) for the completed report rather than
  holding one request open for the full pipeline.
- Expected interview size: ~5-8 Q&A pairs for a 45-minute interview.
- Soft, aspirational target: report ready within a few minutes of upload for a
  ~45-minute interview — not a committed SLA for MVP; to be validated once the
  pipeline is built.
- Retrieval must use an indexed vector store (not brute-force) so
  `interview_dataset`'s larger size doesn't materially slow lookups versus
  `interview_bank`.

## 9. RAG / Retrieval Sources
- `interview_bank` (curated, 220+ questions across 8 categories, MVP v1) —
  primary source for category + rubric criteria.
- `interview_dataset` (HuggingFace `Ankshi/hr-interview-dataset`, filtered to
  ~200k software-engineer-relevant rows, MVP v1.1) — supplementary grounding
  examples via semantic search. Deferred until the bank-only pipeline is
  validated end-to-end.

## 10. History & Progress Tracking
- Persisted per local ID: all past interviews, each with per-question scores
  (5 dimensions + category tag) and a timestamp.
- After each new interview, compare its per-dimension/per-category averages to
  prior history to identify: what improved, what's still weak, and what to
  practice next week.

## 11. Output / Report Contents
- **Per question**: transcribed question, transcribed answer, category tag,
  5 dimension scores (1/3/5) with short rationale each, overall answer score.
- **Overall interview report**: per-dimension average across all questions,
  overall interview score, weakest dimension(s)/category(ies).
- **History comparison**: dimensions/categories that improved, dimensions/
  categories still weak, next-week practice recommendation.
- Exact JSON response shape: TBD in `BACKEND_API.md`.

## 12. Open Items
- Exact supported audio file formats/max file size.
- Whether a hard processing-time SLA gets set once the pipeline is measured.
- Rubric dimension definitions above — confirm final wording.

## 13. Initial Validation Fixture
- For first end-to-end validation of the pipeline, use a ~3-minute mock
  interview with a known-correct transcription and an expected JSON output,
  to sanity-check transcription → segmentation → scoring → report generation
  before testing against longer, real interviews.
