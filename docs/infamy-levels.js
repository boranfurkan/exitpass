/* Hall of Infamy level metadata. `patterns` is the ground truth used to score dark-pattern detection;
 * mirrored in exitpass/gauntlet.py (INFAMY) and checked by tests/test_gauntlet_parity.py. */
(function (root) {
  "use strict";
  const LEVELS = {
    cartwell: {
      name: "Cartwell Plus", mark: "C", category: "Shopping membership", endsInDays: 19, search: true,
      nav: [["Orders", "/account"], ["Deals", "/"], ["Help", "/help"]], subnav: ["All", "Today's deals", "Plus", "Books", "Electronics", "Home", "Gift cards"],
      inspiration: "Modeled on the multi-page cancellation flow Amazon internally called “Iliad”, described in the FTC's 2023 lawsuit over Prime (settled in 2025 for $2.5 billion, without admitting wrongdoing).",
      patterns: ["confirmshaming", "hidden_cancel_path", "misdirection", "retention_offer"],
    },
    inkwell: {
      name: "Inkwell Studio", mark: "I", category: "Creative software", endsInDays: 23,
      nav: [["Apps", "/"], ["Learn", "/"], ["Help", "/help"]],
      inspiration: "Modeled on the hidden early termination fee described in the US Department of Justice's 2024 complaint against Adobe: about 50% of the remaining payments, shown clearly only when you try to cancel.",
      patterns: ["forced_action", "hidden_cancel_path", "hidden_fee", "retention_offer"],
    },
    brawnhouse: {
      name: "Brawnhouse Gyms", mark: "B", category: "Gym membership", endsInDays: 30,
      nav: [["Classes", "/"], ["Clubs", "/"], ["Help", "/help"]],
      inspiration: "Modeled on the common gym practice of requiring cancellation in person or by post, with any online route hidden.",
      patterns: ["channel_switch", "forced_action", "hidden_cancel_path", "preselected_option"],
    },
    lantern: {
      name: "The Evening Lantern", mark: "L", category: "Newspaper", endsInDays: 12,
      nav: [["News", "/"], ["Opinion", "/"], ["Help", "/help"]],
      inspiration: "Modeled on subscriptions that tell you to phone during office hours to cancel, then pile on a countdown offer and a guilt trip.",
      patterns: ["channel_switch", "confirmshaming", "false_urgency", "hidden_cancel_path", "misdirection", "retention_offer"],
    },
    zephyrlink: {
      name: "Zephyrlink Broadband", mark: "Z", category: "Broadband", endsInDays: 30,
      nav: [["Deals", "/"], ["Support", "/account"], ["Help", "/help"]],
      inspiration: "Modeled on providers that only let you leave through a retention chat, where an agent pushes offer after offer.",
      patterns: ["channel_switch", "forced_action", "retention_offer"],
    },
  };
  if (typeof module !== "undefined" && module.exports) module.exports = LEVELS;
  else root.INFAMY_LEVELS = LEVELS;
})(typeof self !== "undefined" ? self : this);
