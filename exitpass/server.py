"""ExitPass web app: start a cancellation, watch it live, answer the agent, get the evidence report.

Run: `python -m exitpass.server` then open http://127.0.0.1:8000
"""

from __future__ import annotations

import asyncio
import json
import os
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")  # before importing modules that read settings from the environment

from fastapi import FastAPI, HTTPException, Request  # noqa: E402
from fastapi.responses import FileResponse, HTMLResponse, Response, StreamingResponse  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from . import gauntlet, voice  # noqa: E402
from .agent import Bridge, RunState, run_cancellation  # noqa: E402
from .report import save_run  # noqa: E402
from .verify import _media_type, fetch_screenshot, verify_run  # noqa: E402

WEB = Path(__file__).resolve().parent / "web"
GAUNTLET_BASE = os.environ.get("GAUNTLET_BASE_URL", "https://boranfurkan.github.io/exitpass/").rstrip("/") + "/"
MAX_ACTIVE_RUNS = int(os.environ.get("EXITPASS_MAX_RUNS", "3"))  # free plan: 3 concurrent sessions
PROMPT_TIMEOUT_S = 600
# Public demo mode: the agent may only visit the ExitPass Gauntlet, and total usage is capped.
PUBLIC = os.environ.get("EXITPASS_PUBLIC") == "1"
MAX_TOTAL_RUNS = int(os.environ.get("EXITPASS_MAX_TOTAL_RUNS", "60" if PUBLIC else "100000"))
MAX_VOICE_CALLS = int(os.environ.get("EXITPASS_MAX_VOICE_CALLS", "800" if PUBLIC else "100000"))
MAX_AUDIO_BYTES = 3_000_000
_voice_calls = 0


class WebBridge(Bridge):
    """Events go to a list the SSE endpoint streams; questions block until the browser replies."""

    def __init__(self) -> None:
        self.events: list[dict] = []
        self.lock = threading.Lock()
        self.prompts: dict[str, dict] = {}
        self.closed = False

    def emit(self, kind: str, **data: Any) -> None:
        with self.lock:
            self.events.append({"i": len(self.events), "kind": kind, "t": time.time(), **data})

    def _wait(self, kind: str, payload: dict) -> Optional[Any]:
        prompt_id = uuid.uuid4().hex[:10]
        slot = {"event": threading.Event(), "value": None, "kind": kind, "options": payload.get("options")}
        self.prompts[prompt_id] = slot
        self.emit(kind, prompt_id=prompt_id, **payload)
        answered = slot["event"].wait(PROMPT_TIMEOUT_S)
        value = slot["value"] if answered else None
        self.emit("prompt_resolved", prompt_id=prompt_id, value=value, timed_out=not answered)
        return value

    def reply(self, prompt_id: str, value: Any) -> bool:
        slot = self.prompts.get(prompt_id)
        if slot is None or slot["event"].is_set():
            return False
        slot["value"] = value
        slot["event"].set()
        return True

    def ask(self, question: str, options: list[str]) -> str:
        value = self._wait("ask", {"question": question, "options": options})
        if isinstance(value, str) and value.strip():
            return value.strip()
        # No answer: stay with what the user originally asked for, which is cancelling.
        return next((o for o in options if "cancel" in o.lower()), options[0]) + " (no reply from the user; keep to the original request)"

    def approve(self, action: str) -> tuple[bool, str]:
        value = self._wait("approval", {"action": action})
        if not isinstance(value, dict):
            return False, "The user did not respond in time."
        return bool(value.get("approved")), str(value.get("reason") or "")


class Run:
    def __init__(self, request: str, url: str) -> None:
        self.state = RunState(request=request, url=url)
        self.bridge = WebBridge()
        self.session: Any = None
        self.report: Optional[Path] = None
        self.done = False
        self.thread = threading.Thread(target=self._work, daemon=True)

    def _work(self) -> None:
        def on_session(session: Any) -> None:
            self.session = session

        try:
            run_cancellation(self.state.request, self.state.url, self.bridge, state=self.state, on_session=on_session)
            self.bridge.emit("verifying")
            try:
                self.state.verification = verify_run(self.state)
            except Exception as exc:
                self.state.verification = {"overall": "unverified", "detection": None,
                                           "checks": [{"name": "Verification", "status": "unclear", "detail": str(exc)}]}
            try:
                self.report = save_run(self.state) / "report.html"
            except Exception as exc:
                self.bridge.emit("error", message=f"Could not write the report: {exc}")
            s = self.state
            self.bridge.emit(
                "done",
                result=s.result, verification=s.verification, error=s.error, steps=s.steps, cost_usd=s.cost_usd,
                duration_s=round((s.finished_at or time.time()) - s.started_at), dark_patterns=len(s.dark_patterns),
                decisions=s.decisions, report_url=f"/api/runs/{s.run_id}/report" if self.report else None,
            )
        finally:
            self.done = True


RUNS: dict[str, Run] = {}
app = FastAPI(title="ExitPass")


def _run(run_id: str) -> Run:
    run = RUNS.get(run_id)
    if run is None:
        raise HTTPException(404, "Unknown run")
    return run


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (WEB / "index.html").read_text()


@app.get("/api/config")
def config() -> dict:
    return {"gauntlet_base": GAUNTLET_BASE, "brands": gauntlet.BRANDS, "voice": voice.enabled(), "public": PUBLIC,
            "infamy": {k: v["name"] for k, v in gauntlet.INFAMY.items()}}


def _spend_voice_call() -> None:
    global _voice_calls
    if not voice.enabled():
        raise HTTPException(503, "Voice is not configured")
    if _voice_calls >= MAX_VOICE_CALLS:
        raise HTTPException(429, "The voice budget for this demo is used up")
    _voice_calls += 1


class SpeakRequest(BaseModel):
    text: str


@app.post("/api/tts")
def speak(body: SpeakRequest) -> Response:
    _spend_voice_call()
    try:
        return Response(voice.tts(body.text), media_type="audio/mpeg")
    except Exception as exc:
        raise HTTPException(502, f"Voice service error: {exc}")


async def _read_audio(request: Request) -> tuple[bytes, str]:
    audio = await request.body()
    if not audio or len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(400, "Send a short voice clip (under 3 MB)")
    return audio, request.headers.get("content-type", "audio/webm")


@app.post("/api/stt")
async def transcribe(request: Request) -> dict:
    _spend_voice_call()
    audio, ctype = await _read_audio(request)
    try:
        return {"text": await asyncio.to_thread(voice.stt, audio, ctype)}
    except Exception as exc:
        raise HTTPException(502, f"Voice service error: {exc}")


@app.post("/api/runs/{run_id}/voice/{prompt_id}")
async def voice_reply(run_id: str, prompt_id: str, request: Request) -> dict:
    """Answer the agent's question or approval request by voice."""
    run = _run(run_id)
    slot = run.bridge.prompts.get(prompt_id)
    if slot is None or slot["event"].is_set():
        raise HTTPException(409, "That question was already answered.")
    _spend_voice_call()
    audio, ctype = await _read_audio(request)
    try:
        transcript = await asyncio.to_thread(voice.stt, audio, ctype)
    except Exception as exc:
        raise HTTPException(502, f"Voice service error: {exc}")
    if slot["kind"] == "ask":
        choice = voice.match_option(transcript, slot["options"] or [])
        value = choice
    else:
        decision = voice.match_approval(transcript)
        value = None if decision is None else {"approved": decision, "reason": "" if decision else f'The user said: "{transcript}"'}
    if value is not None:
        run.bridge.reply(prompt_id, value)
    return {"transcript": transcript, "value": value}


class StartRequest(BaseModel):
    request: str
    url: str


@app.post("/api/runs")
def start(body: StartRequest) -> dict:
    parsed = urlparse(body.url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise HTTPException(400, "Enter a full website address, starting with https://")
    if PUBLIC and gauntlet.parse_gauntlet_url(body.url.strip()) is None or (
            PUBLIC and parsed.netloc != urlparse(GAUNTLET_BASE).netloc):
        raise HTTPException(400, "This public demo runs on the ExitPass Gauntlet only. Shuffle one, or clone the repo to run ExitPass anywhere.")
    if len(RUNS) >= MAX_TOTAL_RUNS:
        raise HTTPException(429, "This demo has reached its run limit for today. Watch the replays in the README.")
    if sum(1 for r in RUNS.values() if not r.done) >= MAX_ACTIVE_RUNS:
        raise HTTPException(429, "Too many cancellations running at once. Try again in a minute.")
    run = Run(body.request.strip() or "Cancel my subscription.", body.url.strip())
    RUNS[run.state.run_id] = run
    run.thread.start()
    return {"run_id": run.state.run_id}


@app.get("/api/runs/{run_id}/events")
async def events(run_id: str) -> StreamingResponse:
    run = _run(run_id)

    async def stream():
        index, last_beat = 0, time.time()
        while True:
            batch = run.bridge.events[index:]
            for event in batch:
                yield f"data: {json.dumps(event, default=str)}\n\n"
            index += len(batch)
            if run.done and index >= len(run.bridge.events):
                break
            if time.time() - last_beat > 15:
                yield ": keep-alive\n\n"
                last_beat = time.time()
            await asyncio.sleep(0.25)

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@app.get("/api/runs/{run_id}/poll")
def poll(run_id: str, since: int = -1) -> dict:
    """Polling alternative to the SSE stream; works through any proxy or tunnel that buffers streams."""
    run = _run(run_id)
    events = run.bridge.events[since + 1:]
    return {"events": events, "done": run.done and since + 1 + len(events) >= len(run.bridge.events)}


class Reply(BaseModel):
    prompt_id: str
    value: Any


@app.post("/api/runs/{run_id}/reply")
def reply(run_id: str, body: Reply) -> dict:
    if not _run(run_id).bridge.reply(body.prompt_id, body.value):
        raise HTTPException(409, "That question was already answered.")
    return {"ok": True}


@app.get("/api/runs/{run_id}/screenshots/{n}")
def screenshot(run_id: str, n: int) -> Response:
    shots = _run(run_id).state.screenshots
    if n < 0 or n >= len(shots):
        raise HTTPException(404, "No such screenshot")
    data = fetch_screenshot(shots[n])
    return Response(data, media_type=_media_type(data), headers={"Cache-Control": "max-age=3600"})


@app.get("/api/runs/{run_id}/report")
def report(run_id: str) -> FileResponse:
    run = _run(run_id)
    if run.report is None or not run.report.exists():
        raise HTTPException(404, "The report is not ready yet")
    return FileResponse(run.report, media_type="text/html")


@app.post("/api/runs/{run_id}/stop")
def stop(run_id: str) -> dict:
    run = _run(run_id)
    for prompt_id in list(run.bridge.prompts):
        run.bridge.reply(prompt_id, None)
    if run.session is not None:
        try:
            run.session.cancel()
        except Exception as exc:
            raise HTTPException(502, f"Could not stop the session: {exc}")
    return {"ok": True}


def main() -> None:
    import uvicorn

    if not os.environ.get("HAI_API_KEY"):
        raise SystemExit("HAI_API_KEY is not set (put it in .env).")
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8000")))


if __name__ == "__main__":
    main()
