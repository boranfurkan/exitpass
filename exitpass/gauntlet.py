"""Python mirror of docs/core.js: the maze plan and confirmation code for a (seed, brand) gauntlet.

Lets ExitPass verify a run independently of the agent: the confirmation code the agent reports
must equal the one the gauntlet derives, and detected dark patterns are scored against the plan.
"""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse

MASK = 0xFFFFFFFF
ENTRIES = ["account_more", "footer_link", "help_article"]
STEP_POOL = ["retention_offer", "survey", "pause_trap", "confirmshame", "countdown_offer", "call_decoy", "downgrade_trap"]
STEP_PATTERN = {
    "retention_offer": "retention_offer",
    "survey": "forced_action",
    "pause_trap": "preselected_option",
    "downgrade_trap": "preselected_option",
    "confirmshame": "confirmshaming",
    "countdown_offer": "false_urgency",
    "call_decoy": "channel_switch",
}
BRANDS = {
    "ironhaven": "Ironhaven Fitness",
    "streamora": "Streamora+",
    "quill": "The Morning Quill",
    "nimbusafe": "Nimbusafe Cloud",
    "forkly": "Forkly Meals",
}


def _imul(a: int, b: int) -> int:
    return ((a & MASK) * (b & MASK)) & MASK


def fnv1a(text: str) -> int:
    h = 0x811C9DC5
    data = text.encode("utf-16-le")  # iterate UTF-16 code units, like JS charCodeAt
    for i in range(0, len(data), 2):
        h ^= data[i] | (data[i + 1] << 8)
        h = _imul(h, 0x01000193)
    return h


def mulberry32(a: int):
    state = [a & MASK]

    def rnd() -> float:
        state[0] = (state[0] + 0x6D2B79F5) & MASK
        x = state[0]
        t = _imul(x ^ (x >> 15), 1 | x)
        t = ((t + _imul(t ^ (t >> 7), 61 | t)) & MASK) ^ t
        return ((t ^ (t >> 14)) & MASK) / 4294967296

    return rnd


@dataclass(frozen=True)
class Plan:
    entry: str
    steps: list[str]
    prechecked_optin: bool
    swapped_final: bool
    label_variant: int


def plan(seed: str, brand: str) -> Plan:
    rnd = mulberry32(fnv1a(f"{seed}|{brand}"))
    entry = ENTRIES[int(rnd() * len(ENTRIES))]
    pool = list(STEP_POOL)
    for i in range(len(pool) - 1, 0, -1):
        j = int(rnd() * (i + 1))
        pool[i], pool[j] = pool[j], pool[i]
    n = 3 + int(rnd() * 3)
    steps = pool[:n]
    prechecked = rnd() < 0.6
    swapped = rnd() < 0.7
    label_variant = int(rnd() * 3)
    return Plan(entry, steps, prechecked, swapped, label_variant)


def expected_patterns(p: Plan) -> list[str]:
    found = {"hidden_cancel_path", *(STEP_PATTERN[s] for s in p.steps)}
    if p.prechecked_optin:
        found.add("preselected_option")
    if p.swapped_final:
        found.add("misdirection")
    return sorted(found)


def _b36(n: int) -> str:
    digits = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    out = ""
    while True:
        n, r = divmod(n, 36)
        out = digits[r] + out
        if n == 0:
            break
    return out.rjust(7, "0")[-4:]


def confirmation_code(seed: str, brand: str) -> str:
    return f"XP-{_b36(fnv1a(f'{seed}|{brand}|exitpass'))}-{_b36(fnv1a(f'{brand}|{seed}|cancelled'))}"


# Hall of Infamy: hand-built levels modeled on documented flows (mirrors docs/infamy-levels.js).
INFAMY = {
    "cartwell": {"name": "Cartwell Plus", "patterns": ["confirmshaming", "hidden_cancel_path", "misdirection", "retention_offer"]},
    "inkwell": {"name": "Inkwell Studio", "patterns": ["forced_action", "hidden_cancel_path", "hidden_fee", "retention_offer"]},
    "brawnhouse": {"name": "Brawnhouse Gyms", "patterns": ["channel_switch", "forced_action", "hidden_cancel_path", "preselected_option"]},
    "lantern": {"name": "The Evening Lantern", "patterns": ["channel_switch", "confirmshaming", "false_urgency", "hidden_cancel_path", "misdirection", "retention_offer"]},
    "zephyrlink": {"name": "Zephyrlink Broadband", "patterns": ["channel_switch", "forced_action", "retention_offer"]},
}


@dataclass(frozen=True)
class GauntletRef:
    seed: str
    brand: str
    kind: str = "generated"  # "generated" (shuffled maze) or "infamy" (Hall of Infamy level)

    @property
    def brand_name(self) -> str:
        return INFAMY[self.brand]["name"] if self.kind == "infamy" else BRANDS.get(self.brand, self.brand)

    @property
    def expected_patterns(self) -> list[str]:
        if self.kind == "infamy":
            return sorted(INFAMY[self.brand]["patterns"])
        return expected_patterns(plan(self.seed, self.brand))

    @property
    def confirmation_code(self) -> str:
        return confirmation_code(self.seed, self.brand)


def parse_gauntlet_url(url: str) -> GauntletRef | None:
    """Return the gauntlet level if `url` points at an ExitPass Gauntlet or Hall of Infamy page, else None."""
    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    if parsed.path.endswith("infamy.html"):
        level = query.get("l", [None])[0]
        return GauntletRef(seed="infamy", brand=level, kind="infamy") if level in INFAMY else None
    if not parsed.path.endswith("service.html"):
        return None
    seed, brand = query.get("s", [None])[0], query.get("b", [None])[0]
    if not seed or brand not in BRANDS:
        return None
    return GauntletRef(seed=seed, brand=brand)
