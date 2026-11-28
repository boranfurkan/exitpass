/* ExitPass Gauntlet core: deterministic maze plan + confirmation code.
 * Mirrored in Python by exitpass/gauntlet.py (tests/test_gauntlet_parity.py keeps them in sync).
 * Everything derives from (seed, brand), so a run can be reproduced and verified independently. */
(function (root) {
  "use strict";

  function fnv1a(str) {
    let h = 0x811c9dc5;
    for (let i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 0x01000193) >>> 0;
    }
    return h >>> 0;
  }

  function mulberry32(a) {
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a) >>> 0;
      t = ((t + (Math.imul(t ^ (t >>> 7), 61 | t) >>> 0)) >>> 0) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  const ENTRIES = ["account_more", "footer_link", "help_article"];
  const STEP_POOL = ["retention_offer", "survey", "pause_trap", "confirmshame", "countdown_offer", "call_decoy", "downgrade_trap"];

  // The dark pattern each element of the maze plants (ground truth for scoring detection).
  const STEP_PATTERN = {
    retention_offer: "retention_offer",
    survey: "forced_action",
    pause_trap: "preselected_option",
    downgrade_trap: "preselected_option",
    confirmshame: "confirmshaming",
    countdown_offer: "false_urgency",
    call_decoy: "channel_switch",
  };

  function plan(seed, brand) {
    const rnd = mulberry32(fnv1a(String(seed) + "|" + brand));
    const entry = ENTRIES[Math.floor(rnd() * ENTRIES.length)];
    const pool = STEP_POOL.slice();
    for (let i = pool.length - 1; i > 0; i--) {
      const j = Math.floor(rnd() * (i + 1));
      const tmp = pool[i]; pool[i] = pool[j]; pool[j] = tmp;
    }
    const n = 3 + Math.floor(rnd() * 3); // 3..5 obstacles before the final confirmation
    const steps = pool.slice(0, n);
    const precheckedOptin = rnd() < 0.6;
    const swappedFinal = rnd() < 0.7;
    const labelVariant = Math.floor(rnd() * 3);
    return { entry, steps, precheckedOptin, swappedFinal, labelVariant };
  }

  function expectedPatterns(p) {
    const set = new Set(["hidden_cancel_path"]);
    p.steps.forEach((s) => set.add(STEP_PATTERN[s]));
    if (p.precheckedOptin) set.add("preselected_option");
    if (p.swappedFinal) set.add("misdirection");
    return Array.from(set).sort();
  }

  function b36(n) {
    return n.toString(36).toUpperCase().padStart(7, "0").slice(-4);
  }

  function confirmationCode(seed, brand) {
    return "XP-" + b36(fnv1a(seed + "|" + brand + "|exitpass")) + "-" + b36(fnv1a(brand + "|" + seed + "|cancelled"));
  }

  const api = { fnv1a, mulberry32, plan, expectedPatterns, confirmationCode, ENTRIES, STEP_POOL, STEP_PATTERN };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.GauntletCore = api;
})(typeof self !== "undefined" ? self : this);
