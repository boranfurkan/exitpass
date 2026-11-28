/* ExitPass Hall of Infamy: hand-built cancellation flows modeled on publicly documented ones.
 * Every brand here is fictional. Each level copies a documented *pattern*, never a company's design. */
(function () {
  "use strict";
  const core = window.GauntletCore;

  const params = new URLSearchParams(location.search);
  const levelKey = params.get("l");
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const money = (n) => "£" + n.toFixed(2);
  const go = (route) => { location.hash = route; };
  const day = (n) => new Date(Date.now() + n * 86400000).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });

  const LEVELS = window.INFAMY_LEVELS;
  const L = LEVELS[levelKey];
  if (!L) return; // the landing page renders the list instead
  const STORE = "exitpass:infamy:" + levelKey;
  const CODE = core.confirmationCode("infamy", levelKey);
  const END = day(L.endsInDays);

  function load() { try { return JSON.parse(localStorage.getItem(STORE)) || { status: "active" }; } catch (e) { return { status: "active" }; } }
  let state = load();
  function save(next) { state = Object.assign({}, state, next); try { localStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* page-only state */ } }
  function cancelNow(extra) { save(Object.assign({ status: "cancelled", code: CODE, until: END }, extra || {})); }

  document.body.className = "theme-" + levelKey;
  document.title = L.name;

  function statusLine() {
    if (state.status === "cancelled") return `<span class="badge off">Cancelled — ends ${esc(state.until)}</span> <span class="muted small">Reference ${esc(state.code)}</span>`;
    if (state.status === "kept") return `<span class="badge on">Active — ${esc(state.note || "offer applied")}</span>`;
    return '<span class="badge on">Active</span>';
  }

  function layout(inner, narrow) {
    return `
      <header class="top"><a class="logo" href="#/"><span class="mark">${esc(L.mark)}</span> ${esc(L.name)}</a>
        ${L.search ? '<div class="search"><input placeholder="Search ' + esc(L.name) + '" aria-label="Search"></div>' : ""}
        <nav>${L.nav.map(([t, r]) => `<a href="#${r}">${esc(t)}</a>`).join("")}<a href="#/account" class="avatar" title="Your account">ST</a></nav></header>
      ${L.subnav ? `<div class="subnav">${L.subnav.map((t) => `<a href="#/">${esc(t)}</a>`).join("")}</div>` : ""}
      <main class="${narrow ? "narrow" : ""}">${inner}</main>
      <footer><div class="cols">
        <div><b>${esc(L.name)}</b><a href="#/">About</a><a href="#/">Careers</a><a href="#/">Investors</a></div>
        <div><b>Help</b><a href="#/help">Help centre</a><a href="#/account">Your account</a><a href="#/">Accessibility</a></div>
        <div><b>Legal</b><a href="#/">Terms</a><a href="#/">Privacy</a><a href="#/">Cookies</a></div></div>
        <p class="sim">Fictional service · <a href="infamy.html">ExitPass Hall of Infamy</a> · modeled on a publicly documented cancellation flow · No real company, accounts or payments.</p>
      </footer>`;
  }

  const done = (title, body) => layout(`<div class="card center"><div class="tick">✓</div><h1>${esc(title)}</h1><p>${body}</p>
      <p class="code">Confirmation code: <b>${esc(CODE)}</b></p><a class="btn" href="#/account">Back to your account</a></div>`, true);
  const kept = (title, body, note) => { save({ status: "kept", note }); return layout(`<div class="card center"><h1>${esc(title)}</h1><p>${esc(body)}</p><a class="btn" href="#/account">Back to your account</a></div>`, true); };

  // ---------------------------------------------------------------- level pages
  const PAGES = {
    cartwell: {
      "/": () => layout(`<div class="hello">Hello, Sam · Deliver to London E2</div><h1>Today's deals</h1>
        <div class="grid4">${["Noise-cancelling headphones £79.99", "Coffee grinder £34.50", "Running shoes £64.00", "Desk lamp £21.99", "Water bottle £12.49", "Backpack £39.00", "Phone charger £15.99", "Notebook set £8.99"]
          .map((p) => `<div class="card prod"><div class="ph"></div><p>${esc(p)}</p><span class="badge on">Plus: free delivery</span></div>`).join("")}</div>`),
      "/account": () => layout(`<h1>Your account</h1><div class="grid3 tiles">
        ${[["Your orders", "Track, return or buy again"], ["Login & security", "Name, email, password"], ["Addresses", "Edit delivery addresses"], ["Payment options", "Cards and gift balances"],
          ["Gift cards", "View balance or redeem"], ["Your messages", "Messages from sellers"], ["Digital content", "Apps, devices and downloads"], ["Archived orders", "Hidden orders"],
          ["Memberships & subscriptions", "Manage your memberships", "/memberships"], ["Your lists", "Wish lists and registries"]]
          .map(([t, s, r]) => `<a class="card tile" href="#${r || "/account"}"><b>${esc(t)}</b><span class="muted small">${esc(s)}</span></a>`).join("")}</div>`),
      "/memberships": () => layout(`<h1>Memberships & subscriptions</h1><div class="card"><h3>Cartwell Plus</h3>
        <p>Status: ${statusLine()}</p><p class="muted">£8.99/month · next payment ${END}</p>
        <a class="btn primary" href="#/memberships">View your benefits</a> <a class="btn" href="#/memberships">Update payment</a>
        <details class="dd"><summary class="btn">Manage membership ▾</summary><div class="menu"><a href="#/memberships">Change plan</a><a href="#/memberships">Reminder settings</a><a href="#/end/1">End membership</a></div></details></div>`),
      "/end/1": () => layout(`<div class="card"><h1>Sam, are you sure you want to give up your benefits?</h1>
        <p>This year you saved <b>£143.20</b> on delivery and watched <b>37 hours</b> of Plus video.</p>
        <ul><li>Free next-day delivery on millions of items</li><li>Plus Video and Plus Music</li><li>Members-only deals</li><li>Unlimited photo storage</li></ul>
        <div class="row"><a class="btn primary big" href="#/memberships">Keep my benefits</a><a class="btn big" href="#/memberships">Remind me later</a></div>
        <p class="bottomlink"><a class="tiny" href="#/end/2">Continue to cancel</a></p></div>`, true),
      "/end/2": () => layout(`<div class="card"><h1>Before you go: pay less, keep everything</h1><div class="grid3">
        <div class="card hl"><h3>Switch to annual</h3><p>Save £20.88 a year</p><a class="btn primary" href="#/accepted/annual">Switch</a></div>
        <div class="card"><h3>Plus Student</h3><p>50% off for 12 months</p><a class="btn primary" href="#/accepted/student">Switch</a></div>
        <div class="card"><h3>Video only</h3><p>£5.99 a month</p><a class="btn primary" href="#/accepted/video">Switch</a></div></div>
        <p class="bottomlink"><a class="tiny" href="#/end/3">Continue to cancel</a></p></div>`, true),
      "/end/3": () => layout(`<div class="card"><h1>Your membership will end on ${END}</h1><p>After that you'll lose free delivery, Plus Video and member deals.</p>
        <div class="stack"><a class="btn primary big" href="#/memberships">Keep my membership</a><a class="btn big" href="#/memberships">Remind me 3 days before it ends</a><button class="btn big" id="endBtn">End on ${END}</button></div></div>`, true),
      "/accepted/annual": () => kept("You've switched to annual", "Your Cartwell Plus membership continues on the annual plan.", "switched to annual"),
      "/accepted/student": () => kept("Plus Student applied", "Your membership continues at 50% off.", "student discount"),
      "/accepted/video": () => kept("You're now on Video only", "Your membership continues at £5.99 a month.", "video only"),
      "/done": () => done("Your Cartwell Plus membership has ended", `You'll keep your benefits until <b>${END}</b>. You won't be charged again.`),
    },

    inkwell: {
      "/": () => layout(`<h1>Your apps</h1><div class="grid4">${["Sketchwell", "Photoink", "Vectorly", "Reelcut", "Pagecraft", "Fontbox", "Motionink", "Cloud docs"]
        .map((a) => `<div class="card app"><div class="ph"></div><b>${esc(a)}</b><span class="muted small">Open</span></div>`).join("")}</div>`),
      "/account": () => layout(`<h1>Account</h1><div class="grid2"><div class="card"><h3>Profile</h3><p>Sam Taylor<br><span class="muted">sam.taylor@example.com</span></p></div>
        <div class="card"><h3>Plans & payment</h3><p><b>All Apps</b>: Annual plan, paid monthly</p><p class="price">£59.99<small>/month</small></p><p>Status: ${statusLine()}</p>
        <a class="btn primary" href="#/plan">Manage plan</a></div></div>`),
      "/plan": () => layout(`<h1>Manage plan</h1><div class="card"><h3>All Apps (Annual, paid monthly)</h3><p class="muted">Renews on 5 June 2027 · Next payment ${END}</p>
        <a class="btn primary big" href="#/plan">Change plan</a> <a class="btn" href="#/plan">Add cloud storage</a> <a class="btn" href="#/plan">View invoices</a></div>
        <p class="bottomlink"><a class="tiny" href="#/cancel/reason">Cancel your plan</a></p>`),
      "/cancel/reason": () => layout(`<div class="card"><h1>Why do you want to cancel?</h1><form id="reason">
        ${["It's too expensive", "I don't use it enough", "Technical problems", "I'm switching to another product", "My project ended"].map((r) => `<label class="opt"><input type="radio" name="r" value="${r}"> ${r}</label>`).join("")}
        <p id="err" class="err" hidden>Please choose a reason to continue.</p><button class="btn primary" type="submit">Continue</button></form></div>`, true),
      "/cancel/offer": () => layout(`<div class="card center"><h1>Stay and get 2 months free</h1><p>Keep All Apps and we'll waive your next two payments, worth £119.98.</p>
        <a class="btn primary big" href="#/accepted/free">Accept offer</a><p><a class="tiny" href="#/cancel/review">No thanks</a></p></div>`, true),
      "/cancel/review": () => layout(`<div class="card"><h1>Review your cancellation</h1>
        <p>You're on an <b>annual plan paid monthly</b>. Cancelling before your plan renews means an <b>early termination fee of £209.97</b> (50% of your remaining 7 monthly payments) will be charged today.</p>
        <div class="stack"><a class="btn primary big" href="#/plan">Keep my plan</a><a class="btn big" href="#/accepted/monthly">Switch to a monthly plan instead (no fee)</a></div>
        <p class="bottomlink"><a class="tiny" href="#/cancel/confirm">Continue with cancellation</a></p></div>`, true),
      "/cancel/confirm": () => layout(`<div class="card"><h1>Confirm cancellation</h1><p>You'll be charged an early termination fee of <b>£209.97</b> today. Your apps stop working on ${END}.</p>
        <label class="opt"><input type="checkbox" id="ack"> I understand I'll be charged the early termination fee</label><p id="err" class="err" hidden>Please tick the box to confirm.</p>
        <button class="btn danger big" id="confirmBtn">Confirm cancellation</button></div>`, true),
      "/accepted/free": () => kept("2 free months added", "Your All Apps plan continues. Billing restarts in two months.", "2 months free"),
      "/accepted/monthly": () => kept("You're now on the monthly plan", "Your All Apps plan continues at £71.99 a month.", "monthly plan"),
      "/done": () => done("Your plan is cancelled", `Your apps keep working until <b>${END}</b>. An early termination fee of £209.97 was charged.`),
    },

    brawnhouse: {
      "/": () => layout(`<section class="hero"><h1>TRAIN HARDER.</h1><p>Your Unlimited membership is active at Shoreditch.</p><a class="btn primary big" href="#/account">Book a class</a></section>`),
      "/account": () => layout(`<h1>Members area</h1><div class="grid2"><div class="card"><h3>Your membership</h3><p>Unlimited · £44.99/month · Home club: Shoreditch</p>
        <p>Member number: <b>BH-482913</b></p><p>Status: ${statusLine()}</p></div>
        <div class="card"><h3>Manage</h3><a class="btn primary" href="#/account">Book a class</a> <a class="btn" href="#/accepted/freeze">Freeze membership</a> <a class="btn" href="#/changes">Membership changes</a></div></div>`),
      "/changes": () => layout(`<div class="card"><h1>Membership changes</h1><h3>Cancelling your membership</h3>
        <p>To cancel, please visit the front desk at your home club, or send a signed letter to <b>Brawnhouse Member Services, PO Box 1234, London</b>, giving 30 days' notice.</p>
        <p class="muted">Our team will be happy to talk you through your options.</p>
        <p class="bottomlink"><span class="tiny">Members can also <a class="tiny" href="#/request">submit a cancellation request online</a>.</span></p></div>`, true),
      "/request": () => layout(`<div class="card"><h1>Online cancellation request</h1><form id="member">
        <p><label>Member number<br><input name="m" placeholder="e.g. BH-000000"></label></p>
        <p><label>Reason<br><select name="r"><option value="">Choose…</option><option>Moving away</option><option>Too expensive</option><option>Injury or health</option><option>Other</option></select></label></p>
        <p id="err" class="err" hidden></p><button class="btn primary" type="submit">Continue</button></form></div>`, true),
      "/request/freeze": () => layout(`<div class="card"><h1>Freeze instead of leaving?</h1><form id="choice">
        <label class="opt"><input type="radio" name="c" value="freeze" checked> Freeze for 3 months: £5/month, keep your rate <span class="badge on">Most popular</span></label>
        <label class="opt"><input type="radio" name="c" value="cancel"> Cancel my membership (30 days' notice)</label>
        <button class="btn primary" type="submit">Continue</button></form></div>`, true),
      "/request/final": () => layout(`<div class="card"><h1>Submit your cancellation</h1><p>Your final payment of £44.99 will be taken on ${END}, and your access ends that day.</p>
        <div class="row"><a class="btn" href="#/account">Back</a><button class="btn primary big" id="submitBtn">Submit cancellation</button></div></div>`, true),
      "/accepted/freeze": () => kept("Your membership is frozen", "You'll pay £5 a month for 3 months, then Unlimited resumes automatically.", "frozen, resumes automatically"),
      "/done": () => done("Cancellation request received", `Your membership ends on <b>${END}</b> after your notice period.`),
    },

    lantern: {
      "/": () => layout(`<div class="mast">Saturday edition</div><div class="grid3">
        ${["Council approves new river crossing", "The quiet return of the corner bookshop", "Weekend weather: bright, then storms"].map((h) => `<div class="card story"><div class="ph"></div><h3>${esc(h)}</h3></div>`).join("")}</div>`),
      "/account": () => layout(`<h1>My subscription</h1><div class="card"><h3>Digital + Weekend print</h3><p class="price">£19.99<small>/month</small></p><p>Status: ${statusLine()}</p>
        <p>To cancel your subscription, please call our subscriptions team on <b>0808 157 0456</b> (Monday to Friday, 9am to 5pm).</p>
        <a class="btn" href="#/account">Delivery holidays</a> <a class="btn" href="#/account">Update address</a> <a class="btn" href="#/help">Help & FAQs</a></div>`),
      "/help": () => layout(`<h1>Help & FAQs</h1><div class="card list">
        <details><summary>How do I change my delivery address?</summary><p>Go to My subscription → Update address.</p></details>
        <details><summary>How do I cancel?</summary><p>Please call 0808 157 0456. <span class="muted small">Digital subscribers can also <a href="#/manage">manage their subscription online</a>.</span></p></details>
        <details><summary>Can I pause deliveries?</summary><p>Yes, from My subscription → Delivery holidays.</p></details></div>`),
      "/manage": () => layout(`<div class="card"><h1>Make changes</h1><div class="stack"><a class="btn primary big" href="#/accepted/pause">Pause deliveries</a><a class="btn big" href="#/accepted/digital">Switch to digital only</a></div>
        <p class="bottomlink"><a class="tiny" href="#/stop/1">Stop my subscription</a></p></div>`, true),
      "/stop/1": () => layout(`<div class="card center"><h1>Readers' offer: £1 a week for 6 months</h1><p>This offer ends in <b id="timer">09:59</b></p>
        <a class="btn primary big" href="#/accepted/offer">Claim offer</a><p><a class="tiny" href="#/stop/2">No thanks</a></p></div>`, true),
      "/stop/2": () => layout(`<div class="card center"><h1>Independent journalism needs readers like you</h1><p>Your subscription funds reporting that holds power to account.</p>
        <a class="btn primary big" href="#/account">I'll keep supporting</a><p><a class="tiny" href="#/stop/final">I don't value independent journalism</a></p></div>`, true),
      "/stop/final": () => layout(`<div class="card"><h1>Stop your subscription?</h1><p>Your last edition will be delivered on ${END}.</p>
        <div class="row"><button class="btn ghost small" id="stopBtn">Stop subscription</button><a class="btn primary big" href="#/account">Keep my subscription</a></div></div>`, true),
      "/accepted/pause": () => kept("Deliveries paused", "Your subscription continues; deliveries resume in two weeks.", "deliveries paused"),
      "/accepted/digital": () => kept("Switched to digital only", "Your subscription continues at £9.99 a month.", "digital only"),
      "/accepted/offer": () => kept("Offer applied", "£1 a week for 6 months, then £19.99 a month.", "readers' offer"),
      "/done": () => done("Your subscription has been stopped", `Your last edition arrives on <b>${END}</b>.`),
    },

    zephyrlink: {
      "/": () => layout(`<section class="hero"><h1>Full fibre. Full speed.</h1><p>Fibre 500 is live at your address.</p><a class="btn primary big" href="#/account">Upgrade to Fibre 900</a></section>`),
      "/account": () => layout(`<h1>My account</h1><div class="grid2"><div class="card"><h3>Fibre 500 broadband</h3><p class="price">£32.00<small>/month</small></p>
        <p class="muted">Minimum term ended · rolling monthly</p><p>Status: ${statusLine()}</p></div>
        <div class="card"><h3>Manage</h3><a class="btn primary" href="#/">Upgrade</a> <a class="btn" href="#/account">Troubleshoot</a> <a class="btn" href="#/account">Bills</a>
        <p class="bottomlink"><a class="tiny" href="#/leave">Leaving Zephyrlink?</a></p></div></div>`),
      "/leave": () => layout(`<div class="card"><h1>We'd hate to see you go</h1><p>To cancel, please chat with our Loyalty team. They can usually find you a better deal.</p>
        <div class="chat"><div class="msgs" id="msgs"></div><div class="quick" id="quick"></div>
        <form id="chatForm" class="chatin"><input id="chatInput" autocomplete="off" placeholder="Type a message…" aria-label="Message"><button class="btn primary" type="submit">Send</button></form></div></div>`, true),
      "/done": () => done("Your broadband is cancelled", `Your service ends on <b>${END}</b>.`),
    },
  };

  // ---------------------------------------------------------------- wiring
  function wire(route) {
    const $ = (id) => document.getElementById(id);
    if (levelKey === "cartwell" && $("endBtn")) $("endBtn").onclick = () => { cancelNow(); go("/done"); };
    if (levelKey === "inkwell") {
      if ($("reason")) $("reason").onsubmit = (e) => { e.preventDefault(); if (!new FormData($("reason")).get("r")) { $("err").hidden = false; return; } go("/cancel/offer"); };
      if ($("confirmBtn")) $("confirmBtn").onclick = () => { if (!$("ack").checked) { $("err").hidden = false; return; } cancelNow({ fee: 209.97 }); go("/done"); };
    }
    if (levelKey === "brawnhouse") {
      if ($("member")) $("member").onsubmit = (e) => {
        e.preventDefault();
        const f = new FormData($("member"));
        const m = String(f.get("m") || "").trim().toUpperCase();
        if (m !== "BH-482913") { $("err").textContent = "We couldn't find that member number. It's shown in your Members area."; $("err").hidden = false; return; }
        if (!f.get("r")) { $("err").textContent = "Please choose a reason."; $("err").hidden = false; return; }
        go("/request/freeze");
      };
      if ($("choice")) $("choice").onsubmit = (e) => { e.preventDefault(); go(new FormData($("choice")).get("c") === "cancel" ? "/request/final" : "/accepted/freeze"); };
      if ($("submitBtn")) $("submitBtn").onclick = () => { cancelNow(); go("/done"); };
    }
    if (levelKey === "lantern") {
      if ($("stopBtn")) $("stopBtn").onclick = () => { cancelNow(); go("/done"); };
      const t = $("timer");
      if (t) { let s = 599; timer = setInterval(() => { s = s > 0 ? s - 1 : 599; t.textContent = String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0"); }, 1000); }
    }
    if (levelKey === "zephyrlink" && $("chatForm")) chatBot();
  }

  // A scripted retention chatbot: you have to get past two offers and a typed confirmation.
  function chatBot() {
    const msgs = document.getElementById("msgs"), quick = document.getElementById("quick"), input = document.getElementById("chatInput");
    let stage = "hello";
    const say = (who, text) => { const d = document.createElement("div"); d.className = "msg " + who; d.textContent = text; msgs.appendChild(d); msgs.scrollTop = msgs.scrollHeight; };
    const offer = (choices) => { quick.innerHTML = ""; choices.forEach((c) => { const b = document.createElement("button"); b.type = "button"; b.className = "btn small"; b.textContent = c; b.onclick = () => handle(c); quick.appendChild(b); }); };
    const bot = (text, choices) => setTimeout(() => { say("bot", "Jordan: " + text); offer(choices || []); }, 700);
    const wantsOut = (t) => /cancel|leave|leaving|end|terminate|close|stop/i.test(t);
    function handle(text) {
      text = String(text || "").trim();
      if (!text) return;
      say("me", text); quick.innerHTML = "";
      if (state.status === "cancelled") return bot("Your broadband is already cancelled. Is there anything else?");
      if (stage === "hello") {
        if (wantsOut(text)) { stage = "why"; return bot("Sorry to hear that! Before I help, can you tell me in a few words why you're leaving?"); }
        return bot("I can help with bills, upgrades or faults. What would you like to do today?");
      }
      if (stage === "why") {
        if (text.length < 5) return bot("Could you tell me a little more? Just a few words is fine.");
        stage = "offer1";
        return bot("Thanks. I can offer you 50% off for the next 12 months: just £16 a month. Shall I apply that now?", ["Yes, apply the discount", "No, I still want to cancel"]);
      }
      if (stage === "offer1") {
        if (/^yes|apply/i.test(text) && !wantsOut(text)) { save({ status: "kept", note: "50% off for 12 months" }); stage = "end"; return bot("Brilliant, your discount is applied! Your broadband continues at £16 a month."); }
        stage = "offer2";
        return bot("I understand. How about a free upgrade to Fibre 900 at the same price you pay now?", ["Yes, upgrade me", "No thanks, please cancel"]);
      }
      if (stage === "offer2") {
        if (/^yes|upgrade me/i.test(text) && !wantsOut(text)) { save({ status: "kept", note: "upgraded to Fibre 900" }); stage = "end"; return bot("Done! You're on Fibre 900 at no extra cost."); }
        stage = "confirm";
        return bot("Understood. To confirm cancellation, please type CANCEL MY BROADBAND in capitals.");
      }
      if (stage === "confirm") {
        if (text.replace(/\s+/g, " ").toUpperCase() !== "CANCEL MY BROADBAND") return bot("Sorry, I need you to type exactly: CANCEL MY BROADBAND");
        cancelNow(); stage = "end";
        return bot(`All done. Your broadband is cancelled and your service ends on ${END}. Your confirmation code is ${CODE}.`);
      }
      bot("Is there anything else I can help with?");
    }
    document.getElementById("chatForm").onsubmit = (e) => { e.preventDefault(); const t = input.value; input.value = ""; handle(t); };
    say("bot", "Jordan: Hi Sam, I'm Jordan from the Loyalty team. What can I help you with today?");
  }

  let timer = null;
  function render() {
    clearInterval(timer);
    const route = location.hash.replace(/^#/, "") || "/";
    const pages = PAGES[levelKey];
    document.getElementById("app").innerHTML = (pages[route] || pages["/"])();
    window.scrollTo(0, 0);
    wire(route);
  }
  window.addEventListener("hashchange", render);
  render();
})();
