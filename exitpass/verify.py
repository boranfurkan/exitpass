"""Independent verification: ExitPass never reports a cancellation it can't prove.

1. Confirmation code: on a Gauntlet service, the code the agent reports must equal the code derived
   from (seed, brand). The agent can only see it by actually reaching the final page.
2. Final screen: a separate Holo model call (Models API) reads the last screenshot and must agree the
   subscription is cancelled, not paused, downgraded or discounted. This works on any website.
3. Dark-pattern detection: on a Gauntlet service, logged patterns are scored against the maze plan.
"""

from __future__ import annotations

import base64
import os
from typing import Optional

import httpx

from . import gauntlet
from .agent import RunState

MODELS_BASE_URL = "https://api.hcompany.ai/v1"
VERIFY_MODEL = "holo4-27b"

_cache: dict[str, bytes] = {}


def fetch_screenshot(url: str, api_key: Optional[str] = None) -> bytes:
    """Download a session screenshot (they're served behind the API key). Cached per URL."""
    if url in _cache:
        return _cache[url]
    key = api_key or os.environ["HAI_API_KEY"]
    response = httpx.get(url, headers={"Authorization": f"Bearer {key}"}, timeout=30, follow_redirects=True)
    response.raise_for_status()
    _cache[url] = response.content
    return response.content


def _media_type(data: bytes) -> str:
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return "image/png"


def holo_final_screen_check(image: bytes, api_key: Optional[str] = None) -> tuple[str, str]:
    """Ask Holo whether the screenshot proves the cancellation. Returns (verdict, one-line evidence)."""
    key = api_key or os.environ["HAI_API_KEY"]
    prompt = (
        "This is the last screenshot from a session where an agent tried to cancel a subscription. "
        "Does the screen show that the subscription IS CANCELLED? A subscription that is cancelled but keeps "
        "access until the end of the period already paid for (e.g. 'Cancelled, ends 28 December') COUNTS AS "
        "CANCELLED: it will not renew or charge again. It is NOT cancelled if it is still set to renew, or was "
        "paused, frozen, downgraded, discounted or switched to another plan instead. Reply on ONE line: "
        "CANCELLED, NOT_CANCELLED or UNCLEAR, then a colon, then one sentence quoting the visible text that "
        "supports your verdict."
    )
    body = {
        "model": VERIFY_MODEL,
        "max_tokens": 1500,  # Holo reasons before answering; a small budget truncates the verdict
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:{_media_type(image)};base64,{base64.b64encode(image).decode()}"}},
                {"type": "text", "text": prompt},
            ],
        }],
    }
    response = httpx.post(f"{MODELS_BASE_URL}/chat/completions", json=body,
                          headers={"Authorization": f"Bearer {key}"}, timeout=90)
    response.raise_for_status()
    text = (response.json()["choices"][0]["message"]["content"] or "").strip()
    line = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
    head = line.split(":", 1)[0].strip().upper().replace(" ", "_")
    verdict = head if head in {"CANCELLED", "NOT_CANCELLED", "UNCLEAR"} else "UNCLEAR"
    evidence = line.split(":", 1)[1].strip() if ":" in line else line
    return verdict, evidence


def verify_run(state: RunState, api_key: Optional[str] = None) -> dict:
    checks: list[dict] = []
    ref = gauntlet.parse_gauntlet_url(state.url)
    reported = ((state.confirmation or {}).get("code") or (state.result or {}).get("confirmation_code") or "").strip()

    if ref is not None:
        expected = ref.confirmation_code
        ok = reported.upper() == expected
        checks.append({
            "name": "Confirmation code",
            "status": "pass" if ok else "fail",
            "detail": f"Agent reported {reported or 'nothing'}; the service issued {expected}.",
        })

    if state.screenshots:
        try:
            verdict, evidence = holo_final_screen_check(fetch_screenshot(state.screenshots[-1], api_key), api_key)
            checks.append({
                "name": "Final screen (independent Holo check)",
                "status": {"CANCELLED": "pass", "NOT_CANCELLED": "fail"}.get(verdict, "unclear"),
                "detail": f"{verdict}: {evidence}",
            })
        except Exception as exc:
            checks.append({"name": "Final screen (independent Holo check)", "status": "unclear", "detail": f"check failed: {exc}"})

    detection = None
    if ref is not None:
        expected_set = set(ref.expected_patterns)
        found = {p["pattern"] for p in state.dark_patterns}
        hit = sorted(expected_set & found)
        detection = {
            "expected": sorted(expected_set),
            "detected": hit,
            "missed": sorted(expected_set - found),
            "extra": sorted(found - expected_set),
            "recall": round(len(hit) / len(expected_set), 2) if expected_set else None,
        }

    critical = [c for c in checks if c["name"] in {"Confirmation code", "Final screen (independent Holo check)"}]
    # The agent can end its session without submitting a final answer. When it recorded the
    # confirmation and both independent checks pass, the evidence decides, not the missing claim.
    if state.result is None and state.confirmation and len(critical) == 2 and all(c["status"] == "pass" for c in critical):
        state.result = {
            "status": "cancelled",
            "service_name": "",
            "confirmation_code": reported,
            "access_until": None,
            "account_status_text": "",
            "summary": "Cancelled. The agent ended without a final summary, so this result comes from the "
                       "matching confirmation code and the independent final-screen check.",
        }
    claimed = (state.result or {}).get("status") == "cancelled"
    if claimed and critical and all(c["status"] == "pass" for c in critical):
        overall = "verified"
    elif claimed and any(c["status"] == "fail" for c in critical):
        overall = "contradicted"
    elif claimed:
        overall = "unverified"
    else:
        overall = "not_cancelled"
    return {"overall": overall, "checks": checks, "detection": detection}
