"""Validates TranscriptionService against the known-correct mock interview transcript."""

import os
from pathlib import Path

from dotenv import load_dotenv

from server.services.transcription_service import TranscriptionService

BACKEND_ROOT = Path(__file__).resolve().parent.parent
AUDIO_PATH = BACKEND_ROOT / "src" / "backend" / "mock_behavioral_interview.wav"
TRANSCRIPT_PATH = BACKEND_ROOT / "src" / "mock_behavioral_transcript.txt"


def test_transcribe_matches_mock_transcript() -> None:
    load_dotenv()
    service = TranscriptionService(api_key=os.getenv("OPENAI_API_KEY"))

    with open(AUDIO_PATH, "rb") as audio_file:
        transcription = service.transcribe(audio_file)

    expected = TRANSCRIPT_PATH.read_text().strip()
    assert transcription.strip() == expected, (
        f"Transcription did not match mock_behavioral_transcript.txt.\n"
        f"Got:      {transcription!r}\n"
        f"Expected: {expected!r}"
    )


if __name__ == "__main__":
    test_transcribe_matches_mock_transcript()
    print("PASSED: transcription matches mock_behavioral_transcript.txt")
