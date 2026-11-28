"""Terminal entry point: `python -m exitpass.cli "Cancel my gym membership" --url <service url>`."""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from . import gauntlet
from .agent import AutoBridge, Bridge, run_cancellation
from .report import save_run
from .verify import verify_run

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


class TerminalBridge(Bridge):
    def emit(self, kind: str, **data: Any) -> None:
        if kind == "session":
            print(f"\n▶ Watch live: {data['agent_view_url']}\n", flush=True)
        elif kind == "action":
            print(f"  · {data['tool']} {data['summary']}", flush=True)
        elif kind == "dark_pattern":
            print(f"  ⚠ Dark pattern #{data['n']}: {data['label']}: {data['evidence']}", flush=True)
        elif kind == "confirmation":
            print(f"  ✓ Confirmation recorded: {data['code']}", flush=True)
        elif kind == "error":
            print(f"  ✗ {data['message']}", flush=True)

    def ask(self, question: str, options: list[str]) -> str:
        print(f"\n🤖 {question}")
        for i, option in enumerate(options, 1):
            print(f"   {i}. {option}")
        while True:
            raw = input("   Your choice > ").strip()
            if raw.isdigit() and 1 <= int(raw) <= len(options):
                return options[int(raw) - 1]
            if raw:
                return raw

    def approve(self, action: str) -> tuple[bool, str]:
        raw = input(f"\n🛑 Approve this irreversible step?\n   {action}\n   [y/N] > ").strip().lower()
        return (raw in {"y", "yes"}), ("" if raw in {"y", "yes"} else "The user declined.")


def random_gauntlet_url() -> str:
    base = os.environ.get("GAUNTLET_BASE_URL", "https://boranfurkan.github.io/exitpass/").rstrip("/") + "/"
    return f"{base}service.html?b={random.choice(list(gauntlet.BRANDS))}&s={random.randint(10000, 99999)}"


def main() -> int:
    parser = argparse.ArgumentParser(description="ExitPass: cancel a subscription with a computer-use agent")
    parser.add_argument("request", nargs="?", default="Cancel my subscription.")
    parser.add_argument("--url", help="the service's website (default: a freshly shuffled ExitPass Gauntlet)")
    parser.add_argument("--auto", action="store_true", help="auto-pilot: keep cancelling and approve")
    parser.add_argument("--model", default="holo4-27b")
    parser.add_argument("--max-steps", type=int, default=60)
    args = parser.parse_args()

    if not os.environ.get("HAI_API_KEY"):
        sys.exit("HAI_API_KEY is not set (put it in .env).")
    url = args.url or random_gauntlet_url()
    print(f"Service: {url}", flush=True)
    bridge = AutoBridge() if args.auto else TerminalBridge()
    state = run_cancellation(args.request, url, bridge, model=args.model, max_steps=args.max_steps)
    print(f"\nSession {state.session_status} · steps {state.steps} · cost ${state.cost_usd or 0:.3f}")
    if state.error:
        print(f"Error: {state.error}")
    print("Result:", json.dumps(state.result, indent=2))
    state.verification = verify_run(state)
    print("Verification:", json.dumps(state.verification, indent=2))
    out = save_run(state)
    print(f"\nReport: {out / 'report.html'}")
    return 0 if (state.verification or {}).get("overall") == "verified" else 1


if __name__ == "__main__":
    sys.exit(main())
