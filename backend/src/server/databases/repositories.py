import json
from datetime import datetime
from server.databases.database import get_db

class UserRepository:
    @staticmethod
    def get_or_create(user_id: str) -> dict:
        """Get user or create if doesn't exist."""
        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT user_id, created_at FROM users WHERE user_id = %s", (user_id,))
                user = cur.fetchone()

                if user:
                    return {"user_id": user[0], "created_at": user[1]}

                # Create new user
                cur.execute(
                    "INSERT INTO users (user_id) VALUES (%s) RETURNING user_id, created_at",
                    (user_id,)
                )
                user = cur.fetchone()
                return {"user_id": user[0], "created_at": user[1]}


class InterviewRepository:
    @staticmethod
    def create(job_id: str, user_id: str) -> dict:
        """Create new interview job."""
        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO interviews (job_id, user_id, status)
                       VALUES (%s, %s, 'processing')
                       RETURNING job_id, user_id, status, created_at""",
                    (job_id, user_id)
                )
                row = cur.fetchone()
                return {
                    "job_id": row[0],
                    "user_id": row[1],
                    "status": row[2],
                    "created_at": row[3]
                }

    @staticmethod
    def get(job_id: str) -> dict:
        """Get interview by job_id."""
        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """SELECT job_id, user_id, status, created_at, completed_at, report
                       FROM interviews WHERE job_id = %s""",
                    (job_id,)
                )
                row = cur.fetchone()
                if not row:
                    return None

                return {
                    "job_id": row[0],
                    "user_id": row[1],
                    "status": row[2],
                    "created_at": row[3],
                    "completed_at": row[4],
                    "report": row[5]
                }

    @staticmethod
    def update_report(job_id: str, report: dict, status: str = "complete") -> None:
        """Update interview with completed report."""
        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """UPDATE interviews
                       SET status = %s, report = %s, completed_at = CURRENT_TIMESTAMP
                       WHERE job_id = %s""",
                    (status, json.dumps(report), job_id)
                )

    @staticmethod
    def get_history(user_id: str) -> list:
        """Get all interviews for a user."""
        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """SELECT job_id, created_at, status, report -> 'overall_score' as overall_score
                       FROM interviews
                       WHERE user_id = %s
                       ORDER BY created_at DESC""",
                    (user_id,)
                )
                rows = cur.fetchall()
                return [
                    {
                        "job_id": row[0],
                        "created_at": row[1],
                        "status": row[2],
                        "overall_score": row[3]
                    }
                    for row in rows
                ]