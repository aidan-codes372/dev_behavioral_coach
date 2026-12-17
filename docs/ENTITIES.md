

## Entities for Backend

- Interview
--  status: Audio | Transcribed | Analyzed (State)
--  has many InterviewTurn
- InterviewTurn (one paired unit — replaces separate interviewQuestion/interviewAnswer lists so a question can't drift out of sync with its answer)
-- interviewQuestion — what the candidate was actually asked
-- interviewAnswer — what the candidate actually said
-- category tag (from Questions/Interview Bank)
-- 5 dimension scores (1/3/5 each)
- Users
- Questions (bank reference question — category, difficulty, criteria)

- RAG (retrieval only, scoped strictly to the two vector sources — no Postgres access)
-- depends on InterviewBankClient
-- depends on InterviewSetClient
-- matched bank category + "what interviewer is looking for" criteria (from Questions/Interview Bank Database)
-- retrievedQuestion (per grounding example, top-k from InterviewSet Database)
-- retrievedAnswer (per grounding example, top-k from InterviewSet Database)

- System Prompt Manager (orchestrator) — assembles rubric + RAG output + the current InterviewTurn into the prompt sent to the LLM client. No longer does retrieval itself.

- LLM client (OpenAI)
-- History of messages
-- Message (current)

- Report
-- belongs to one Interview
-- aggregates its InterviewTurns' scores

- Recommendation
-- has many Report (current interview's report + the relevant past reports it was derived from)
-- depends on ReportRepository to fetch past reports
-- long-term view: flags good habits still being followed and bad habits that have/haven't stopped

# Data Sources & Repositories/Clients
- Interview Bank Database — wrapped by InterviewBankClient (used only by RAG)
- InterviewSet Database — wrapped by InterviewSetClient (used only by RAG)
- Postgres database (Users, past interviews, reports) — wrapped by UserRepository (local-ID → user lookup, i.e. "auth" for MVP) and ReportRepository (past-Report lookup, used by Recommendation)


## Relationships
- Interview
-- has many InterviewTurn
-- has one Report
-- status: Audio | Transcribed | Analyzed (State)

- InterviewTurn
-- has one interviewQuestion
-- has one interviewAnswer
-- has one category tag
-- has 5 dimension scores

- RAG
-- depends on InterviewBankClient (vector, Interview Bank Database)
-- depends on InterviewSetClient (vector, InterviewSet Database)
-- does not touch Postgres/past reports — that's Recommendation's job, not RAG's

- Recommendation
-- has many Report
-- depends on ReportRepository (Postgres) to fetch past reports

- System Manager(orchestrator)
-- has LLM Client
-- has chatHistory
-- has currentInterview
-- depends on UserRepository to resolve the local ID → user (this is effectively all "auth" is for MVP)
-- coordinates the pipeline: RAG -> System Prompt Manager -> LLM client -> Recommendation
-- no longer holds raw DB connections directly — delegates to UserRepository / ReportRepository / InterviewBankClient / InterviewSetClient instead

- chatHistory
-- has many Messages of type users question, agent's answer, system prompt passed for styling etc

