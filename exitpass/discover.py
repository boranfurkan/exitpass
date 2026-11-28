"""Inbox scan: an ExitPass agent reads the user's webmail, the way a person would, and lists active subscriptions.

Email has no "list my subscriptions" API either, so this is computer use too. The agent opens the inbox,
reads senders, subjects and receipts, and returns a typed list that excludes one-off purchases, free
newsletters and subscriptions that are already cancelled.
"""

from __future__ import annotations

import re
import time
from typing import Any, Optional

from pydantic import BaseModel, Field

from hai_agents import Agent, AnswerValidationError, BrowserMode_Visual, Client, Environment_Web

from . import gauntlet
from .agent import Bridge, RunState, handle_event, _short

SCAN_INSTRUCTIONS = """\
You are the ExitPass inbox scanner. The user's webmail inbox is open in the browser and they are signed in.
Your job: find every ACTIVE recurring subscription or membership the user is paying for, or will pay for
(a free trial that renews into a paid plan counts).

Rules:
1. Read the whole inbox list. Senders, subjects and previews usually say enough; open an email when you
   need its details (plan, price, billing, status), then go back to the inbox.
2. Exclude one-off purchases and tickets, free newsletters, reminders, and subscriptions that are already
   cancelled. List each excluded email briefly with the reason.
3. Report prices per month in GBP exactly as shown. Do not invent anything: if something isn't shown, leave it empty.
4. Only read. Never click links that leave the mailbox, never reply, delete or change anything.
"""

SCAN_TASK = "Scan this inbox and list the user's active subscriptions and memberships: {url}"


class FoundSubscription(BaseModel):
    service_name: str = Field(description="The service as the sender names it, e.g. 'Streamora+'.")
    plan: str = Field("", description="Plan name as shown.")
    price_gbp_per_month: Optional[float] = Field(None, description="Monthly price in GBP as shown.")
    price: Optional[float] = Field(None, description="Monthly price as a number, in the currency shown.")
    currency: Optional[str] = Field(None, description="ISO 4217 code of that price, e.g. GBP, USD, EUR, TRY.")
    billing: str = Field("", description="e.g. 'monthly', 'annual plan, paid monthly', 'free trial, then monthly'.")
    next_payment: Optional[str] = Field(None, description="Next payment or renewal date as shown.")
    evidence: str = Field("", description="Subject of the email this was found in.")


class InboxScan(BaseModel):
    subscriptions: list[FoundSubscription]
    excluded: list[str] = Field(default_factory=list, description="Emails excluded, each with a short reason.")


# Which demo website each service lives on. In production this is a directory of providers' account pages.
DEMO_SEEDS = {"forkly": "91459", "streamora": "31337", "ironhaven": "51875"}


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower().replace("the ", ""))


def directory(base: str) -> dict[str, str]:
    entries = {}
    for key, name in gauntlet.BRANDS.items():
        entries[name] = f"{base}service.html?b={key}&s={DEMO_SEEDS.get(key, '1')}"
    for key, level in gauntlet.INFAMY.items():
        entries[level["name"]] = f"{base}infamy.html?l={key}#/account"
    return entries


def resolve(service_name: str, base: str) -> Optional[str]:
    """Match a discovered service name to its account website, tolerating small naming differences."""
    wanted = _norm(service_name)
    if not wanted:
        return None
    for name, url in directory(base).items():
        have = _norm(name)
        if have and (have in wanted or wanted in have or have.split("plus")[0] == wanted.split("plus")[0]):
            return url
    first = _norm(service_name.split()[0]) if service_name.split() else ""
    for name, url in directory(base).items():
        if first and _norm(name.split()[0]) == first:
            return url
    return None


def run_discovery(url: str, bridge: Bridge, *, state: Optional[RunState] = None, client: Optional[Client] = None,
                  model: str = "holo4-27b", max_steps: int = 50, max_time_s: float = 600.0,
                  on_session: Optional[Any] = None) -> RunState:
    state = state or RunState(request="Scan my inbox for subscriptions", url=url)
    client = client or Client()
    agent = Agent(
        name="exitpass-inbox-scanner",
        description="Reads the user's webmail and lists active subscriptions.",
        model=model,
        instructions=SCAN_INSTRUCTIONS,
        environments=[Environment_Web(id="browser", mode=BrowserMode_Visual(width=1280, height=800), start_url=url)],
    )
    try:
        session = client.start_session(agent=agent, messages=SCAN_TASK.format(url=url), answer_schema=InboxScan,
                                       max_steps=max_steps, max_time_s=max_time_s)
        state.session_id = session.id
        if on_session:
            on_session(session)
        try:
            state.agent_view_url = session.get().agent_view_url
        except Exception:
            state.agent_view_url = None
        state.agent_view_url = state.agent_view_url or f"https://platform.hcompany.ai/agents/sessions/{session.id}"
        state.status = "running"
        bridge.emit("session", session_id=session.id, agent_view_url=state.agent_view_url)
        for event in session.stream():
            handle_event(state, bridge, event)
        try:
            result = session.wait_for_completion()
            state.session_status = str(result.status)
            if result.error:
                state.error = f"{result.error_code}: {result.error}"
            if isinstance(result.answer, InboxScan):
                state.result = result.answer.model_dump()
        except AnswerValidationError as exc:
            state.error = f"answer did not match schema: {exc}"
        state.status = "finished"
    except Exception as exc:
        state.status = "failed"
        state.error = f"{type(exc).__name__}: {exc}"
        bridge.emit("error", message=state.error)
    finally:
        state.finished_at = time.time()
    return state


def enrich(scan: dict, base: str) -> dict:
    """Attach each subscription's website and the totals the UI shows."""
    subs = []
    for item in (scan or {}).get("subscriptions", []):
        item = dict(item)
        item["url"] = resolve(item.get("service_name", ""), base)
        subs.append(item)
    monthly = round(sum(s.get("price_gbp_per_month") or 0 for s in subs), 2)
    totals: dict[str, dict] = {}
    for item in subs:  # per-currency monthly totals, for inboxes that aren't in pounds
        amount = item.get("price") if item.get("price") is not None else item.get("price_gbp_per_month")
        code = (item.get("currency") or ("GBP" if item.get("price_gbp_per_month") is not None else "")).upper()
        if amount is None or not code:
            continue
        bucket = totals.setdefault(code, {"currency": code, "monthly": 0.0, "count": 0})
        bucket["monthly"] = round(bucket["monthly"] + float(amount), 2)
        bucket["count"] += 1
    ranked = sorted(totals.values(), key=lambda t: (t["currency"] != "GBP", -t["count"], -t["monthly"]))
    return {"subscriptions": subs, "excluded": (scan or {}).get("excluded", []), "monthly_total": monthly,
            "yearly_total": round(monthly * 12, 2), "totals": ranked,
            "summary": _short(f"{len(subs)} subscriptions, £{monthly:.2f}/month", 80)}
