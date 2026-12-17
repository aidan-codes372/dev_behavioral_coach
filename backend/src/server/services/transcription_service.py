"""TranscriptionService — converts an uploaded interview audio file into transcript text."""

from __future__ import annotations
from pathlib import Path
from typing import IO

from openai import OpenAI


class TranscriptionService:
    """
    Wraps the OpenAI Whisper transcription endpoint to turn an interview audio
    file into raw transcript text. Takes an audio file (up to 45 minutes, per
    REQUIREMENTS.md) and returns the transcript as a string. Edge cases:
    unsupported/corrupt file format, silent or unintelligible audio, and audio
    exceeding the 45-minute limit.
    """

    ACCEPTED_FORMATS = ['mp4', 'wav', 'mp3']
    def __init__(self, api_key: str, model: str = "whisper-1") -> None:
        self.client: OpenAI = OpenAI(api_key= api_key)
        self.model: str = model

    def transcribe(self, audio_file: IO[bytes]) -> str:
        """Sends the audio file to Whisper and returns the transcript text."""
        print('Service began executing Transcription')
        extension = Path(audio_file.name).suffix.lstrip(".").lower()
        if extension not in self.ACCEPTED_FORMATS:
            raise ValueError(
                f"Unsupported audio format '.{extension}'. "
                f"Accepted formats: {self.ACCEPTED_FORMATS}"
            )

        transcription = self.client.audio.transcriptions.create(
            model=self.model, file=audio_file
        )
        return transcription.text
