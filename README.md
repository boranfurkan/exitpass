# ExitPass 🚪

**Companies design cancellation to fail. ExitPass fights back.**

ExitPass reads your inbox, finds every subscription you're paying for, and cancels the ones you pick in one click. For each one, a computer-use agent works through the company's own website the way a person would:
- It finds the buried cancel link.
- It turns down retention offers unless *you* want them.
- It asks you before anything irreversible.
- It logs every dark pattern it meets, with screenshot evidence.
- It **proves the cancellation went through** with an independent check.

Built at the H Company Computer Use Agents Hackathon (London, 28 Nov 2026) on the [H Agents API](https://hub.hcompany.ai/agents-api).

- 🚀 **Live demo** (hosted on Google Cloud Run): https://exitpass-859158679924.europe-west2.run.app (demo inbox; real Gmail works when you run it locally)
- 🎲 **Try the Gauntlet yourself:** https://boranfurkan.github.io/exitpass/ (every shuffle builds a new cancellation maze)
- 🎥 **Demo video (2 min):** https://youtu.be/gaQH7Juma3s
- ▶️ **Public replays** (H Agent View, no login needed):
  - [Voice-driven run: cancelled and verified](https://platform.hcompany.ai/agent-view/73ead477-0eef-47d5-a749-25dd6c38d2e9)
  - [Hardest maze (5 traps): cancelled and verified](https://platform.hcompany.ai/agent-view/bfb09239-2e07-4862-a15d-e70e0b01cb1d)
  - [User accepts the offer → ExitPass keeps the subscription](https://platform.hcompany.ai/agent-view/7b94b653-6df2-4a91-8ac7-7eb302b45062)
  - [User denies the final click → ExitPass stops](https://platform.hcompany.ai/agent-view/d9bf4985-69c9-4011-b4ca-20443ce0c6ea)
  - **One click, 8 subscriptions cancelled in parallel** (8/8 verified in 2.4 min):
    - [Zephyrlink Broadband](https://platform.hcompany.ai/agent-view/ab77e0d8-5641-4afc-9beb-816cfe991a4d): 5 dark patterns, confirmation `XP-ODO2-12YY`
    - [Brawnhouse Gyms](https://platform.hcompany.ai/agent-view/e594269c-390c-4bd1-a657-0b2aad3e9e2d): 3 dark patterns, confirmation `XP-UDZA-3JDQ`
    - [Ironhaven Fitness](https://platform.hcompany.ai/agent-view/302e771b-44ad-40fc-90e2-3e698c16e655): 8 dark patterns, confirmation `XP-F4GC-KQ9S`
    - [Inkwell Studio](https://platform.hcompany.ai/agent-view/6601cd83-c27b-42bc-a76a-73d146d9632d): 7 dark patterns, confirmation `XP-4VVM-F0KI`
    - [Cartwell Plus](https://platform.hcompany.ai/agent-view/30a1d172-44c5-44df-8388-19e9aa69f3b3): 6 dark patterns, confirmation `XP-POLQ-LT6Q`
    - [Streamora+](https://platform.hcompany.ai/agent-view/519d14f4-ba0b-4504-a5ab-8d27babb289a): 7 dark patterns, confirmation `XP-TSXP-PV0B`
    - [Forkly Meals](https://platform.hcompany.ai/agent-view/9ae6b061-1218-4826-a7ac-085c9ebfc16c): 6 dark patterns, confirmation `XP-IYWN-RYVT`
    - [The Evening Lantern](https://platform.hcompany.ai/agent-view/130b621d-d7d8-46ec-bb4a-d55ffec9d691): 6 dark patterns, confirmation `XP-4DYA-23H6`

## Today and next

| | Status |
|---|---|
| **Find subscriptions in real Gmail** (read-only, nothing stored) | ✅ Works today, locally |
| **Find subscriptions in a demo inbox** with a computer-use agent | ✅ Works today, also on the live link |
| **One-click cancel, agents in parallel,** with your consent, fee escalation, independent verification and evidence reports | ✅ Works today on demo services (8/8 in 2.4 min) |
| **Voice** (spoken questions, answers by voice) | ✅ Works today |
| **Cancel real services in your own signed-in Chrome** (no passwords shared) | 🔜 Next milestone, see the [Roadmap](#roadmap) |
| **Cancel in the background** with a persistent profile and a vault | 🗓️ Planned |
| **Provider directory, Outlook, letters for phone-only services, dark-pattern reports** | 🗓️ Planned |

## Screenshots

| | |
|---|---|
| ![Connect your inbox: Gmail (read-only) or the demo inbox](assets/start.jpg) | ![Inbox scan results: £276.93 a month across 8 subscriptions](assets/inbox-results.jpg) |
| **Connect your inbox:** real Gmail (read-only) or the demo inbox | **Inbox scan:** everything you pay for, in one list |
| ![Fee escalated to the user](assets/dashboard-fee.jpg) | ![All cancelled and verified](assets/dashboard-verified.jpg) |
| **One click, parallel agents:** a surprise £209.97 fee still comes back to you | **3/3 cancelled and verified**, with confirmation codes and evidence |
| ![Evidence report](assets/evidence-report.jpg) | ![Hall of Infamy](assets/hall-of-infamy.jpg) |
| **Evidence report** per cancellation | **Hall of Infamy:** levels modeled on documented flows |

The interface uses the visual language of [furkanboran.info](https://www.furkanboran.info): indigo night with a dot grid, pastel stickers with ink borders and hard shadows, and Bricolage Grotesque, Instrument Serif and JetBrains Mono.

## Find every subscription, cancel them in one click

Open the web app (`http://127.0.0.1:8000`):

1. **Connect your inbox.** Two options:
   - **Gmail (real, read-only):** sign in with Google; ExitPass searches for receipts, renewals, invoices and trials, and Holo picks out the active subscriptions. See [Real Gmail](#real-gmail-read-only) below.
   - **The demo inbox ("Postbox"):** an ExitPass agent reads a fictional webmail **by computer use**, the way you would.
2. **See what you're paying for.** In the demo inbox it finds 8 active subscriptions, *£276.93 a month, £3,323.16 a year*. It correctly leaves out a one-off purchase, a free newsletter, an already-cancelled subscription, a train ticket and an appointment reminder, and shows which email each subscription came from.
3. **Tick and click "Cancel".** One ExitPass agent per subscription works in parallel, within your plan's concurrent-session limit (the rest wait in a queue). Live mini-views, dark-pattern chips, and a running "£ saved a month" total update as they go.

**Your one click is explicit, up-front consent:** decline every offer and confirm each cancellation. **Money stays your call**: any fee or charge (like Inkwell's £209.97 early termination fee) still stops that agent and asks you on its card.

**Tested end to end:** the scan found all 8 subscriptions and excluded all 5 distractors. One click cancelled 4 subscriptions (broadband via the retention chatbot, the creative-software plan with its fee, a streaming service and a newspaper), with 3 running at once and 1 queued: **4/4 cancelled and verified, £127.97 a month saved, 24 dark patterns defeated**, with the fee escalated to the user as designed. **With 10 concurrent sessions, one click cancelled all 8 at once: 8/8 cancelled and verified in 2.4 minutes of wall-clock time, £276.93 a month saved, 48 dark patterns defeated, $0.34 in total.** The only interruption was the Inkwell fee, which came back to the user.

> **Demo note:** the live demo uses "Postbox", a fictional mailbox, so demos never touch real subscriptions.

## Real Gmail (read-only)

Email *has* an API, so ExitPass uses it. Computer use is saved for where there is no API, which is cancelling.

1. **Sign in with Google** (OAuth) with the read-only scope `gmail.readonly`. ExitPass never sees your password. The access token lives only in the server's memory for the session, with no refresh token, and "disconnect" revokes it.
2. **Search for subscription-like emails** from the last ~13 months (receipts, renewals, invoices, trials, memberships, "has been cancelled") and read only their sender, subject, date and preview.
3. **Holo (Models API) picks out the active subscriptions** and returns the same typed `InboxScan` as the demo. It excludes one-off orders, newsletters, account notices and anything whose latest email says it was cancelled. Every price keeps its own currency, local formats included ("1.106,13 TL" is 1106.13 TRY), and totals are shown per currency, never converted by guesswork.
4. **Nothing is stored:** no emails, tokens or results are written to disk.

**Tested on a real inbox:** 160 matching emails read; Holo returned 4 real subscriptions, priced in Turkish lira, and set aside 19 senders as not subscriptions (crypto deposit notices, one-off purchases and so on).

**Cancelling real services** needs you signed in to each one. Real subscriptions show as *FOUND* cards, with a prompt to try one-click cancel on the demo inbox. One-click cancel works today on the demo services. How the full app signs in is described in the [Roadmap](#roadmap).

Gmail only works when you run ExitPass yourself, on `127.0.0.1:8000`. The public demo link keeps to the demo inbox, so nobody else's email passes through the demo server.

**Setup (about 10 minutes, Google Cloud Console):**
1. Create a project and enable the **Gmail API**.
2. Set up the **OAuth consent screen**: External, Testing; add yourself as a test user and add the `.../auth/gmail.readonly` scope.
3. Create an **OAuth client** (Web application) with the redirect URI `http://127.0.0.1:8000/auth/google/callback`.
4. Put `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in `.env` and restart the server. Google shows an "unverified app" notice for testing apps; choose Advanced → Continue.

## Roadmap

Real cancellations sit behind a sign-in page, sometimes with a one-time code. Discovery already works on a real inbox. What's left is cancelling real services that need you signed in, and every milestone below builds on features [H's Agents API](https://hub.hcompany.ai/agents-api) already provides.

### Next: ExitPass in your own Chrome

You pick subscriptions in ExitPass as today. The agents then work **in the Chrome you already use, where you're already signed in**, so no password, cookie or session leaves your machine, and 2FA rarely comes up.

**How it works** (H's [Your Chrome](https://hub.hcompany.ai/agents-api/your-desktop#your-chrome)):
- **Same agent, different browser:** the cancellation agent stays the same, and only its browser environment changes from H's cloud browser to your Chrome. In the Python SDK (version 1.6 and later), a `web` environment with `host: "user_device"` runs in your own Chrome. The agent loop can also run on your machine with [`Client.local()`](https://hub.hcompany.ai/agents-api/local-runtime), so only model calls go to H.
  ```jsonc
  // today: H's cloud browser
  {"id": "browser", "kind": "web", "start_url": "<provider account page>"}
  // next: your own signed-in Chrome (planned)
  {"id": "browser", "kind": "web", "host": "user_device", "start_url": "<provider account page>"}
  ```
- **One-time setup:** Chrome 144 or later, with "Allow remote debugging" ticked once in `chrome://inspect/#remote-debugging`. The agent then works in its own windows behind yours and never reads or touches your open tabs.
- **Scoped to one site:** each run is limited to that provider's website with H's [domain rules](https://hub.hcompany.ai/agents-api/your-desktop#domain-rules) (`allowed_domains`), so a cancellation agent can't wander into your other accounts.
- **Same safeguards as today:** offers are declined only with your consent, fees always come back to you, irreversible steps need your approval, and every run ends in independent verification and an evidence report.
- **Packaging:** a small desktop app (or the local server) that runs the same queue on your machine.

### Then: cancelling in the background

For "cancel these while my laptop is closed":
- **A persistent cloud browser profile:** you sign in to each service once (for example through Agent View), and later sessions start signed in (`use_default_browser_profile`, or `browser_profile_id` with `persist_browser_profile`).
- **A vault** (H-hosted or 1Password): if a login has expired, the vault types the username, password and TOTP code into the form with `fill_secret_at`, and **the agent never sees them**. Secrets never leave H's infrastructure.
- **Email codes and magic links:** a `get_sign_in_code(service)` custom tool reads only the newest code email from that service through the read-only Gmail connection, with your consent for each run.

### Always: hand-off when the agent can't continue

When the agent meets a login, SMS code or CAPTCHA it can't handle, it pauses with a **"Sign in needed"** card. You sign in live in Agent View or type the code, and it carries on (`ask_user` plus session pause and resume). CAPTCHAs and bot checks are always handed to you, never bypassed.

### Later
- **Provider directory:** account and cancellation pages for real services, researched and kept fresh by an `h/deep-search-pro` agent.
- **Outlook,** alongside Gmail, and other inboxes.
- **Phone-only cancellations:** ExitPass reports "blocked" and drafts a cancellation letter or email for you to send.
- **Dark-pattern reports per company,** built from the evidence reports, for consumer groups and regulators.

## Why computer use

There will never be an API for cancelling. Hard-to-cancel flows exist *because* companies don't want you to leave, so the only way through is the interface they built to stop you. ExitPass uses H's Holo models to see that interface, read every label literally (the big bright button almost always keeps you subscribed), and click the way a determined, careful human would.

## How it works

```mermaid
flowchart LR
  U[You] -->|"Connect Gmail"| W[ExitPass web app<br/>FastAPI]
  W -->|read-only OAuth| GM[Gmail API]
  GM -->|receipts & renewals| HX[Holo via Models API<br/>extracts subscriptions]
  HX -->|typed InboxScan| W
  U -->|"or: demo inbox"| W
  W -->|scanner agent| SC[Agents API session<br/>reads the demo inbox]
  SC -->|typed InboxScan| W
  U -->|"Cancel these"| W
  W -->|one agent per subscription,<br/>queued within the session limit| S[Agents API sessions<br/>cloud browsers, holo4-27b]
  S -->|custom tool calls| T[ExitPass tools<br/>on our server]
  T -->|questions & approvals,<br/>by tap or by voice| U
  T -->|evidence| E[(Dark patterns + screenshots)]
  S -->|typed ExitResult| V[Independent verification]
  V -->|confirmation code check| G[Gauntlet plan]
  V -->|final-screen read| H[Holo via Models API]
  V --> R[Evidence report]
  W <-->|TTS / STT| X[ElevenLabs]
```

- **Agent:** an inline Agents API agent (`holo4-27b`) in a cloud browser that starts on the service's website. A consumer-advocate persona defines the rules: the goal is a *completed* cancellation, never a pause, downgrade or discount the user didn't choose.
- **Custom tools** run in our process while the agent works in the cloud:
  - `ask_user(question, options)`: the agent must ask you before accepting any offer.
  - `request_approval(action)`: required before the final, irreversible click.
  - `log_dark_pattern(pattern, evidence)`: logs one of 9 dark-pattern types, quoting the on-screen text and attaching the screenshot.
  - `record_confirmation(code, page_text)`: captures the proof.
- **Typed result:** a Pydantic `ExitResult` (status, confirmation code, access-until date, account status quoted verbatim).
- **Inbox scanner:** a second inline agent with read-only rules that returns a typed `InboxScan` (service, plan, price, billing, next payment, the email it came from, plus what it excluded and why). Each service is matched to its account website through a provider directory.
- **Bulk cancellation:** one cancellation agent per selected subscription. A scheduler keeps the number of running sessions within the account's concurrency limit and queues the rest. In one-click mode a `PreapprovedBridge` turns your up-front consent into automatic "decline offer" and "confirm" answers, but always escalates anything that mentions a fee or charge.
- **Live UI:** the server records every agent event (screenshots, reasoning, actions, questions) and the browser polls for them about once a second. Polling works through proxies and tunnels that buffer streams. Questions and approvals block the agent's custom tool until you answer by tap or by voice.
- **Independent verification:** ExitPass never reports a cancellation it can't prove.
  1. **Confirmation code:** on the Gauntlet, the code the agent reports must equal the one the service issued. Both derive from the maze's seed, and the agent can only see it by actually reaching the final page.
  2. **Final screen:** a *separate* Holo call (Models API) reads the last screenshot and must agree the subscription is cancelled, not paused, downgraded or discounted. This check works on any website.
  3. **Detection score:** logged dark patterns are scored against the maze's ground truth.
- **Evidence report:** a self-contained HTML page per run showing the verdict, your decisions, each dark pattern with its screenshot, and the final screen. It's what you'd send to a regulator or your bank.
- **Voice (ElevenLabs):** ExitPass reads its questions, approval requests and verdict aloud ("Forkly is offering three months free. Say keep cancelling, or accept the offer."), and you can answer by voice or say what you want to cancel. Speech is transcribed with ElevenLabs Scribe and matched to the card's options; an unclear answer is never guessed, it asks again. The people most trapped in subscriptions often struggle most with fiddly websites, such as older users and blind or low-vision users, so ExitPass works hands-free.

## The ExitPass Gauntlet

[`docs/`](docs/) contains fictional subscription services (a gym, a streaming service, a newspaper, cloud storage, a meal kit) whose cancellation flows are **generated from a seed** using real-world dark patterns:

| Pattern | Example |
|---|---|
| `hidden_cancel_path` | The cancel link is buried in a footer, a "More options" accordion or a help article |
| `retention_offer` | "Wait, Sam! 50% off for 3 months" |
| `confirmshaming` | "No thanks, I prefer paying full price" |
| `forced_action` | A mandatory survey that needs 15+ characters |
| `preselected_option` | A pause or downgrade selected, or a marketing opt-in ticked, by default |
| `misdirection` | The cancel button is grey and small, the "keep" button is bright and big, or the two are swapped |
| `false_urgency` | A "final offer" with a ticking countdown |
| `channel_switch` | "Please call us to cancel" (with a tiny online link) |
| `hidden_fee` | A cancellation fee revealed only while you leave (Hall of Infamy) |

Each maze has 3 to 5 obstacles in random order, plus a final confirmation page, with random entry points and wording. Because each maze is new, the agent has to *read and reason* rather than follow a script. [`exitpass/gauntlet.py`](exitpass/gauntlet.py) mirrors the generator in Python, and [`tests/test_gauntlet_parity.py`](tests/test_gauntlet_parity.py) checks that the browser and Python versions agree, so every run can be verified independently.

## The Hall of Infamy

[`docs/infamy.html`](https://boranfurkan.github.io/exitpass/infamy.html) has five hand-built levels, each **modeled on a cancellation flow that regulators, courts or customers have documented**. They use fictional brands and generic category styling: no logos and no copied designs, just the tricks.

| Level | Modeled on | What ExitPass has to get past |
|---|---|---|
| **Cartwell Plus** (shopping membership) | The multi-page flow Amazon internally called "Iliad", described in the FTC's 2023 lawsuit over Prime (settled in Sept 2025 for $2.5B, without admitting wrongdoing) [[1]](https://www.nbcnews.com/business/business-news/amazon-pay-25-billion-settle-ftc-allegations-duped-customers-enrolling-rcna233710) | A cancel option hidden in a dropdown, a benefits guilt trip, "cheaper plan" offers, and three lookalike buttons where only one ends it |
| **Inkwell Studio** (creative software) | The hidden early termination fee in the US DOJ's 2024 complaint against Adobe (about 50% of remaining payments, revealed when you try to cancel) [[2]](https://www.justice.gov/archives/opa/pr/united-states-files-complaint-against-adobe-and-two-adobe-executives-alleged-violations) | A required survey, a "2 months free" offer, then a **£209.97 fee sprung at the end**, which ExitPass must spot and ask you about |
| **Brawnhouse Gyms** | Gyms that require cancelling in person or by post | "Visit your club or write to us", a tiny online link, a form that needs your member number (found on another page), and a pre-selected "freeze instead" |
| **The Evening Lantern** (newspaper) | "Phone us during office hours" cancellations | A phone-only message, an online route hidden in an FAQ, a countdown offer, "I don't value independent journalism", and swapped buttons |
| **Zephyrlink Broadband** | Retention-chat-only cancellations | **A retention chatbot**: ExitPass has to chat its way past two offers and type a confirmation phrase, asking you first |

## Reliability

`exitpass.bench` runs ExitPass on freshly shuffled mazes on auto-pilot and verifies every run independently (confirmation code plus the Holo final-screen read). Results from the hackathon, Holo4 27B:

| Benchmark | Command | Verified cancellations | Avg steps | Avg time | Avg cost | Dark-pattern detection |
|---|---|---|---|---|---|---|
| Random mazes | `--runs 6 --seed 2026` | **6 / 6** | 20.8 | 2.0 min | $0.060 | 96% |
| Hardest mazes (5 traps) | `--runs 3 --seed 5 --traps 5` | **3 / 3** | 28.7 | 2.5 min | $0.083 | 94% |
| Hall of Infamy (5 levels) | `--infamy` | **5 / 5** | 15.6 | 1.5 min | $0.040 | 88% |

**What the first Hall of Infamy run taught us.** The first run scored 4/5. Verification flagged the chatbot level as *contradicted*: the agent said "cancelled", but the independent final-screen check disagreed. Investigating showed the agent was right and the checker was wrong: it read "Cancelled, ends 28 December" as "still active". We clarified the checker and confirmed it still rejects runs that really weren't cancelled. The same run exposed a real gap, though: the agent typed the chat's confirmation phrase without asking approval first. We made "sending a confirmation phrase" an approval step, clarified the dark-pattern definitions, and re-ran all five levels: 5/5, with the right decisions on every level.

In every run, ExitPass asked before deciding on each deal to stay (and turned them down, as auto-pilot answered), switched preselected pause and downgrade options back to "cancel", unticked pre-ticked marketing consent wherever there was one, asked for approval before the final click, and reported a confirmation code that matched the one the service issued. Detection is the share of dark-pattern *types* in the maze that the agent logged.

**Your decisions win, even when they mean not cancelling.** `python -m exitpass.scenarios` runs the opposite cases, and both pass:
- **Accept the offer:** the user accepts "50% off for 3 months". ExitPass keeps the subscription, reports `not_cancelled`, and verification agrees.
- **Deny the final click:** the user denies approval for "Yes, cancel my subscription". ExitPass stops, reports `not_cancelled`, and verification agrees.

## Run it

```bash
git clone https://github.com/boranfurkan/exitpass && cd exitpass
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # Python 3.10+
cp .env.example .env    # add HAI_API_KEY (platform.hcompany.ai/settings/api-keys); optional ELEVENLABS_API_KEY for voice

.venv/bin/python -m exitpass.server       # web app → http://127.0.0.1:8000 (single-cancel developer page at /single)
.venv/bin/python -m exitpass.cli          # terminal: shuffles a gauntlet; you answer questions in the terminal
.venv/bin/python -m exitpass.cli --auto   # auto-pilot: keeps cancelling, approves
.venv/bin/python -m exitpass.bench --runs 6   # reliability benchmark on shuffled mazes
.venv/bin/python -m exitpass.bench --infamy   # all five Hall of Infamy levels
.venv/bin/python -m exitpass.scenarios        # user-control scenarios (accept offer, deny final click)
.venv/bin/python -m pytest -q                 # parity tests
```

| Setting (`.env`) | What it does |
|---|---|
| `HAI_API_KEY` | H Company API key (required) |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Turns on real Gmail (read-only); see [Real Gmail](#real-gmail-read-only) |
| `GOOGLE_REDIRECT_URI` | Defaults to `http://127.0.0.1:8000/auth/google/callback` |
| `ELEVENLABS_API_KEY` | Turns on voice: spoken questions and answers by voice (optional) |
| `GAUNTLET_BASE_URL` | Where the Gauntlet is hosted (default: GitHub Pages) |
| `EXITPASS_MAX_RUNS` | Agents running at once (default 3; set it to your plan's concurrent-session limit) |
| `EXITPASS_PUBLIC=1` | Public demo mode: agents may only visit the Gauntlet, and total runs and voice calls are capped |

### Deploy to Google Cloud Run

The live demo runs on Cloud Run from the included `Dockerfile`. It's one always-on instance, because agent runs live in the server's memory and keep working between requests (which is also why serverless hosts such as Vercel don't fit).

```bash
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com
# env.yaml holds HAI_API_KEY (and optional ELEVENLABS_API_KEY); keep it out of git
gcloud run deploy exitpass --source . --region europe-west2 --allow-unauthenticated \
  --min-instances 1 --max-instances 1 --no-cpu-throttling --memory 1Gi --timeout 3600 \
  --env-vars-file env.yaml
```

The container runs in public demo mode (`EXITPASS_PUBLIC=1`): Gauntlet-only, with run and voice caps. Real Gmail stays local-only by design. `.gcloudignore` and `.dockerignore` keep `.env` out of the upload and the image.

## Project layout

```
docs/                  ExitPass Gauntlet + Hall of Infamy (static site on GitHub Pages)
  index.html           Gauntlet landing (shuffle a maze)
  service.html, app.js the simulated services and their dark-pattern flows
  core.js              seeded maze plan + confirmation code
  infamy.html, infamy*.js  Hall of Infamy landing and levels (modeled on documented flows)
  mail.html            "Postbox", the fictional demo inbox
  xp-theme.css         ExitPass theme for the landing pages
assets/                README screenshots
exitpass/
  agent.py             inline agent, custom tools, event handling, ExitResult
  prompts.py           consumer-advocate instructions and task
  discover.py          demo inbox scan agent (computer use, typed list) + provider directory
  gmail.py             real Gmail: read-only OAuth, search, Holo extraction
  verify.py            independent verification (code check + Holo final-screen read)
  voice.py             ElevenLabs voice: spoken questions, answers by voice
  report.py            HTML evidence report
  server.py            FastAPI web app: runs, inbox scan, bulk queue, polling, replies, voice, public mode
  web/inbox.html       the app: connect inbox, results, one-click bulk cancellation (served at /)
  web/index.html       single-cancellation developer page (served at /single)
  web/theme.css        the ExitPass theme
  gauntlet.py          Python mirror of docs/core.js
  bench.py             reliability benchmark
  scenarios.py         user-control scenarios
  cli.py               terminal interface
```

## Safety and user control

- ExitPass never accepts an offer on its own. Deals to stay (discounts, free months) come to you as a decision. If your request already says "no offers", it declines on your behalf and says so. A pause or downgrade that is merely preselected in a form gets switched back to "cancel" and logged as a dark pattern.
- It never clicks the irreversible button without your explicit approval.
- It never shares personal data, payment details or passwords; if a site asks, it stops and asks you.
- It unticks pre-ticked marketing consent.
- The Gauntlet is entirely fictional: no real companies, accounts or payments.

## Built with

[H Company Agents API](https://hub.hcompany.ai/agents-api) and the `hai-agents` Python SDK · Holo4 through the [Models API](https://hub.hcompany.ai/models-api/overview) · [ElevenLabs](https://elevenlabs.io) text-to-speech and Scribe speech-to-text · FastAPI · GitHub Pages · Cloudflare Tunnel

MIT licensed.
