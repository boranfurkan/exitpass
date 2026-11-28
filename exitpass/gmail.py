"""Real inbox scan: read-only Gmail access (Google OAuth), then Holo picks out the active subscriptions.

Email has an API, so ExitPass uses it: the official Gmail API with the read-only scope. Computer use is
saved for where there is no API, which is cancelling. Nothing is stored: the access token lives in the
server's memory for the session, and only sender, subject, date and preview of matching emails are read.
"""

from __future__ import annotations

import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Optional
from urllib.parse import urlencode

import httpx

from .discover import InboxScan
from .verify import MODELS_BASE_URL

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
API = "https://gmail.googleapis.com/gmail/v1/users/me"
SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
EXTRACT_MODEL = os.environ.get("EXITPASS_EXTRACT_MODEL", "holo4-27b")
MAX_MESSAGES = 160

# Emails that usually mean "you are paying for something on repeat" (or used to be).
QUERY = (
    'newer_than:400d (category:purchases OR subject:(receipt OR invoice OR subscription OR renewal OR renews OR '
    'membership OR "free trial" OR "trial ends" OR "your plan" OR billing OR "payment received" OR '
    '"payment confirmation" OR "has been cancelled" OR "has been canceled"))'
)

Progress = Callable[..., None]


def enabled() -> bool:
    return bool(os.environ.get("GOOGLE_CLIENT_ID") and os.environ.get("GOOGLE_CLIENT_SECRET"))


def redirect_uri() -> str:
    return os.environ.get("GOOGLE_REDIRECT_URI", "http://127.0.0.1:8000/auth/google/callback")


def auth_url(state: str) -> str:
    return AUTH_URL + "?" + urlencode({
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "redirect_uri": redirect_uri(),
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "online",  # no refresh token: access ends with the session
        "include_granted_scopes": "true",
        "prompt": "select_account",
        "state": state,
    })


def exchange_code(code: str) -> dict:
    response = httpx.post(TOKEN_URL, data={
        "code": code,
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
        "redirect_uri": redirect_uri(),
        "grant_type": "authorization_code",
    }, timeout=30)
    response.raise_for_status()
    return response.json()


def revoke(token: str) -> None:
    try:
        httpx.post(REVOKE_URL, params={"token": token}, timeout=15)
    except Exception:
        pass


def account_email(token: str) -> str:
    response = httpx.get(f"{API}/profile", headers={"Authorization": f"Bearer {token}"}, timeout=30)
    response.raise_for_status()
    return response.json().get("emailAddress", "")


def _header(headers: list[dict], name: str) -> str:
    return next((h.get("value", "") for h in headers if h.get("name", "").lower() == name.lower()), "")


def fetch_candidates(token: str, progress: Optional[Progress] = None, limit: int = MAX_MESSAGES) -> list[dict]:
    """Search the inbox for subscription-like emails and read their sender, subject, date and preview."""
    auth = {"Authorization": f"Bearer {token}"}
    ids: list[str] = []
    page: Optional[str] = None
    with httpx.Client(timeout=30, headers=auth) as client:
        while len(ids) < limit:
            params = {"q": QUERY, "maxResults": min(100, limit - len(ids))}
            if page:
                params["pageToken"] = page
            data = client.get(f"{API}/messages", params=params).json()
            ids += [m["id"] for m in data.get("messages", [])]
            page = data.get("nextPageToken")
            if not page:
                break
    if progress:
        progress("found", count=len(ids))

    def read(message_id: str) -> Optional[dict]:
        try:
            r = httpx.get(f"{API}/messages/{message_id}", headers=auth, timeout=30, params=[
                ("format", "metadata"), ("metadataHeaders", "From"), ("metadataHeaders", "Subject"), ("metadataHeaders", "Date")])
            r.raise_for_status()
            msg = r.json()
            headers = msg.get("payload", {}).get("headers", [])
            return {"from": _header(headers, "From"), "subject": _header(headers, "Subject"),
                    "date": _header(headers, "Date"), "snippet": msg.get("snippet", ""), "ts": int(msg.get("internalDate", 0))}
        except Exception:
            return None

    messages: list[dict] = []
    with ThreadPoolExecutor(max_workers=10) as pool:
        for item in pool.map(read, ids):
            if item:
                messages.append(item)
                if progress:
                    progress("mail", sender=_sender_name(item["from"]), subject=item["subject"][:120])
    messages.sort(key=lambda m: m["ts"], reverse=True)
    return messages


def _sender_name(raw: str) -> str:
    match = re.match(r'\s*"?([^"<]+?)"?\s*<', raw)
    return (match.group(1) if match else raw).strip()[:60]


def _compact(messages: list[dict], per_sender: int = 3, cap: int = 140) -> list[str]:
    """Newest few emails per sender, as short lines for the model."""
    seen: dict[str, int] = {}
    lines = []
    for m in messages:
        key = _sender_name(m["from"]).lower()
        if seen.get(key, 0) >= per_sender:
            continue
        seen[key] = seen.get(key, 0) + 1
        lines.append(f"- From: {_sender_name(m['from'])} | Date: {m['date'][:31]} | Subject: {m['subject'][:140]} | Preview: {m['snippet'][:220]}")
        if len(lines) >= cap:
            break
    return lines


EXTRACT_PROMPT = """You are ExitPass's inbox analyst. Below are the sender, date, subject and preview of emails from the
user's inbox, newest first. Identify the user's ACTIVE recurring subscriptions and memberships, including free
trials that will turn into paid plans.

Rules:
- One entry per service, from its most recent evidence.
- Exclude one-off purchases, orders, deliveries and tickets; free newsletters and marketing; security or account
  notices; and any service whose latest email says the subscription was cancelled or has ended.
- price: the monthly price as a plain number in the currency shown (divide a yearly price by 12), or null.
  currency: its ISO 4217 code (GBP, USD, EUR, TRY, ...). Read local formats correctly: "1.106,13 TL" is 1106.13 TRY.
- price_gbp_per_month: the same number only if the currency is GBP, otherwise null.
- billing: the price and period as written (e.g. "$9.99/month").
- Do not invent anything that is not in the emails. Leave unknown fields empty or null.

Return ONLY a JSON object, no markdown:
{"subscriptions": [{"service_name": "", "plan": "", "price": null, "currency": null, "price_gbp_per_month": null, "billing": "", "next_payment": null, "evidence": "the email subject"}],
 "excluded": ["Sender: short reason"]}

Emails:
"""


def _call_holo(prompt: str) -> str:
    response = httpx.post(f"{MODELS_BASE_URL}/chat/completions", timeout=180, headers={
        "Authorization": f"Bearer {os.environ['HAI_API_KEY']}"}, json={
        "model": EXTRACT_MODEL, "max_tokens": 8000, "messages": [{"role": "user", "content": prompt}]})
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"] or ""


def _parse(text: str) -> dict:
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object in the model's reply")
    return InboxScan.model_validate(json.loads(text[start:end + 1])).model_dump()


CHUNK_LINES = 36  # emails per Holo call: small prompts keep its reasoning short enough to finish the JSON


def _chunks(messages: list[dict], per_sender: int = 3, cap: int = 140, size: int = CHUNK_LINES) -> list[list[str]]:
    """Newest few emails per sender, packed into batches that keep each sender's emails together."""
    groups: dict[str, list[str]] = {}
    total = 0
    for m in messages:
        key = _sender_name(m["from"]).lower()
        group = groups.setdefault(key, [])
        if len(group) >= per_sender:
            continue
        group.append(f"- From: {_sender_name(m['from'])} | Date: {m['date'][:31]} | Subject: {m['subject'][:140]} | Preview: {m['snippet'][:220]}")
        total += 1
        if total >= cap:
            break
    batches: list[list[str]] = [[]]
    for group in groups.values():
        if batches[-1] and len(batches[-1]) + len(group) > size:
            batches.append([])
        batches[-1].extend(group)
    return [b for b in batches if b]


def _extract_batch(lines: list[str]) -> Optional[dict]:
    prompt = EXTRACT_PROMPT + "\n".join(lines)
    for attempt in (prompt, prompt + "\n\nReturn valid JSON only."):
        try:
            return _parse(_call_holo(attempt))
        except Exception as exc:  # retry once, then let the other batches carry the scan
            print(f"[gmail] Holo batch of {len(lines)} emails failed: {type(exc).__name__}: {exc}", flush=True)
    return None


def _key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def extract(messages: list[dict]) -> dict:
    """Ask Holo (Models API) to turn the candidate emails into a typed InboxScan, in parallel batches."""
    batches = _chunks(messages)
    if not batches:
        return {"subscriptions": [], "excluded": []}
    with ThreadPoolExecutor(max_workers=len(batches)) as pool:
        results = list(pool.map(_extract_batch, batches))
    ok = [r for r in results if r is not None]
    if not ok:
        raise ValueError("Holo couldn't read these emails; please scan again")
    subscriptions, seen, excluded = [], set(), []
    for r in ok:
        for sub in r["subscriptions"]:
            if _key(sub["service_name"]) not in seen:
                seen.add(_key(sub["service_name"]))
                subscriptions.append(sub)
        excluded.extend(r["excluded"])
    print(f"[gmail] {len(batches)} batches, {len(ok)} read, {len(subscriptions)} subscriptions", flush=True)
    return {"subscriptions": subscriptions, "excluded": excluded}
