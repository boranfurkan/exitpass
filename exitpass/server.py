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
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, Response, StreamingResponse
from pydantic import BaseModel

from . import gauntlet
from .agent import Bridge, RunState, run_cancellation
from .report import save_run
from .verify import _media_type, fetch_screenshot, verify_run

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
WEB = Path(__file__).resolve().parent / "web"
GAUNTLET_BASE = os.environ.get("GAUNTLET_BASE_URL", "https://boranfurkan.github.io/exitpass/").rstrip("/") + "/"
MAX_ACTIVE_RUNS = int(os.environ.get("EXITPASS_MAX_RUNS", "3"))  # free plan: 3 concurrent sessions
PROMPT_TIMEOUT_S = 600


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
        slot = {"event": threading.Event(), "value": None}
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
    return {"gauntlet_base": GAUNTLET_BASE, "brands": gauntlet.BRANDS}


class StartRequest(BaseModel):
    request: str
    url: str


@app.post("/api/runs")
def start(body: StartRequest) -> dict:
    parsed = urlparse(body.url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise HTTPException(400, "Enter a full website address, starting with https://")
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
