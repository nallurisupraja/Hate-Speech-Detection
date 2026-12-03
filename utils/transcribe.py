"""
transcribe.py
-------------
Converts an uploaded audio file to text using SpeechRecognition (Google
Web Speech API). Any input format pydub/ffmpeg can read (wav, mp3, m4a,
ogg, webm, flac) is first normalized to 16kHz mono WAV, since the
recognizer needs WAV/PCM input.

Note: transcription requires outbound internet access on the machine
running this app (the recognizer calls Google's public speech API) and
requires ffmpeg to be installed on the system for non-WAV formats.
"""

import os
import uuid

import speech_recognition as sr
from pydub import AudioSegment


class TranscriptionError(Exception):
    pass


def _to_wav(input_path: str, tmp_dir: str) -> str:
    ext = input_path.rsplit(".", 1)[-1].lower()
    if ext == "wav":
        return input_path

    audio = AudioSegment.from_file(input_path)
    audio = audio.set_channels(1).set_frame_rate(16000)
    wav_path = os.path.join(tmp_dir, f"{uuid.uuid4().hex}.wav")
    audio.export(wav_path, format="wav")
    return wav_path


def transcribe_audio_file(input_path: str, tmp_dir: str) -> str:
    """Return the best-guess transcript text for an uploaded audio file."""
    try:
        wav_path = _to_wav(input_path, tmp_dir)
    except Exception as exc:
        raise TranscriptionError(
            "Could not read that audio file. Make sure ffmpeg is installed "
            "and the file is a valid audio recording."
        ) from exc

    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(wav_path) as source:
            audio_data = recognizer.record(source)
    except Exception as exc:
        raise TranscriptionError("Could not read audio data from the file.") from exc
    finally:
        if wav_path != input_path and os.path.exists(wav_path):
            os.remove(wav_path)

    try:
        text = recognizer.recognize_google(audio_data)
    except sr.UnknownValueError as exc:
        raise TranscriptionError(
            "The audio could not be understood. Try a clearer recording."
        ) from exc
    except sr.RequestError as exc:
        raise TranscriptionError(
            "The speech-to-text service is unreachable right now. "
            "Check your internet connection and try again."
        ) from exc

    return text
