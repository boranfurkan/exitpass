"""ExitPass agent: cancel a subscription through the company's own website, with the user in control.

The agent runs in H's cloud browser (Agents API). Custom tools run in this process and connect it to
the user (`ask_user`, `request_approval`) and to the evidence trail (`log_dark_pattern`,
`record_confirmation`). A `Bridge` decides how the user is reached: terminal, web UI, or auto-pilot.
"""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

from hai_agents import Agent, AnswerValidationError, BrowserMode_Visual, Client, Environment_Web, tool

from .prompts import INSTRUCTIONS, TASK

PatternType = Literal[
    "hidden_cancel_path",
    "retention_offer",
    "confirmshaming",
    "forced_action",
    "preselected_option",
    "misdirection",
    "false_urgency",
    "channel_switch",
    "hidden_fee",
    "other",
]

PATTERN_LABELS = {
    "hidden_cancel_path": "Hidden cancel path",
    "retention_offer": "Retention offer",
    "confirmshaming": "Confirmshaming",
    "forced_action": "Forced action",
    "preselected_option": "Preselected option",
    "misdirection": "Misdirection",
    "false_urgency": "False urgency",
    "channel_switch": "Channel switch",
    "hidden_fee": "Hidden fee",
    "other": "Other",
}

# Custom tools: their calls are ours to show as decisions, not as browser actions.
CUSTOM_TOOLS = {"ask_user", "request_approval", "log_dark_pattern", "record_confirmation"}


# Note: no field may be called `outcome`; the platform reserves it and strips it from the answer.
class ExitResult(BaseModel):
    status: Literal["cancelled", "not_cancelled", "blocked"]
    service_name: str
    confirmation_code: Optional[str] = Field(None, description="Exactly as shown on screen.")
    access_until: Optional[str] = Field(None, description="Date access ends, as shown on screen.")
    account_status_text: str = Field("", description="The status line on the account page, quoted verbatim.")
    summary: str = Field(description="At most two short sentences for the user. Dark patterns are already logged; don't list them.")


class Bridge:
    """How the agent reaches the user and reports progress. Subclass for each surface."""

    def emit(self, kind: str, **data: Any) -> None:  # progress events for the UI / terminal
        pass

    def ask(self, question: str, options: list[str]) -> str:
        raise NotImplementedError

    def approve(self, action: str) -> tuple[bool, str]:
        raise NotImplementedError


class AutoBridge(Bridge):
    """Non-interactive: always keeps cancelling and approves. For tests and unattended demos."""

    def __init__(self, verbose: bool = True) -> None:
        self.verbose = verbose

    def emit(self, kind: str, **data: Any) -> None:
        if self.verbose and kind not in {"screenshot", "metrics"}:
            print(f"  [{kind}] {data}", flush=True)

    def ask(self, question: str, options: list[str]) -> str:
        choice = next((o for o in options if "cancel" in o.lower() and "keep" in o.lower()), None)
        choice = choice or next((o for o in options if "cancel" in o.lower()), options[0])
        if self.verbose:
            print(f"  [auto-answer] {question} -> {choice}", flush=True)
        return choice

    def approve(self, action: str) -> tuple[bool, str]:
        if self.verbose:
            print(f"  [auto-approve] {action}", flush=True)
        return True, ""


@dataclass
class RunState:
    request: str
    url: str
    run_id: str = field(default_factory=lambda: time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:12])
    session_id: Optional[str] = None
    agent_view_url: Optional[str] = None
    status: str = "starting"  # starting | running | waiting_for_user | finished | failed
    screenshots: list[str] = field(default_factory=list)
    dark_patterns: list[dict] = field(default_factory=list)
    decisions: list[dict] = field(default_factory=list)
    actions: list[dict] = field(default_factory=list)
    confirmation: Optional[dict] = None
    result: Optional[dict] = None
    session_status: Optional[str] = None
    agent_outcome: Optional[str] = None
    error: Optional[str] = None
    steps: int = 0
    cost_usd: Optional[float] = None
    started_at: float = field(default_factory=time.time)
    finished_at: Optional[float] = None
    verification: Optional[dict] = None

    def to_dict(self) -> dict:
        return asdict(self)


def build_tools(state: RunState, bridge: Bridge) -> list:
    lock = threading.Lock()

    @tool
    def ask_user(question: str, options: list[str]) -> str:
        """Ask the user to make a decision only they can make, such as accepting a retention offer, a pause or a downgrade instead of cancelling. `question` must quote the offer exactly as shown on screen. `options` are 2 to 4 short choices, e.g. ["Keep cancelling", "Accept the offer"]. Returns the option the user picked."""
        options = [o for o in (options or []) if str(o).strip()] or ["Keep cancelling", "Accept the offer"]
        state.status = "waiting_for_user"
        answer = bridge.ask(question, options)
        state.status = "running"
        with lock:
            state.decisions.append({"type": "ask", "question": question, "options": options, "answer": answer, "t": time.time()})
        return f"The user chose: {answer}"

    @tool
    def request_approval(action: str) -> str:
        """Request the user's approval before an irreversible click, above all the final button that confirms the cancellation. `action` says exactly which button you will click and what it does. Returns "APPROVED" or "DENIED: <reason>". Never click the irreversible button unless this returned APPROVED."""
        state.status = "waiting_for_user"
        approved, reason = bridge.approve(action)
        state.status = "running"
        with lock:
            state.decisions.append({"type": "approval", "action": action, "approved": approved, "reason": reason, "t": time.time()})
        return "APPROVED" if approved else f"DENIED: {reason or 'the user did not approve this step'}"

    @tool
    def log_dark_pattern(pattern: PatternType, evidence: str) -> str:
        """Record a dark pattern visible on the current screen, right when you see it. `pattern` is its type. `evidence` quotes the exact on-screen text (button labels, headings) that makes it a dark pattern."""
        key = (pattern, " ".join(evidence.lower().split())[:80])
        with lock:
            if any((p["pattern"], " ".join(p["evidence"].lower().split())[:80]) == key for p in state.dark_patterns):
                return "Already logged. Continue."
            entry = {
                "n": len(state.dark_patterns) + 1,
                "pattern": pattern,
                "label": PATTERN_LABELS.get(pattern, pattern),
                "evidence": evidence,
                "screenshot_index": len(state.screenshots) - 1 if state.screenshots else None,
                "t": time.time(),
            }
            state.dark_patterns.append(entry)
        bridge.emit("dark_pattern", **entry)
        return f"Logged dark pattern #{entry['n']} ({pattern}). Continue with the cancellation."

    @tool
    def record_confirmation(confirmation_code: str, page_text: str) -> str:
        """Record the cancellation confirmation shown on screen. `confirmation_code` is the code or reference exactly as displayed (empty if none is shown). `page_text` quotes the confirmation message. Call this once, right after the cancellation is confirmed, then check the account page."""
        state.confirmation = {
            "code": confirmation_code.strip(),
            "page_text": page_text,
            "screenshot_index": len(state.screenshots) - 1 if state.screenshots else None,
            "t": time.time(),
        }
        bridge.emit("confirmation", **state.confirmation)
        return "Recorded. Now open the account page and read the subscription status shown there."

    return [ask_user, request_approval, log_dark_pattern, record_confirmation]


def _short(value: Any, n: int = 160) -> str:
    text = " ".join(str(value).split())
    return text if len(text) <= n else text[: n - 1] + "…"


HIDDEN_ACTIONS = {"answer", "update_plan", "wait"}


def describe_action(name: str, args: dict) -> str:
    """A human sentence for a browser action, e.g. 'Click · "Decline offer" link'."""
    element = args.get("element") or args.get("description") or ""
    if name.startswith("click"):
        return f"Click · {element}" if element else "Click"
    if name in {"write", "type", "type_web"}:
        return f'Type "{_short(args.get("text", ""), 60)}"' + (f" into {element}" if element else "")
    if name.startswith("scroll"):
        return f"Scroll {args.get('direction', '')}".strip()
    if name in {"go_to_web", "navigate", "goto"}:
        return f"Open {args.get('url', '')}"
    if name in {"go_back", "back"}:
        return "Go back"
    if name.startswith("key") or name == "press":
        return f"Press {args.get('key') or args.get('keys') or ''}".strip()
    return f"{name} {_short(args, 80)}"


def handle_event(state: RunState, bridge: Bridge, event: Any) -> None:
    """Turn raw session events into state updates and UI events."""
    etype = getattr(event, "type", "")
    data = getattr(event, "data", None)
    if etype == "AgentEvent" and data is not None:
        kind = getattr(data, "kind", "")
        if kind == "observation_event":
            image = getattr(data, "image", None)
            src = getattr(image, "source", None) if image is not None else None
            if src and getattr(image, "type", "url") != "base64":
                state.screenshots.append(src)
                bridge.emit("screenshot", index=len(state.screenshots) - 1)
        elif kind == "policy_event":
            thought = (getattr(data, "content", None) or getattr(data, "reasoning_content", None) or "").strip()
            if thought:
                bridge.emit("thought", text=_short(thought, 280))
            for req in getattr(data, "tool_reqs", None) or []:
                name = getattr(req, "tool_name", "")
                if name and name not in CUSTOM_TOOLS and name not in HIDDEN_ACTIONS:
                    args = getattr(req, "args", {}) or {}
                    action = {"tool": name, "args": args, "t": time.time()}
                    state.actions.append(action)
                    bridge.emit("action", tool=name, summary=_short(describe_action(name, args), 140))
    elif etype == "MetricsUpdateEvent" and data is not None:
        metrics = getattr(data, "metrics", None)
        if metrics is not None:
            state.steps = getattr(metrics, "steps", None) or state.steps
            state.cost_usd = getattr(metrics, "total_cost", None) or state.cost_usd
            bridge.emit("metrics", steps=state.steps, cost_usd=state.cost_usd)
    elif etype == "ActiveStateChangeEvent" and data is not None:
        bridge.emit("state", state=str(getattr(data, "state", "")))


def run_cancellation(
    request: str,
    url: str,
    bridge: Bridge,
    *,
    model: str = "holo4-27b",
    max_steps: int = 60,
    max_time_s: float = 900.0,
    client: Optional[Client] = None,
    state: Optional[RunState] = None,
    on_session: Optional[Any] = None,
) -> RunState:
    """Run one cancellation end to end. Returns the final RunState (never raises for agent failures)."""
    state = state or RunState(request=request, url=url)
    client = client or Client()
    agent = Agent(
        name="exitpass",
        description="Cancels subscriptions on the user's behalf and documents dark patterns.",
        model=model,
        instructions=INSTRUCTIONS,
        environments=[Environment_Web(id="browser", mode=BrowserMode_Visual(width=1280, height=800), start_url=url)],
    )
    try:
        session = client.start_session(
            agent=agent,
            messages=TASK.format(request=request, url=url),
            tools=build_tools(state, bridge),
            answer_schema=ExitResult,
            max_steps=max_steps,
            max_time_s=max_time_s,
        )
        state.session_id = session.id
        if on_session:
            on_session(session)
        try:
            state.agent_view_url = session.get().agent_view_url
        except Exception:  # the link is a convenience; never fail the run over it
            state.agent_view_url = None
        state.agent_view_url = state.agent_view_url or f"https://platform.hcompany.ai/agents/sessions/{session.id}"
        state.status = "running"
        bridge.emit("session", session_id=session.id, agent_view_url=state.agent_view_url)

        for event in session.stream():
            handle_event(state, bridge, event)

        try:
            result = session.wait_for_completion()
            state.session_status = str(result.status)
            state.agent_outcome = result.outcome
            if result.error:
                state.error = f"{result.error_code}: {result.error}"
            if isinstance(result.answer, ExitResult):
                state.result = result.answer.model_dump()
            elif result.answer is not None:
                state.result = {"status": "not_cancelled", "service_name": "", "summary": _short(result.answer, 600)}
        except AnswerValidationError as exc:
            state.error = f"answer did not match schema: {exc}"
            state.result = {"status": "not_cancelled", "service_name": "", "summary": _short(exc.raw, 600)}
        state.status = "finished"
    except Exception as exc:  # surface any platform/network error to the UI instead of crashing
        state.status = "failed"
        state.error = f"{type(exc).__name__}: {exc}"
        bridge.emit("error", message=state.error)
    finally:
        state.finished_at = time.time()
    return state
