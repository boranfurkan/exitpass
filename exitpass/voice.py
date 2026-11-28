"""Voice for ExitPass, powered by ElevenLabs: it speaks its questions, and you can answer by voice.

Hands-free matters here: the people most trapped in subscriptions are often the ones who struggle most
with fiddly websites, like older users or blind and low-vision users.
"""

from __future__ import annotations

import hashlib
import os
import re
import threading
from typing import Optional

import httpx

API = "https://api.elevenlabs.io/v1"
VOICE_ID = os.environ.get("ELEVENLABS_VOICE_ID", "Xb7hH8MSUJpSbSDYk0k2")  # "Alice", clear British voice
TTS_MODEL = os.environ.get("ELEVENLABS_TTS_MODEL", "eleven_flash_v2_5")
STT_MODEL = os.environ.get("ELEVENLABS_STT_MODEL", "scribe_v2")
MAX_TTS_CHARS = 500

_tts_cache: dict[str, bytes] = {}
_lock = threading.Lock()


def enabled() -> bool:
    return bool(os.environ.get("ELEVENLABS_API_KEY"))


def _key() -> str:
    return os.environ["ELEVENLABS_API_KEY"]


def tts(text: str) -> bytes:
    """MP3 audio for `text` (cached, so repeated phrases cost nothing)."""
    text = " ".join(text.split())[:MAX_TTS_CHARS]
    digest = hashlib.sha1(f"{VOICE_ID}|{TTS_MODEL}|{text}".encode()).hexdigest()
    with _lock:
        if digest in _tts_cache:
            return _tts_cache[digest]
    response = httpx.post(
        f"{API}/text-to-speech/{VOICE_ID}",
        params={"output_format": "mp3_44100_128"},
        headers={"xi-api-key": _key()},
        json={"text": text, "model_id": TTS_MODEL},
        timeout=30,
    )
    response.raise_for_status()
    with _lock:
        _tts_cache[digest] = response.content
    return response.content


def stt(audio: bytes, content_type: str = "audio/webm") -> str:
    """Transcribe a short voice clip."""
    ext = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/mpeg": "mp3", "audio/wav": "wav"}.get(
        content_type.split(";")[0].strip(), "webm")
    response = httpx.post(
        f"{API}/speech-to-text",
        headers={"xi-api-key": _key()},
        data={"model_id": STT_MODEL},
        files={"file": (f"clip.{ext}", audio, content_type)},
        timeout=60,
    )
    response.raise_for_status()
    return (response.json().get("text") or "").strip()


_YES = {"yes", "yeah", "yep", "approve", "approved", "confirm", "sure", "ok", "okay", "go", "proceed"}
_NO = {"no", "nope", "don't", "dont", "stop", "deny", "wait", "not", "cancel that"}


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower())


def match_option(transcript: str, options: list[str]) -> Optional[str]:
    """Map a spoken answer to one of the card's options, or None if it's unclear."""
    said = _words(transcript)
    if not said:
        return None
    joined = " ".join(said)
    for option in options:  # exact or near-exact phrase
        if " ".join(_words(option)) in joined:
            return option
    keep_words = {"keep", "continue", "cancel", "cancelling", "canceling", "leave", "decline", "refuse"}
    accept_words = {"accept", "take", "deal", "stay", "claim"}
    scores = []
    for option in options:
        opt = set(_words(option))
        score = len(opt & set(said))
        if opt & {"cancelling", "canceling", "cancel", "keep"} and set(said) & keep_words:
            score += 2
        if opt & {"accept", "offer"} and set(said) & accept_words:
            score += 2
        scores.append((score, option))
    scores.sort(key=lambda s: s[0], reverse=True)
    if scores and scores[0][0] > 0 and (len(scores) == 1 or scores[0][0] > scores[1][0]):
        return scores[0][1]
    return None


def match_approval(transcript: str) -> Optional[bool]:
    said = set(_words(transcript))
    no = bool(said & _NO) or "don't" in transcript.lower()
    yes = bool(said & _YES) or "go ahead" in transcript.lower()
    if yes and not no:
        return True
    if no and not yes:
        return False
    return None
