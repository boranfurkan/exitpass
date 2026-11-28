"""ExitPass web app: start a cancellation, watch it live, answer the agent, get the evidence report.

Run: `python -m exitpass.server` then open http://127.0.0.1:8000
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import secrets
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
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response, StreamingResponse  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from . import gauntlet, gmail, voice  # noqa: E402
from .agent import Bridge, RunState, run_cancellation  # noqa: E402
from .discover import enrich, run_discovery  # noqa: E402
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
        slot = {"event": threading.Event(), "value": None, "kind": kind, "options": payload.get("options"),
                "question": payload.get("question"), "action": payload.get("action")}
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


FEE_RE = re.compile(r"\b(fee|fees|charge|charged|penalt)", re.I)


class PreapprovedBridge(WebBridge):
    """One-click mode: the user consented up front to decline every offer and confirm each cancellation.
    Money is still the user's call: any fee or charge is escalated to them."""

    def ask(self, question: str, options: list[str]) -> str:
        if FEE_RE.search(question) or any(re.search(r"\bpay\b", o, re.I) for o in options):
            return super().ask(question, options)
        choice = next((o for o in options if "cancel" in o.lower() and "keep" in o.lower()), None)
        choice = choice or next((o for o in options if "cancel" in o.lower()), options[0])
        self.emit("auto_decision", question=question, answer=choice)
        return f"{choice} (the user pre-authorised declining all offers)"

    def approve(self, action: str) -> tuple[bool, str]:
        self.emit("auto_approval", action=action)
        return True, ""


class Run:
    def __init__(self, request: str, url: str, bridge: Optional[WebBridge] = None, label: str = "") -> None:
        self.state = RunState(request=request, url=url)
        self.bridge = bridge or WebBridge()
        self.label = label
        self.queued = False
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


class DiscoveryRun(Run):
    def _work(self) -> None:
        def on_session(session: Any) -> None:
            self.session = session

        try:
            run_discovery(self.state.url, self.bridge, state=self.state, on_session=on_session)
            found = enrich(self.state.result or {}, GAUNTLET_BASE)
            self.state.verification = None
            self.bridge.emit("discovered", error=self.state.error, steps=self.state.steps, cost_usd=self.state.cost_usd, **found)
        finally:
            self.done = True


class GmailDiscoveryRun(Run):
    """Real inbox scan: read-only Gmail API, then Holo picks out the active subscriptions. Nothing is saved."""

    def __init__(self, token: str, email: str) -> None:
        super().__init__("Scan my Gmail for subscriptions", "gmail")
        self.token, self.email = token, email

    def _work(self) -> None:
        bridge = self.bridge
        try:
            bridge.emit("progress", text=f"Connected to Gmail as {self.email} (read-only)")
            bridge.emit("progress", text="Searching for receipts, renewals, invoices and trials from the last year…")

            def progress(kind: str, **data: Any) -> None:
                if kind == "found":
                    bridge.emit("progress", text=f"{data['count']} matching emails. Reading sender, subject and preview…")
                elif kind == "mail":
                    bridge.emit("mail", **data)

            messages = gmail.fetch_candidates(self.token, progress)
            bridge.emit("progress", text=f"Holo is reading {len(messages)} emails and picking out your active subscriptions…")
            scan = gmail.extract(messages)
            self.state.result = scan
            bridge.emit("discovered", source="gmail", account=self.email, read=len(messages), **enrich(scan, GAUNTLET_BASE))
        except Exception as exc:
            self.state.error = f"{type(exc).__name__}: {exc}"
            bridge.emit("error", message=f"Gmail scan failed: {self.state.error}")
            bridge.emit("discovered", source="gmail", account=self.email, error=self.state.error, **enrich({}, GAUNTLET_BASE))
        finally:
            self.done = True


class Bulk:
    """Cancel several subscriptions at once, keeping within the plan's concurrent-session limit."""

    def __init__(self, items: list[dict], preapproved: bool) -> None:
        self.id = uuid.uuid4().hex[:12]
        self.runs: list[Run] = []
        for item in items:
            bridge = PreapprovedBridge() if preapproved else WebBridge()
            request = "Cancel my subscription." + (" I don't want any offers, discounts, pauses or downgrades." if preapproved else "")
            run = Run(request, item["url"], bridge=bridge, label=item.get("service_name", ""))
            run.price = float(item.get("price_gbp_per_month") or 0)
            run.queued = True
            RUNS[run.state.run_id] = run
            self.runs.append(run)
        threading.Thread(target=self._schedule, daemon=True).start()

    def _schedule(self) -> None:
        for run in self.runs:
            while sum(1 for r in RUNS.values() if not r.done and not r.queued) >= MAX_ACTIVE_RUNS:
                time.sleep(2)
            run.queued = False
            run.thread.start()

    def summary(self) -> dict:
        cards = []
        for run in self.runs:
            s, pending = run.state, None
            for pid, slot in list(run.bridge.prompts.items()):
                if not slot["event"].is_set():
                    pending = {"prompt_id": pid, "kind": slot["kind"], "question": slot.get("question"),
                               "options": slot.get("options"), "action": slot.get("action")}
            ver = s.verification or {}
            phase = "queued" if run.queued else ("done" if run.done else ("waiting" if pending else "running"))
            cards.append({
                "run_id": s.run_id, "service": run.label, "price": run.price, "phase": phase, "steps": s.steps,
                "shot": len(s.screenshots) - 1, "patterns": [p["label"] for p in s.dark_patterns], "pending": pending,
                "overall": ver.get("overall"), "code": (s.result or {}).get("confirmation_code"),
                "access_until": (s.result or {}).get("access_until"), "agent_view_url": s.agent_view_url,
                "report_url": f"/api/runs/{s.run_id}/report" if run.report else None, "error": s.error,
                "auto": [e for e in run.bridge.events if e["kind"] in ("auto_decision", "auto_approval")][-3:],
            })
        cancelled = [c for c in cards if c["overall"] == "verified"]
        return {"cards": cards, "done": all(c["phase"] == "done" for c in cards),
                "cancelled": len(cancelled), "saved_monthly": round(sum(c["price"] for c in cancelled), 2),
                "patterns": sum(len(c["patterns"]) for c in cards)}


RUNS: dict[str, Run] = {}
BULKS: dict[str, Bulk] = {}
GMAIL_SESSIONS: dict[str, dict] = {}  # browser session id -> {token, email, expires}; memory only
OAUTH_STATES: dict[str, float] = {}
GMAIL_ON = gmail.enabled()
LOCAL_HOSTS = {"127.0.0.1:8000", "localhost:8000"}


def _gmail_allowed(request: Request) -> bool:
    """Gmail only for requests made on this machine: the public tunnel link stays demo-inbox-only,
    so strangers' email never passes through this server."""
    return GMAIL_ON and (not PUBLIC or request.headers.get("host", "") in LOCAL_HOSTS)
app = FastAPI(title="ExitPass")


def _run(run_id: str) -> Run:
    run = RUNS.get(run_id)
    if run is None:
        raise HTTPException(404, "Unknown run")
    return run


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return (WEB / "inbox.html").read_text()


@app.get("/single", response_class=HTMLResponse)
def single() -> str:
    return (WEB / "index.html").read_text()


@app.get("/api/config")
def config(request: Request) -> dict:
    return {"gauntlet_base": GAUNTLET_BASE, "brands": gauntlet.BRANDS, "voice": voice.enabled(), "public": PUBLIC,
            "infamy": {k: v["name"] for k, v in gauntlet.INFAMY.items()}, "gmail": _gmail_allowed(request)}


def _gmail_session(request: Request) -> Optional[dict]:
    session = GMAIL_SESSIONS.get(request.cookies.get("xp_sid", ""))
    if session and session["expires"] > time.time():
        return session
    return None


@app.get("/auth/google/start")
def google_start(request: Request) -> RedirectResponse:
    if not _gmail_allowed(request):
        raise HTTPException(403, "Gmail is available when you run ExitPass locally with Google OAuth configured.")
    state = secrets.token_urlsafe(24)
    OAUTH_STATES[state] = time.time()
    return RedirectResponse(gmail.auth_url(state))


@app.get("/auth/google/callback")
def google_callback(request: Request, state: str = "", code: str = "", error: str = "") -> RedirectResponse:
    if not _gmail_allowed(request) or OAUTH_STATES.pop(state, None) is None:
        return RedirectResponse("/?gmail=error")
    if error or not code:
        return RedirectResponse("/?gmail=denied")
    try:
        token = gmail.exchange_code(code)
        email = gmail.account_email(token["access_token"])
    except Exception:
        return RedirectResponse("/?gmail=error")
    sid = secrets.token_urlsafe(24)
    GMAIL_SESSIONS[sid] = {"token": token["access_token"], "email": email,
                           "expires": time.time() + int(token.get("expires_in", 3600)) - 60}
    response = RedirectResponse("/?gmail=connected")
    response.set_cookie("xp_sid", sid, httponly=True, samesite="lax", max_age=3600)
    return response


@app.get("/api/gmail/status")
def gmail_status(request: Request) -> dict:
    session = _gmail_session(request)
    return {"enabled": _gmail_allowed(request), "connected": bool(session), "email": session["email"] if session else None}


@app.post("/api/gmail/disconnect")
def gmail_disconnect(request: Request) -> Response:
    session = GMAIL_SESSIONS.pop(request.cookies.get("xp_sid", ""), None)
    if session:
        gmail.revoke(session["token"])
    response = Response(status_code=204)
    response.delete_cookie("xp_sid")
    return response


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
    if sum(1 for r in RUNS.values() if not r.done and not r.queued) >= MAX_ACTIVE_RUNS:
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


@app.get("/theme.css")
def theme() -> Response:
    return Response((WEB / "theme.css").read_text(), media_type="text/css")


@app.get("/inbox", response_class=HTMLResponse)
def inbox_page() -> str:
    return (WEB / "inbox.html").read_text()


class DiscoverRequest(BaseModel):
    source: str = "demo"


@app.post("/api/discover")
def discover(request: Request, body: Optional[DiscoverRequest] = None) -> dict:
    if body is not None and body.source == "gmail":
        session = _gmail_session(request)
        if not _gmail_allowed(request) or session is None:
            raise HTTPException(401, "Connect Gmail first.")
        run = GmailDiscoveryRun(session["token"], session["email"])
        RUNS[run.state.run_id] = run
        run.thread.start()
        return {"run_id": run.state.run_id}
    if len(RUNS) >= MAX_TOTAL_RUNS:
        raise HTTPException(429, "This demo has reached its run limit for today.")
    if sum(1 for r in RUNS.values() if not r.done and not r.queued) >= MAX_ACTIVE_RUNS:
        raise HTTPException(429, "Too many agents running right now. Try again in a minute.")
    run = DiscoveryRun("Scan my inbox for subscriptions", GAUNTLET_BASE + "mail.html")
    RUNS[run.state.run_id] = run
    run.thread.start()
    return {"run_id": run.state.run_id}


class BulkItem(BaseModel):
    service_name: str
    url: str
    price_gbp_per_month: Optional[float] = None


class BulkRequest(BaseModel):
    items: list[BulkItem]
    preapproved: bool = True


@app.post("/api/bulk")
def start_bulk(body: BulkRequest) -> dict:
    items = [i.model_dump() for i in body.items][:10]
    if not items:
        raise HTTPException(400, "Pick at least one subscription.")
    for item in items:
        if gauntlet.parse_gauntlet_url(item["url"]) is None or (PUBLIC and urlparse(item["url"]).netloc != urlparse(GAUNTLET_BASE).netloc):
            raise HTTPException(400, f"{item['service_name']}: this demo can only cancel ExitPass Gauntlet services.")
    if len(RUNS) + len(items) > MAX_TOTAL_RUNS:
        raise HTTPException(429, "This demo has reached its run limit for today.")
    bulk = Bulk(items, body.preapproved)
    BULKS[bulk.id] = bulk
    return {"bulk_id": bulk.id, "run_ids": [r.state.run_id for r in bulk.runs]}


@app.get("/api/bulk/{bulk_id}")
def bulk_status(bulk_id: str) -> dict:
    bulk = BULKS.get(bulk_id)
    if bulk is None:
        raise HTTPException(404, "Unknown batch")
    return bulk.summary()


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
