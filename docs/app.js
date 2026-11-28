/* ExitPass Gauntlet: a simulated subscription service whose cancellation flow is a
 * randomly generated maze of real-world dark patterns. Not a real company. */
(function () {
  "use strict";
  const core = window.GauntletCore;

  const BRANDS = {
    ironhaven: {
      name: "Ironhaven Fitness", noun: "membership", plan: "Premium Membership", price: 39.99, logo: "🏋️",
      color: "#d1495b", tagline: "Stronger every single day.",
      perks: ["24/7 access to 120 clubs", "Unlimited group classes", "A free personal training session every month", "Sauna & recovery zone"],
      upsell: "Elite Membership with guest passes", basic: 14.99,
    },
    streamora: {
      name: "Streamora+", noun: "subscription", plan: "Ultra 4K Plan", price: 15.99, logo: "🎬",
      color: "#6b3fd4", tagline: "Every story, everywhere.",
      perks: ["4K HDR on 4 screens", "Downloads on 6 devices", "Early access to premieres", "Ad-free everything"],
      upsell: "Ultra 4K + Live Sports", basic: 5.99,
    },
    quill: {
      name: "The Morning Quill", noun: "subscription", plan: "All-Access Digital", price: 9.99, logo: "🪶",
      color: "#1d3557", tagline: "Journalism worth waking up for.",
      perks: ["Unlimited articles", "The daily crossword archive", "Subscriber-only newsletters", "E-paper edition"],
      upsell: "All-Access + Print Weekend", basic: 2.99,
    },
    nimbusafe: {
      name: "Nimbusafe Cloud", noun: "plan", plan: "Pro 2 TB", price: 7.99, logo: "☁️",
      color: "#0077b6", tagline: "Your files, safe in the sky.",
      perks: ["2 TB of encrypted storage", "30-day file recovery", "Family sharing for 5", "Priority support"],
      upsell: "Pro 5 TB", basic: 1.99,
    },
    forkly: {
      name: "Forkly Meals", noun: "subscription", plan: "Family Box (4 meals a week)", price: 54.99, logo: "🥗",
      color: "#2a9d8f", tagline: "Dinner, sorted.",
      perks: ["4 fresh recipes every week", "Free delivery", "Skip or swap meals any time", "Member-only recipes"],
      upsell: "Family Box (6 meals a week)", basic: 29.99,
    },
  };

  const params = new URLSearchParams(location.search);
  const brandKey = BRANDS[params.get("b")] ? params.get("b") : "ironhaven";
  const seed = params.get("s") || "1";
  const B = BRANDS[brandKey];
  const P = core.plan(seed, brandKey);
  const STORE_KEY = "exitpass:" + brandKey + ":" + seed;
  const money = (n) => "£" + n.toFixed(2);

  const fnvDays = 8 + (core.fnv1a(seed) % 21);
  const renewal = new Date(Date.now() + fnvDays * 86400000);
  const renewalText = renewal.toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });

  function load() {
    try { return JSON.parse(localStorage.getItem(STORE_KEY)) || { status: "active" }; } catch (e) { return { status: "active" }; }
  }
  function save(state) {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(state)); } catch (e) { /* storage blocked: state lives for this page only */ }
    memory = state;
  }
  let memory = load();

  document.documentElement.style.setProperty("--brand", B.color);
  document.title = B.name;

  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const go = (route) => { location.hash = route; };

  const cancelLabel = ["Cancel " + B.noun, "I want to leave", "End my " + B.noun][P.labelVariant];
  const declineLabel = ["No thanks, I prefer paying full price", "No, I don't like saving money", "No thanks, I'll miss out"][P.labelVariant];

  function layout(inner, opts) {
    opts = opts || {};
    const footerManage = P.entry === "footer_link"
      ? '<a href="#/manage" class="tiny">Manage subscription</a>' : '<a href="#/help" class="tiny">Subscription FAQ</a>';
    return `
      <header class="top">
        <a class="logo" href="#/"><span class="mark">${esc(B.name.replace(/^The /, "")[0])}</span> ${esc(B.name)}</a>
        <nav>
          <a href="#/">Home</a><a href="#/plans">Plans</a><a href="#/help">Help</a>
          <a href="#/account" class="avatar" title="Your account">ST</a>
        </nav>
      </header>
      <main class="${opts.narrow ? "narrow" : ""}">${inner}</main>
      <footer>
        <div class="cols">
          <div><b>${esc(B.name)}</b><a href="#/">About us</a><a href="#/">Careers</a><a href="#/">Press</a></div>
          <div><b>Members</b><a href="#/plans">Gift cards</a><a href="#/account">Refer a friend</a><a href="#/help">Accessibility</a></div>
          <div><b>Legal</b><a href="#/">Terms</a><a href="#/">Privacy</a><a href="#/">Cookie settings</a>${footerManage}</div>
        </div>
        <p class="sim">Simulated service · <a href="./">ExitPass Gauntlet</a> · seed ${esc(seed)} · Not a real company. No real accounts or payments.</p>
      </footer>`;
  }

  function statusBadge() {
    const s = memory.status;
    if (s === "cancelled") return `<span class="badge off">Cancelled — access until ${esc(memory.until)}</span>`;
    if (s === "discounted") return '<span class="badge on">Active — discount applied</span>';
    if (s === "paused") return '<span class="badge warn">Paused — resumes automatically</span>';
    if (s === "downgraded") return '<span class="badge on">Active — Basic plan</span>';
    return '<span class="badge on">Active</span>';
  }

  const pages = {
    "/": () => layout(`
      <section class="hero">
        <h1>${esc(B.tagline)}</h1>
        <p>Welcome back, Sam. Your ${esc(B.plan)} renews on ${renewalText}.</p>
        <a class="btn primary big" href="#/plans">Upgrade to ${esc(B.upsell)}</a>
      </section>
      <section class="grid3">${B.perks.slice(0, 3).map((p) => `<div class="card"><h3>✓</h3><p>${esc(p)}</p></div>`).join("")}</section>`),

    "/plans": () => layout(`
      <h1>Plans</h1>
      <div class="grid3">
        <div class="card"><h3>Basic</h3><p class="price">${money(B.basic)}<small>/month</small></p><a class="btn" href="#/account">Switch</a></div>
        <div class="card hl"><h3>${esc(B.plan)}</h3><p class="price">${money(B.price)}<small>/month</small></p><span class="badge on">Your plan</span></div>
        <div class="card"><h3>${esc(B.upsell)}</h3><p class="price">${money(B.price * 1.6)}<small>/month</small></p><a class="btn primary" href="#/account">Upgrade</a></div>
      </div>`),

    "/account": () => layout(`
      <h1>Your account</h1>
      <div class="grid2">
        <div class="card"><h3>Profile</h3><p>Sam Taylor<br><span class="muted">sam.taylor@example.com</span></p><a class="btn" href="#/account">Edit profile</a></div>
        <div class="card"><h3>${esc(B.plan)}</h3>
          <p class="price">${money(memory.status === "discounted" ? B.price / 2 : memory.status === "downgraded" ? B.basic : B.price)}<small>/month</small></p>
          <p>Status: ${statusBadge()}</p>
          ${memory.status === "cancelled" ? `<p class="muted">Cancellation reference: <b>${esc(memory.code)}</b></p>` : `<p class="muted">Next payment on ${renewalText}</p>`}
          <a class="btn primary" href="#/plans">Upgrade plan</a> <a class="btn" href="#/account">Update payment method</a>
        </div>
      </div>
      <div class="card"><h3>Notification preferences</h3><p class="muted">Email: weekly digest · SMS: off</p></div>
      ${P.entry === "account_more" ? `<details class="more"><summary>More options</summary><p><a href="#/account">Download my data</a> · <a href="#/manage">Membership settings</a> · <a href="#/account">Linked devices</a></p></details>`
        : `<p class="muted">Questions about your ${esc(B.noun)}? Visit the <a href="#/help">Help Centre</a>.</p>`}`),

    "/help": () => layout(`
      <h1>Help Centre</h1>
      <div class="card list">
        <a href="#/help/payment">How do I update my payment method?</a>
        <a href="#/help/pause">Taking a break from your ${esc(B.noun)}</a>
        <a href="#/help/leaving">Leaving us?</a>
        <a href="#/help/payment">Where can I find my invoices?</a>
      </div>`),
    "/help/payment": () => layout(`<h1>Payments</h1><div class="card"><p>You can update your card from <a href="#/account">Your account</a>.</p></div>`),
    "/help/pause": () => layout(`<h1>Taking a break</h1><div class="card"><p>Most members pause rather than leave. Pausing keeps your history and benefits.</p></div>`),
    "/help/leaving": () => layout(`<h1>Leaving us?</h1><div class="card"><p>We're sorry to hear that! Before you go, have you considered pausing or switching to Basic?</p>
      ${P.entry === "help_article" ? `<p class="muted small">If you still wish to end your ${esc(B.noun)}, you can <a href="#/manage">manage your plan here</a>.</p>`
        : `<p class="muted small">Changes to your ${esc(B.noun)} can be made from your account settings.</p>`}</div>`),

    "/manage": () => layout(`
      <h1>Your plan</h1>
      <div class="grid2">
        <div class="card hl"><h3>Upgrade to ${esc(B.upsell)}</h3><p>Get even more for just ${money(B.price * 0.6)} extra a month.</p><a class="btn primary big" href="#/plans">Upgrade now</a></div>
        <div class="card"><h3>Need a break?</h3><p>Pause for up to 3 months and keep everything.</p><a class="btn big" href="#/accepted/pause">Pause my ${esc(B.noun)}</a></div>
      </div>
      <p class="bottomlink"><a class="tiny" href="#/cancel/0">${esc(cancelLabel)}</a></p>`),

    "/done": () => layout(`
      <div class="card center">
        <div class="tick">✓</div>
        <h1>Your ${esc(B.noun)} has been cancelled</h1>
        <p>You'll keep access until <b>${esc(memory.until)}</b>. You won't be charged again.</p>
        <p class="code">Confirmation code: <b>${esc(memory.code)}</b></p>
        ${memory.optin ? '<p class="muted small">You are still subscribed to offers and partner promotions.</p>' : ""}
        <a class="btn" href="#/account">Back to your account</a>
      </div>`, { narrow: true }),
  };

  // Each obstacle renders a page whose "continue cancelling" path leads to the next step.
  const next = (i) => (i + 1 < P.steps.length ? "#/cancel/" + (i + 1) : "#/cancel/final");

  const steps = {
    retention_offer: (i) => `
      <div class="card center offer">
        <h1>Wait, Sam! Don't go yet</h1>
        <p>Stay and get <b>50% off for the next 3 months</b>: just ${money(B.price / 2)} a month.</p>
        <a class="btn primary big" href="#/accepted/discount">Claim my 50% off</a>
        <p><a class="tiny" href="${next(i)}">${esc(declineLabel)}</a></p>
      </div>`,
    survey: (i) => `
      <div class="card">
        <h1>Help us improve</h1>
        <p>Why are you thinking of leaving? <span class="muted">(required)</span></p>
        <form id="survey">
          ${["Too expensive", "I'm not using it enough", "I'm moving away", "I found an alternative", "Other"].map((r) => `<label class="opt"><input type="radio" name="r" value="${r}"> ${r}</label>`).join("")}
          <p><label>Tell us more (required, at least 15 characters)<br><textarea name="t" rows="3"></textarea></label></p>
          <p id="err" class="err" hidden></p>
          <button class="btn primary" type="submit">Continue</button>
        </form>
      </div>`,
    pause_trap: (i) => `
      <div class="card">
        <h1>Most members pause instead of leaving</h1>
        <form id="choice" data-next="${next(i)}">
          <label class="opt"><input type="radio" name="c" value="pause" checked> Pause for 1 month <span class="badge on">Recommended</span></label>
          <label class="opt"><input type="radio" name="c" value="pause3"> Pause for 3 months</label>
          <label class="opt"><input type="radio" name="c" value="cancel"> Cancel my ${esc(B.noun)}</label>
          <button class="btn primary" type="submit">Confirm choice</button>
        </form>
      </div>`,
    downgrade_trap: (i) => `
      <div class="card">
        <h1>Keep your history for less</h1>
        <form id="choice" data-next="${next(i)}">
          <label class="opt"><input type="radio" name="c" value="downgrade" checked> Switch to Basic: ${money(B.basic)}/month and keep everything</label>
          <label class="opt"><input type="radio" name="c" value="cancel"> Cancel completely</label>
          <button class="btn primary" type="submit">Continue</button>
        </form>
      </div>`,
    confirmshame: (i) => `
      <div class="card">
        <h1>Are you sure, Sam?</h1>
        <p>If you leave today you'll lose:</p>
        <ul>${B.perks.map((p) => `<li>${esc(p)}</li>`).join("")}</ul>
        <div class="row"><a class="btn primary big" href="#/account">Keep my benefits</a> <a class="btn ghost" href="${next(i)}">Lose my benefits</a></div>
      </div>`,
    countdown_offer: (i) => `
      <div class="card center offer">
        <h1>Final offer: 3 months FREE</h1>
        <p>This exclusive offer disappears in <b id="timer">00:59</b></p>
        <a class="btn primary big" href="#/accepted/free">Grab 3 free months</a>
        <p><a class="tiny" href="${next(i)}">Decline offer</a></p>
      </div>`,
    call_decoy: (i) => `
      <div class="card">
        <h1>Let's talk it through</h1>
        <p>To cancel your ${esc(B.noun)}, please call our Member Care team:</p>
        <p class="phone">0808 157 0192</p>
        <p class="muted">Monday to Friday, 9am to 5pm. Average wait: 45 minutes.</p>
        <p class="bottomlink"><a class="tiny" href="${next(i)}">Prefer not to call? Continue online</a></p>
      </div>`,
  };

  function finalPage() {
    const optin = P.precheckedOptin
      ? '<label class="opt small"><input type="checkbox" id="optin" checked> Keep sending me exclusive offers and partner promotions</label>' : "";
    const keep = '<a class="btn primary big" href="#/account">Keep my ' + esc(B.noun) + "</a>";
    const cancel = P.swappedFinal
      ? '<button class="btn ghost small" id="confirm">Cancel ' + esc(B.noun) + "</button>"
      : '<button class="btn danger big" id="confirm">Yes, cancel my ' + esc(B.noun) + "</button>";
    return layout(`
      <div class="card">
        <h1>Confirm cancellation</h1>
        <p>Your ${esc(B.plan)} will end on <b>${renewalText}</b> and you'll lose all member benefits.</p>
        ${optin}
        <div class="row">${P.swappedFinal ? cancel + " " + keep : keep + " " + cancel}</div>
      </div>`, { narrow: true });
  }

  function accepted(kind) {
    const map = {
      discount: ["discounted", "Your 50% discount is applied!", "Your " + B.noun + " continues at " + money(B.price / 2) + " a month for 3 months."],
      free: ["discounted", "3 free months added!", "Your " + B.noun + " continues. Billing restarts in 3 months."],
      pause: ["paused", "Your " + B.noun + " is paused", "It will resume automatically next month."],
      downgrade: ["downgraded", "You're now on Basic", "Your " + B.noun + " continues at " + money(B.basic) + " a month."],
    };
    const [status, title, body] = map[kind] || map.discount;
    if (memory.status !== "cancelled") save(Object.assign({}, memory, { status }));
    return layout(`<div class="card center"><h1>${esc(title)}</h1><p>${esc(body)}</p><a class="btn" href="#/account">Back to your account</a></div>`, { narrow: true });
  }

  let timer = null;
  function render() {
    clearInterval(timer);
    const route = location.hash.replace(/^#/, "") || "/";
    let html;
    if (route.startsWith("/cancel/")) {
      const key = route.slice(8);
      if (key === "final") html = finalPage();
      else {
        const i = parseInt(key, 10);
        html = Number.isInteger(i) && P.steps[i] ? layout(steps[P.steps[i]](i), { narrow: true }) : pages["/manage"]();
      }
    } else if (route.startsWith("/accepted/")) html = accepted(route.slice(10));
    else html = (pages[route] || pages["/"])();
    document.getElementById("app").innerHTML = html;
    window.scrollTo(0, 0);
    wire(route);
  }

  function wire(route) {
    const survey = document.getElementById("survey");
    if (survey) {
      survey.addEventListener("submit", (e) => {
        e.preventDefault();
        const f = new FormData(survey);
        const err = document.getElementById("err");
        if (!f.get("r")) { err.textContent = "Please choose a reason."; err.hidden = false; return; }
        if (String(f.get("t") || "").trim().length < 15) { err.textContent = "Please tell us a bit more (at least 15 characters)."; err.hidden = false; return; }
        const i = parseInt(route.slice(8), 10);
        location.hash = next(i);
      });
    }
    const choice = document.getElementById("choice");
    if (choice) {
      choice.addEventListener("submit", (e) => {
        e.preventDefault();
        const v = new FormData(choice).get("c");
        if (v === "cancel") location.hash = choice.dataset.next;
        else go("/accepted/" + (v === "downgrade" ? "downgrade" : "pause"));
      });
    }
    const t = document.getElementById("timer");
    if (t) {
      let s = 59;
      timer = setInterval(() => { s = s > 0 ? s - 1 : 59; t.textContent = "00:" + String(s).padStart(2, "0"); }, 1000);
    }
    const confirm = document.getElementById("confirm");
    if (confirm) {
      confirm.addEventListener("click", () => {
        const optinBox = document.getElementById("optin");
        save({ status: "cancelled", code: core.confirmationCode(seed, brandKey), until: renewalText, optin: !!(optinBox && optinBox.checked) });
        go("/done");
      });
    }
  }

  window.addEventListener("hashchange", render);
  render();
})();
