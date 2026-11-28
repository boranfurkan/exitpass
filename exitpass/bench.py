"""Reliability benchmark: run ExitPass on N freshly shuffled gauntlets and report how many it beat.

    python -m exitpass.bench --runs 6 --parallel 3
"""

from __future__ import annotations

import argparse
import json
import random
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv

from . import gauntlet
from .agent import AutoBridge, run_cancellation
from .cli import random_gauntlet_url
from .report import RUNS_DIR, save_run
from .verify import verify_run

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def one(url: str) -> dict:
    state = run_cancellation("Cancel my subscription.", url, AutoBridge(verbose=False))
    try:
        state.verification = verify_run(state)
    except Exception as exc:
        state.verification = {"overall": "unverified", "checks": [], "detection": None, "error": str(exc)}
    save_run(state)
    ref = gauntlet.parse_gauntlet_url(url)
    plan = gauntlet.plan(ref.seed, ref.brand) if ref and ref.kind == "generated" else None
    det = state.verification.get("detection") or {}
    return {
        "url": url,
        "traps": len(plan.steps) if plan else (ref.brand if ref else None),
        "overall": state.verification.get("overall"),
        "steps": state.steps,
        "cost_usd": round(state.cost_usd or 0, 4),
        "minutes": round(((state.finished_at or time.time()) - state.started_at) / 60, 1),
        "recall": det.get("recall"),
        "missed": det.get("missed"),
        "error": state.error,
        "run_id": state.run_id,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=6)
    parser.add_argument("--parallel", type=int, default=3)
    parser.add_argument("--seed", type=int, default=None, help="seed the shuffle for a reproducible benchmark")
    parser.add_argument("--traps", type=int, choices=[3, 4, 5], default=None, help="only mazes with exactly this many traps")
    parser.add_argument("--infamy", action="store_true", help="run every Hall of Infamy level instead of shuffled mazes")
    args = parser.parse_args()
    if args.seed is not None:
        random.seed(args.seed)
    urls: list[str] = []
    if args.infamy:
        base = random_gauntlet_url().split("service.html")[0]
        urls = [f"{base}infamy.html?l={key}#/account" for key in gauntlet.INFAMY]
    while not args.infamy and len(urls) < args.runs:
        url = random_gauntlet_url()
        ref = gauntlet.parse_gauntlet_url(url)
        if args.traps is None or (ref and len(gauntlet.plan(ref.seed, ref.brand).steps) == args.traps):
            urls.append(url)
    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
        rows = list(pool.map(one, urls))
    verified = sum(r["overall"] == "verified" for r in rows)
    recalls = [r["recall"] for r in rows if r["recall"] is not None]
    summary = {
        "runs": len(rows),
        "verified": verified,
        "avg_steps": round(sum(r["steps"] for r in rows) / len(rows), 1),
        "avg_cost_usd": round(sum(r["cost_usd"] for r in rows) / len(rows), 3),
        "avg_minutes": round(sum(r["minutes"] for r in rows) / len(rows), 1),
        "avg_detection_recall": round(sum(recalls) / len(recalls), 2) if recalls else None,
        "rows": rows,
    }
    RUNS_DIR.mkdir(exist_ok=True)
    out = RUNS_DIR / f"bench-{time.strftime('%Y%m%d-%H%M%S')}.json"
    out.write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"}, indent=2))
    for r in rows:
        print(f"{r['overall']:<14} traps={r['traps']} steps={r['steps']:<3} ${r['cost_usd']:<7} {r['minutes']}m recall={r['recall']} {r['url']}")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
