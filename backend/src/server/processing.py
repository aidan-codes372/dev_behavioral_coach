import asyncio
import os
from pathlib import Path
from openai import AsyncOpenAI

from server.system_manager import SystemManager
from server.services.transcription_service import TranscriptionService
from server.services.splitting_transcription_service import SplittingTranscriptionService
from server.databases.repositories import InterviewRepository

async def process_interview(job_id: str, audio_path: str):
    """Process interview in background: transcribe -> split -> score -> report."""
    try:
        # Initialize services
        api_key = os.getenv("OPENAI_API_KEY")
        transcription_service = TranscriptionService(api_key=api_key)
        splitting_service = SplittingTranscriptionService(api_key=api_key, model='gpt-4o-mini')
        openai_client = AsyncOpenAI(api_key=api_key)

        # Create system manager
        system_manager = SystemManager(
            openai_client=openai_client,
            transcription_service=transcription_service,
            splitting_service=splitting_service
        )

        # Run pipeline (returns Report object)
        report = await system_manager.run(audio_path)

        if not report:
            raise Exception("Failed to generate report")

        # Set the interview_id to the job_id
        report.interview_id = job_id

        # Convert report to dict for storage
        report_dict = report.model_dump(mode="json")

        # Update database with completed report
        InterviewRepository.update_report(job_id, report_dict, status="complete")

    except Exception as e:
        # Update with error status
        error_report = {"error": str(e)}
        InterviewRepository.update_report(job_id, error_report, status="failed")
        raise
