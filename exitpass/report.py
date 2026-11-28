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
<title>ExitPass report</title><link rel="preconnect" href="https://fonts.gstatic.com"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wdth,wght@12..96,75..100,400..800&family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@500;600&display=swap"><style>
:root{{--bg:oklch(0.3 0.065 282);--paper:#ece9f5;--mist:#bdb6ea;--ink:#111;--soft:#121117;--card:#f3f0fa;--lav:#c9c2ff;--butter:#f7d774;--sky:#9fd8f0;--lime:#c9f07a;--coral:#f28b9e;--cream:#fff6ee;--blush:#f2c9cf}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--paper);font:17px/1.5 "Bricolage Grotesque",system-ui,sans-serif;background-image:radial-gradient(circle,rgba(236,233,245,.09) 1.2px,transparent 1.8px);background-size:26px 26px}}
main{{max-width:940px;margin:0 auto;padding:44px 22px 70px}} .muted{{color:var(--mist)}} a{{color:inherit}}
.label{{font:500 11px/1 "JetBrains Mono",monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--mist)}}
h1{{font-family:"Instrument Serif",serif;font-weight:400;font-size:clamp(44px,6vw,80px);line-height:1;margin:14px 0 8px;letter-spacing:-.01em}}
h2{{font-weight:800;font-stretch:75%;text-transform:uppercase;letter-spacing:.01em;font-size:28px;margin:0 0 12px}}
.banner{{display:inline-block;padding:12px 18px;border:2.5px solid var(--ink);border-radius:14px;box-shadow:4px 4px 0 var(--ink);color:var(--soft);font-weight:800;font-stretch:75%;text-transform:uppercase;letter-spacing:.02em;font-size:22px;margin:18px 0;transform:rotate(-1deg)}}
.banner.ok{{background:var(--lime)}} .banner.warn{{background:var(--butter)}} .banner.bad{{background:var(--coral)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;margin:8px 0 16px}}
.stat{{background:var(--card);color:var(--soft);border:2.5px solid var(--ink);border-radius:14px;box-shadow:3px 3px 0 var(--ink);padding:12px 14px}} .stat b{{display:block;font-size:22px;font-weight:800;font-stretch:75%}}
.stat:nth-child(1){{background:var(--lav)}} .stat:nth-child(2){{background:var(--sky)}} .stat:nth-child(3){{background:var(--butter)}} .stat:nth-child(4){{background:var(--card)}}
.stat .muted{{color:#4a4759}}
section{{margin-top:30px;background:var(--card);color:var(--soft);border:2.5px solid var(--ink);border-radius:18px;box-shadow:5px 6px 0 #141414;padding:22px}}
section .muted{{color:#5d5a6e}}
li.pass::marker{{content:"✅ "}} li.fail::marker{{content:"❌ "}} li.unclear::marker{{content:"❔ "}} li{{margin:6px 0}}
.pattern{{background:#fff;border:2px solid var(--ink);border-radius:14px;padding:14px;margin:14px 0}}
.tag{{display:inline-block;background:var(--coral);border:2px solid var(--ink);box-shadow:2px 2px 0 var(--ink);color:var(--soft);font-weight:800;font-stretch:75%;text-transform:uppercase;letter-spacing:.02em;border-radius:9px;padding:4px 10px;transform:rotate(-1.5deg)}}
img{{max-width:100%;border:2px solid var(--ink);border-radius:10px;margin-top:10px}}
code,.code{{font-family:"JetBrains Mono",monospace}}
</style></head><body><main>
<p class="label">◇ ExitPass evidence report · {e(time.strftime("%d %b %Y %H:%M", time.localtime(state.started_at)))}</p>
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
