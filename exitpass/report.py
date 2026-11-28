"""Evidence report: a self-contained HTML page plus result.json for each run (saved under runs/)."""

from __future__ import annotations

import base64
import html
import json
import time
from pathlib import Path

from .agent import RunState
from .verify import _media_type, fetch_screenshot

RUNS_DIR = Path(__file__).resolve().parents[1] / "runs"


def _img(state: RunState, index, alt: str) -> str:
    if index is None or index < 0 or index >= len(state.screenshots):
        return ""
    try:
        data = fetch_screenshot(state.screenshots[index])
    except Exception:
        return ""
    return f'<img alt="{html.escape(alt)}" src="data:{_media_type(data)};base64,{base64.b64encode(data).decode()}">'


def render_report(state: RunState) -> str:
    e = html.escape
    result = state.result or {}
    ver = state.verification or {}
    overall = ver.get("overall", "unverified")
    headline = {
        "verified": ("Cancelled and verified", "ok"),
        "unverified": ("Cancelled, not independently verified", "warn"),
        "contradicted": ("Agent claimed a cancellation that verification contradicts", "bad"),
        "not_cancelled": ("Not cancelled", "bad"),
    }.get(overall, ("Unknown", "warn"))
    duration = (state.finished_at or time.time()) - state.started_at
    checks = "".join(
        f'<li class="{e(c["status"])}"><b>{e(c["name"])}</b>: {e(c["detail"])}</li>' for c in ver.get("checks", [])
    )
    det = ver.get("detection")
    det_html = ""
    if det:
        det_html = (
            f'<p>Detected <b>{len(det["detected"])}</b> of <b>{len(det["expected"])}</b> dark-pattern types the maze contained'
            f' (recall {det["recall"]}).'
            + (f' Missed: {e(", ".join(det["missed"]))}.' if det["missed"] else "")
            + "</p>"
        )
    patterns = "".join(
        f'<div class="pattern"><div class="tag">#{p["n"]} {e(p["label"])}</div><p>“{e(p["evidence"])}”</p>'
        f'{_img(state, p.get("screenshot_index"), p["label"])}</div>'
        for p in state.dark_patterns
    ) or "<p>No dark patterns were logged.</p>"
    decisions = "".join(
        (f'<li>Asked: “{e(d["question"])}” → <b>{e(d["answer"])}</b></li>' if d["type"] == "ask"
         else f'<li>Approval for: “{e(d["action"])}” → <b>{"approved" if d["approved"] else "denied"}</b></li>')
        for d in state.decisions
    ) or "<li>No decisions were needed.</li>"
    final_img = _img(state, len(state.screenshots) - 1, "Final screen")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>ExitPass report</title><style>
:root{{--ink:#15171a;--muted:#6b7280;--line:#e5e7eb;--ok:#127a3c;--warn:#a15c00;--bad:#b3261e}}
body{{margin:0;font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:#fafaf7}}
main{{max-width:920px;margin:0 auto;padding:40px 20px}} h1{{margin:0 0 4px;font-size:34px}} .muted{{color:var(--muted)}}
.banner{{padding:18px 22px;border-radius:14px;margin:20px 0;font-size:20px;font-weight:700}}
.banner.ok{{background:#e7f6ec;color:var(--ok)}} .banner.warn{{background:#fff4e2;color:var(--warn)}} .banner.bad{{background:#fdecea;color:var(--bad)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}}
.stat{{background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px}} .stat b{{display:block;font-size:22px}}
section{{margin-top:32px}} li.pass::marker{{content:"✅ "}} li.fail::marker{{content:"❌ "}} li.unclear::marker{{content:"❔ "}}
.pattern{{background:#fff;border:1px solid var(--line);border-radius:12px;padding:16px;margin:14px 0}}
.tag{{display:inline-block;background:#ffece6;color:#c2410c;font-weight:700;border-radius:999px;padding:2px 12px}}
img{{max-width:100%;border:1px solid var(--line);border-radius:8px;margin-top:8px}}
</style></head><body><main>
<p class="muted">ExitPass evidence report · {e(time.strftime("%d %b %Y %H:%M", time.localtime(state.started_at)))}</p>
<h1>{e(result.get("service_name") or "Subscription")}</h1>
<p class="muted">Request: “{e(state.request)}” · <a href="{e(state.url)}">{e(state.url)}</a></p>
<div class="banner {headline[1]}">{e(headline[0])}</div>
<div class="grid">
  <div class="stat"><span class="muted">Confirmation</span><b>{e(result.get("confirmation_code") or (state.confirmation or {}).get("code") or "—")}</b></div>
  <div class="stat"><span class="muted">Access until</span><b>{e(result.get("access_until") or "—")}</b></div>
  <div class="stat"><span class="muted">Dark patterns logged</span><b>{len(state.dark_patterns)}</b></div>
  <div class="stat"><span class="muted">Agent steps · time</span><b>{state.steps} · {duration / 60:.1f} min</b></div>
</div>
<p>{e(result.get("summary") or "")}</p>
<p class="muted">Account page said: “{e(result.get("account_status_text") or "—")}”</p>
<section><h2>Verification</h2><ul>{checks or "<li class='unclear'>No checks ran.</li>"}</ul>{det_html}</section>
<section><h2>Your decisions</h2><ul>{decisions}</ul></section>
<section><h2>Dark patterns, with evidence</h2>{patterns}</section>
<section><h2>Final screen</h2>{final_img}</section>
<p class="muted">Session {e(state.session_id or "—")} · <a href="{e(state.agent_view_url or "#")}">Replay in Agent View</a></p>
</main></body></html>"""


def save_run(state: RunState) -> Path:
    out = RUNS_DIR / state.run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(state.to_dict(), indent=2, default=str))
    (out / "report.html").write_text(render_report(state))
    return out
