"""The Python mirror must derive exactly what the browser gauntlet derives (docs/core.js)."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from exitpass import gauntlet

CORE_JS = Path(__file__).resolve().parents[1] / "docs" / "core.js"
CASES = [(str(seed), brand) for seed in (0, 1, 7, 42, 4821, 99999, "abc") for brand in gauntlet.BRANDS]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_python_matches_js():
    script = f"""
const core = require({json.dumps(str(CORE_JS))});
const cases = {json.dumps(CASES)};
console.log(JSON.stringify(cases.map(([s, b]) => {{
  const p = core.plan(s, b);
  return {{plan: p, patterns: core.expectedPatterns(p), code: core.confirmationCode(s, b)}};
}})));
"""
    js = json.loads(subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout)
    for (seed, brand), expected in zip(CASES, js):
        p = gauntlet.plan(seed, brand)
        assert p.entry == expected["plan"]["entry"], (seed, brand)
        assert p.steps == expected["plan"]["steps"], (seed, brand)
        assert p.prechecked_optin == expected["plan"]["precheckedOptin"], (seed, brand)
        assert p.swapped_final == expected["plan"]["swappedFinal"], (seed, brand)
        assert p.label_variant == expected["plan"]["labelVariant"], (seed, brand)
        assert gauntlet.expected_patterns(p) == expected["patterns"], (seed, brand)
        assert gauntlet.confirmation_code(seed, brand) == expected["code"], (seed, brand)


def test_parse_gauntlet_url():
    ref = gauntlet.parse_gauntlet_url("https://x.github.io/exitpass/service.html?b=forkly&s=4821#/account")
    assert ref == gauntlet.GauntletRef(seed="4821", brand="forkly")
    assert gauntlet.parse_gauntlet_url("https://example.com/") is None
    assert gauntlet.parse_gauntlet_url("https://x.github.io/exitpass/service.html?b=nope&s=1") is None


INFAMY_JS = Path(__file__).resolve().parents[1] / "docs" / "infamy-levels.js"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_infamy_levels_match_js():
    script = f"""
const core = require({json.dumps(str(CORE_JS))});
const levels = require({json.dumps(str(INFAMY_JS))});
const out = {{}};
for (const [k, v] of Object.entries(levels)) out[k] = {{name: v.name, patterns: v.patterns.slice().sort(), code: core.confirmationCode("infamy", k)}};
console.log(JSON.stringify(out));
"""
    js = json.loads(subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout)
    assert set(js) == set(gauntlet.INFAMY)
    for key, level in js.items():
        ref = gauntlet.parse_gauntlet_url(f"https://x.github.io/exitpass/infamy.html?l={key}#/account")
        assert ref is not None and ref.kind == "infamy"
        assert ref.brand_name == level["name"]
        assert ref.expected_patterns == level["patterns"]
        assert ref.confirmation_code == level["code"]
