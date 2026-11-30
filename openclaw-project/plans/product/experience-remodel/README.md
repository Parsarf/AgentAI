# Experience remodel: one place per job, honest endings, setup that guides

**Status (2026-11-29): R1 BUILT on branch `experience-r1`, waiting for the owner's review of the privacy policy diff; R2–R6 READY, NOT STARTED.** Every phase has an
implementation file, checked against the code on `2b91dd2` (the deployed commit, equal to `origin/main`) and against the live switches:

| Phase | File | Pull requests |
|---|---|---|
| R1 Trust and first impression | [`r1-trust.md`](r1-trust.md) | 1 (built; see its "Built" section) |
| R2 Honest endings and addresses | [`r2-endings.md`](r2-endings.md) | 2 (R2a server words and ErrorCard, R2b addresses and components) |
| R3 Connections and setup | [`r3-connections.md`](r3-connections.md) | 2 (R3a Settings and connecting, R3b Get Lumina ready and the chat connect card) |
| R4 Composer, chat and records | [`r4-chat.md`](r4-chat.md) | 2 (R4a ApprovalCard and in-place, R4b composer, list, record, Activity) |
| R5 Mail, calendar, files | [`r5-mail-files.md`](r5-mail-files.md) | 2 (R5a mail and calendar, R5b files and Sources) |
| R6 Visual polish (alongside R2–R5) | [`r6-polish.md`](r6-polish.md) | 4 small (R6a tokens and primitives first) |

Each file has the same parts:
- the starting point, with file and line references;
- the work, file by file;
- the tests, layout scenarios and fixtures;
- "Done when", checked on getlumina.pro;
- the owner decisions the phase needs, the defaults taken, and what is known before starting.

Corrections found while preparing them are in section 13. Where this README and a phase file differ, the phase file is newer.

This plan reworks what people see and how they move through Lumina. The server, the task state, the frame and the privacy model stay as they are. It answers three
inputs:

1. **The site audit of 2026-11-28.** Four read-only agents reviewed the live site and found 74 findings (A1–A12, B1–B20, C1–C22, D1–D20). The reports and 196
   screenshots are kept off the repository, because the signed-in screenshots show private mail and chats.
2. **A code audit**, done the same day on `2b91dd2` (the deployed commit). It added 21 findings, N1–N21, listed in `findings-map.md`.
3. **Research** into how ChatGPT, Claude, Gemini, Manus and Perplexity handle the same jobs as of November 2026 (section 3). Sources are at the end.

Concept screens (made-up data, Lumina's colours) are on a private design canvas in the owner's claude.ai account: the front page (W1), Today with Get Lumina ready (W2), Settings > Connections and the connect pattern (W3), Chat (W4–W5), Activity with the task record, Settings > Safety and Settings > Privacy (W6), and the Inbox (W7).

Every finding has a row in `findings-map.md` saying where it is fixed. Section 11 lists the decisions only the owner can take; two of them change rules written in
`lumina/DESIGN.md`.

---

## 1. What stays, and what changes inside

**Stays as it is:**
- The workspace frame (`components/frame/`) and its zones and width classes.
- The task state, computed on the server (`work.py` → `state/work.tsx`, rendered as `task.label`).
- The token generator (`scripts/tokens/generate.mjs`).
- The layout contract and its gates.
- Every API and the mail and calendar sync.
- The safety model: approvals, receipts and undo, read-only by default, the owner switches.

**The internal changes are small and few:**

| Where | Change | Why |
|---|---|---|
| `platform/accounts/templates/accounts/*`, `static/ui.css`, `services.py` | Lumina name, mark and colours; email subjects; links back to `/app/` | A2, D3 |
| `platform/deploy/vercel/` (`public/`, `build.mjs`, `robots.txt`) | A static front page at `/`, a branded 404, icons, crawl rules | A1, A3, A4, A8, A9 |
| `work.py` | One vocabulary, the same everywhere (section 9). The task summary carries the request's newest `faults` row (read through the existing index, no migration). Assistant notes about its own tooling are grouped as "technical". A `connect` need comes from a new `connect_suggested` event. | B13, D16, B1, B3 |
| `faults_registry.py` | Each reason gets a `fix` (the action that resolves it, from a closed list) and a `short` cause | B1, W5 |
| `accounts/mcp_connections.py`, `mcp_connections/service.py` | One read-only route, `GET /v1/account/mcp/search?q=`, wrapping the existing `directory.search` (rate-limited). Each tool's `readOnlyHint` is stored for grouping only; it never grants anything. | N4, N17 |
| Account profile | `auth_user.first_name` (already in the table), `GET /v1/app` `user.name`, `POST /v1/account/profile` | B11 |
| `accounts/safety.py` | A read-only `GET /v1/safety/mine` for every customer (today the Safety routes answer 404 to anyone but the owner and granted accounts) | W6 |
| `accounts/chat.py`, `chat.py` | `send` accepts up to 5 upload ids; the chat list leaves out chats with no message | B7, B8 |
| `/v1/costs` | The period's start, its reset date and who pays | D8 |
| Migration `0057` | Writes `mark_read_on_open: false` for existing accounts before the default becomes true | C19 |
| `agent_rules.py` | Result first, numbered citations, no narration of the assistant's own tooling | B15, B3 |
| Account templates, mail subjects, `/account/` redirects | Lumina's look and words; the old portal redirects into the app (billing stays) | A2, D3 |
| Switches (owner) | `open_signups` as "Request an invitation"; `ask_in_place` and `approve_in_place` on | A1, N5 |

Everything else is in `lumina/src`.

---

## 2. Principles

Each principle comes from the audit and the research, and each decides real cases below.

1. **One place per job.**
   - Everything Lumina can reach is on one Connections page.
   - Every approval uses one card.
   - Every status uses one vocabulary.
   - Every ending uses one error card.
   - Today: connections live in five places (N7), approvals use five components (N6), and the status words differ by screen (B13).
2. **Ask at the moment of need, in plain words, once.**
   - Lumina offers a connection or a permission where it would be used, not in advance. Claude suggests connected apps in the thread when they match the request.
     Gemini shows a preview card to review, edit and confirm before sending mail or scheduling. NN/g's permission research says the same.
3. **Every ending has a cause and a next step.**
   - The cause comes first, and the main button is the fix. Claude's limit messages warn before the limit and say when use comes back; Lumina's failure card
     today says "The run failed" and offers "Try again" (B1).
4. **Show the work, hide the machinery.**
   - No protocol names, no JSON, no skill names and no engineering chatter reach a customer (B3, D5, N3, N17). Details for developers stay one click away.
5. **Nothing disabled without a reason, nothing shown that is not there.**
   - Remove the always-disabled paperclip (B7).
   - Remove "Ultra … is planned" (D9).
   - Hide tiles of a feature that is switched off (N8).
   - Stop pointing to a delete control that is not shown (D7).
6. **Every place has an address and a name.**
   - Folder, thread, view and section live in the URL.
   - Every view has a title (C3, D11).
7. **Calm and fast.**
   - Draw the final shape at once (LAYOUT policy 7).
   - Act at once, with Undo.
   - Use skeletons, not "Loading…".
   - Animate only to explain a change. The speed targets in `DESIGN.md` (100 ms for a local action) apply everywhere.

---

## 3. What the leading products do, and Lumina's answer

| Job | What the leaders do (Nov 2026) | Lumina today | Lumina after |
|---|---|---|---|
| **Connecting a service** | **ChatGPT:** a Plugin directory (since 9 Jul 2026) bundling apps; you connect and sign in from the directory, then use an app with `@`; one default permission with per-app overrides. **Claude:** a connectors directory; a custom connector takes a **name and a URL**; each tool or group of tools is **Always allow / Needs approval / Blocked**, and a custom tool starts unset, so Claude asks before using it; Claude **suggests a connected app in the thread** when it fits; a connector can be turned off for one chat from the "+" menu. | Five places (Inbox/Calendar "Add account", Settings > Access, Settings > Integrations, Settings > Assistant, Safety). The custom-server form shows transport and OAuth internals (N3). "Choose a service" lists one preset (N4). Tiles of a switched-off feature say Gmail is "not connected" (N8, D4). | **One Connections page**: Mail and calendar, Browsing, Apps, each in one sentence of what it can see and do. **One connect sheet pattern** for every kind. A directory backed by the registry search the server already has. A custom app is a name and an address, with Advanced folded away. Tool permissions are **Always allow / Ask first / Off**, grouped by reading and changing, with bulk choices. A "+" in the composer shows what this chat may use. A **connect card in the chat** when a request needs a service that is not connected. |
| **Approving an action** | **ChatGPT Work** asks in chat before acting, and asks before opening a new website in its cloud browser. **Gemini** shows an interactive **preview card** (review, edit, confirm) before sending mail or scheduling; its agent lists tasks with **Confirm / Decline** and **Confirm all / Decline all**. | Five different components. MCP calls wait in **Settings > Integrations**, with "Approved for ten minutes. Tell Lumina to continue." Waiting in place is built but switched off. | **One ApprovalCard**: the exact change as a preview, Edit where the change allows it, Approve / Decline, and "Approve all (n)" when several wait. It appears in the chat strip, the assistant panel, Activity's "Needs you" and Mail/Calendar. Nothing about approvals stays in Settings. `approve_in_place` and `ask_in_place` are on, so the same run carries on. |
| **Limits and failures** | **Claude**: "Approaching session limit" while you can still send; at the limit, the message says **when you can use it again**; Settings > Usage shows the reset. | Generic "The run failed"; the cause sits further down with no link (B1). Usage has no period and no reset (D8). | An **ErrorCard** with the cause first, who acts and the fix as the main button; one at 80% of a limit; the limit pauses the task rather than ending it (reliability plan, Part 6). Usage shows the period, the reset and who pays. |
| **Working in a browser** | **ChatGPT cloud browser**: its own sessions, a take-over link, a secure sign-in form the model cannot see, a pause for sign-in or confirmation. **Manus**: a live side panel ("Manus's computer") and a replay of the steps. | The browser pane and Take control are good. Where browsing runs is an unlabelled 30 px toggle (B16). Expired pictures are black frames (B4). | "**Runs in: Lumina's browser ▾**" as a two-choice menu. A finished task replays its steps, with pictures while they are kept and the steps alone after that. The current step is said in words. |
| **A daily briefing** | **ChatGPT Pulse**: 5–10 visual cards a day from chats, memory and connected apps, with feedback. **Gemini Tasks**: Gmail and Calendar with permission. | Home cards over-promise ("Mail that needs you" lists newsletters) and say "Nothing today" with no next step (B10). | **Today** says what is true: Needs you, Coming up (meetings and deadlines apart), Unread, Tasks, This month's usage. A **Get Lumina ready** checklist for a new account. Scheduled briefings wait for roadmap Phase 7. |
| **Organising chats** | Generated short titles, projects, date groups (common to ChatGPT and Claude). | Raw first prompts as titles, 9 "Browser extension" and 6 "New chat" entries, empty chats (B8). | Short titles, date groups inside projects, no empty chats, a dot on running or failed rows, the list's limit stated. |
| **Settings** | **ChatGPT**: General, Notifications, Personalization (memory), Apps, Data controls, Security; a Privacy Center from the account menu (Sept 2026). **Claude**: Connectors under Customize; Usage under Settings. | General, Assistant, Access, Integrations, Usage, Account. Access is about five screens long. The old "Classic view" portal (D3). Safety is a terminal-styled console (D1). | **General · Assistant · Connections · Safety · Usage · Privacy · Account**, plus **Owner** for the owner only (section 5). |

**Where Lumina goes further than all of them.** Lumina already keeps a receipt for every change it makes in a connected service, with Undo. It says what it holds and for how long, and it keeps "the run finished" apart from "the result was confirmed". The remodel brings these to the front instead of burying them:
- "Recent changes" sits on each connection.
- "What Lumina keeps" sits in Privacy.
- "Done, checked" is a status a customer can learn.

---

## 4. The seven workflows, end to end

### W1. First visit to first sign-in

1. **`getlumina.pro/`** is a one-screen static page: the mark, **Sign in** at top right (to `/app/`), the headline, and the line "An AI assistant that gets things done: it browses the web, works through your mail and calendar, and asks before it sends or changes anything".
   - Below it, three blocks with mock-data pictures: "Browses for you", "Mail and calendar", "You stay in charge".
   - Then "How access works" (private beta, by invitation, what happens after a request) and a **Request an invitation** button.
   - A footer: Privacy · Contact.
   - Served from `platform/deploy/vercel/public/index.html` (`build.mjs` already serves a static index in its setup mode; the rewrite of `/` moves to `/app/` only).
2. **Request an invitation** is the sign-up-with-approval flow that already exists in `Login.tsx` (switch `open_signups` on), relabelled.
   - Its own words already fit: "You will confirm your email, then we approve new accounts one by one".
   - Its states are "Check your email", "Email confirmed, waiting for approval", and an approval email from Lumina.
3. **The sign-in card** gets visible labels, an h1 "Sign in to Lumina", the value line, the request link and the footer (A1, A7).
4. **Forgot your password** stays inside Lumina's look: restyled account templates, plain words, and links back to `/app/` (A2, A11). The 404 is Lumina's (A4).
5. The page carries a favicon, a description and Open Graph tags; `robots.txt` allows `/` and `/privacy` only (A8, A9, owner decision).

### W2. First run: "Get Lumina ready"

A new account opens on Today with a checklist card at the top. Each step's "done" comes from data the app already loads:

| Step | Done when | Opens |
|---|---|---|
| Tell Lumina your name | profile name set | a one-field sheet |
| Connect your mail and calendar | at least one hub account shares something | the connect sheet (W3) |
| Choose where browsing runs | a choice was saved, or Lumina's browser was kept | the "Runs in" sheet |
| Set a monthly spending limit | a limit exists | Settings > Usage, focused on the field |
| Try your first task | the account has a finished task | three starters chosen by what is connected ("What needs a reply today?", "Plan my week", "Find the best … under $…") |

The card can be hidden ("Hide for now"), collapses to "Ready · 5 of 5" when every step is done, and never returns once hidden. Nothing here changes the server except the profile name.

### W3. Connecting anything: one page, one pattern

**The Connections page** (`/app/settings/connections`) has three groups. Each connection is one row: icon, name, status in words, one sentence of what it can see and do, and **Manage**.

- **Mail and calendar.** Example row: "Google · <address> · Connected · Reads all mail and 3 calendars · Can send and organize, asking you each time." The expanded row shows
  what is shared, what may be changed, its recent changes with Undo, Reconnect and Disconnect. Calendar names replace IDs, and "All mail" replaces `mailbox "*"` (D5).
- **Browsing.** "Lumina's browser · Always available" and "Your Chrome · <n> browsers paired", or "Not set up" (N2).
- **Apps.** Connected apps, a **Browse apps** directory (official ones first, then registry results through the new search route) and **Add an app by address**.

**Removed from Settings:** Access (its parts move to Connections, Safety and Privacy, section 5) and the "Built-in integrations" tiles, which belong to the switched-off `connectors_linking` service (N8).

**One connect sheet, in four steps, for every kind:**
1. **What Lumina will be able to do.** Three short lists: *Read* (for example your mail, your calendars), *Change, asked the first time* (send, organize, change events), *Never* (delete for good, see your password).
   - Then **Continue to Google** (or Microsoft, or the app).
2. **The provider's own page.**
3. **Choose what to share**, as a centred `Sheet`, not an inline panel (N9). Two choices sit side by side: **"Everything in this account"** and **"Choose…"** (labels or folders, calendars).
   - Nothing is pre-chosen; the privacy rule stays.
   - The primary button is **Share these**.
4. **Done:** "Connected. Lumina is loading your mail (this takes a few minutes the first time)." Under it, a starter, "Ask: What needs a reply today?", and **Open Inbox**.

**Apps:**
- **The directory sheet** shows the publisher, the address the requests go to ("Your requests are sent to mcp.asana.com"), and **Connect**.
- **After the provider's sign-in**, a permissions screen appears:
  - The tools are grouped into **Reads** and **Changes**, each in plain words. The name comes from `humanize`; the input schema sits under "Details for developers" (N17).
  - Each group has a group switch, **Always allow / Ask first / Off**. Every tool starts at Ask first, as Claude starts custom tools unset.
  - A bulk choice, "Always allow all reads", sits above the groups.
- **"Add an app by address"** asks for a name and an address. Sign-in method, your own OAuth app and transport fold under "Advanced: only if the app's documentation says so" (N3).
- **Messages after the sign-in:**
  - The return notice says "Connected to Asana. Choose what Lumina may do with it." (N16).
  - Disconnecting says "Disconnected. Lumina deleted its keys for Asana.". If the provider did not confirm, it adds "To be sure, also remove Lumina in Asana's settings." (N15).

**Browsing, "Where browser tasks run":**
- **Lumina's browser** (default): "A private browser on Lumina's servers. Nothing to install. It cannot see sites you are signed in to."
- **Your Chrome**: "Uses your own Chrome, so it can reach sites you are signed in to. Needs the Lumina extension." The steps are **Get the extension** (Chrome Web Store, when published), then a pairing code, then "Paired".
- Until the extension is published, the option is shown only to accounts that already have a paired browser (owner decision 8). Today the app asks people to type a code into an extension it never links to (N2).
- The chat header says **Runs in: Lumina's browser ▾**. The menu has the two choices, each with its one line. It is not a one-click toggle (B16).

**Your own model** (Settings > Assistant):
- A sheet with provider presets that fill in the endpoint (OpenAI, OpenRouter, Groq, Together, Other OpenAI-compatible).
- Then the model, the key, and **Test and save** (N18).

**In the chat:**
- When a request needs a service that is not connected (mail, calendar, an app the assistant found), the task strip shows a **connect card**. It is the connect sheet's first step, inline.
- The "+" in the composer lists what this chat may use, with an on/off per app for this chat.

### W4. Asking, working, finishing

- **Composer:** **+** (attach a file from the computer: uploads are on for every account, so this goes through the existing Files upload and the chat refers to the file, B7) · the text · **Mode: Auto ▾** · dictate · Send (Stop while a task runs).
  - **Mode** merges today's Tools and Auto menus (B5). It offers Auto, Answer only, Plan first and Browse the web, each with its line, then a separator and the switch **Keep going until done**.
  - When that switch is on, a removable chip "**Keeps going ✕**" shows in the composer (B6).
  - Answer style moves to Settings > General. Starters stay on Today and in the empty chat only.
- **Task strip:** unchanged in shape (`TaskStrip`). Its words come from the server's label, made specific: "Searching the web", "Reading 3 pages", "Waiting for your answer". "Thinking…" is gone (B20).
  - Approvals and questions are the ApprovalCard and question card (section 7).
- **The answer:**
  - The skills' guidance asks the assistant to put the result first (the table or the verdict) and to mark claims [1], [2] against its sources (B15). The app renders the numbers as links to the source list.
  - Working files the assistant made for itself (a `.json` it wrote while building a card) move from the answer into Details and Files.
  - A lone "Changes saved" shows only after an edit, as "Your edits to this table are saved".
- **Follow-ups:**
  - They show only when they fit: a table when the answer has a list, compare when it names two or more options.
  - Pressing one fills the composer rather than sending at once (B14).
- **Titles:** the chat title is made after the first answer: the first prompt shortened to a few words in sentence case (an assistant-written title can replace it later).
  - Empty chats are never saved.
  - The list groups by Today, Yesterday, Previous 7 days and Earlier inside each project.
  - It ends "Showing your 100 most recent chats · See all" (B8, B9).

### W5. When something goes wrong

- **One ErrorCard** wherever a task ends badly: the chat strip, the assistant panel, Activity, the live view.
  - It shows the fault's sentence (the faults registry), who acts, the main button from the fault's new `fix` field, and Try again as a secondary action. Try again is disabled, with its reason, while the cause stands.
  - Examples:
    - *Allowance used up* → "Choose a model in Settings" / "Raise the allowance" (owner).
    - *Account disconnected* → "Reconnect".
    - *Site refused automated browsing* → "Try it in your Chrome" / "Take over".
    - *Needs the owner* → "We have been told; nothing for you to do".
  - B1, B2, D16.
- **Limits:**
  - At 80% of a limit, the status line and Today say "80% of this month's limit used · $20 of $25".
  - At the limit, the task pauses with a card: "The limit you set is reached. Continue with another $5?". This is the planned reliability Part 6 behaviour, worded the same.
- **A disconnected account** is described one way on every surface: "<address> is disconnected. Google ended Lumina's access, so new mail and events stop arriving. Everything already here stays. [Reconnect]" (C7).
- **Wrong addresses** inside the app get a not-found view ("This page isn't here", Go to Today, Search); an unknown chat says "This chat doesn't exist or was deleted" (D12). Outside the app, the branded 404 (A4).
- **Expired browser pictures** collapse to one line: "The picture from this task was deleted after 24 hours, as we do for every task. The steps are below." (B4).

### W6. Looking back and staying in control

- **Activity:**
  - Columns are Task (chat title, the prompt under it), Outcome (state and a short reason), Took and Started (the full date on hover).
  - The header is sticky, with `aria-sort`; Kind is hidden while there is one kind (B12).
  - Acceptance tests run on a dedicated test account (owner decision 12).
- **The task record:**
  - The first line is in the past tense once the task has ended ("Lumina received your request").
  - "Read its instructions" and skill names are hidden.
  - Lines the assistant wrote about its own machinery (validators, widgets, frozen results) are folded under "Technical notes" (B3).
  - Failed steps carry their reason above "Output" (the `why` field exists, B2).
  - Durations read "took 3 s".
- **Safety** (customer; read-only until decision 13, see `r3-connections.md`):
  - The protections a person can change, in plain words: "Hand checkout back to me", "Ask me before buying, sending or deleting", "Stop at blocked sites and 'Are you human?' checks". It keeps today's four-part explanations, the best content in the app.
  - "How long Lumina waits for you" is a two-column table.
  - "What acts without you" moves here from Access.
- **Privacy:**
  - What Lumina keeps for you (from Access) and the retention table (from Account).
  - Export and delete when `account_self_service` is on. Until then, "Write to privacy@… to get a copy or delete your account" (D7).

### W7. Mail and calendar, like the best mail apps

- **Mail actions are always drawn:**
  - A toolbar in the open thread: Archive, Delete, Mark unread, Star, Move.
  - Hover actions on rows, a select-all box, and an action bar for a selection.
  - The first use without the permission opens a short dialog:
    - "Let Lumina organize <address>? To archive, label, star or delete mail from here, Google needs to give Lumina permission to change this mailbox. Every change can be undone."
    - The buttons are **Continue to Google** and Not now.
  - This replaces the paragraph above Reply and the "read only here" bar (C1). It changes a written rule in `DESIGN.md`, "Mail" (owner decision 1).
- **The list:**
  - Strip invisible preview padding (C2).
  - Show only the person's own labels, with formatted counts (C8).
  - An account marker instead of the full address on every row (C9, test first).
  - Full date on hover, short row names for screen readers (C18).
  - Empty views say why ("No mail in <address>'s Inbox. Last checked 12 min ago. [Show all accounts]", C10).
- **Addresses:**
  - `/app/inbox/sent`, `/app/inbox/label/<id>`, `/app/inbox/<thread>`, `/app/calendar/week/2026-11-23`; titles like "Inbox (999+) · Lumina" (C3).
- **Ask Lumina in the thread:**
  - A button opens the assistant panel scoped to this thread, with Summarize, Draft a reply and Add to calendar (C20). The selection mechanism exists (`useSelection`).
  - The empty reading pane adds "Or ask Lumina: 'What needs a reply today?'".
- **Mark read when opened:**
  - On by default for new accounts, matching Gmail (C19, owner decision 6).
- **Calendar:**
  - "+N more" inside its cell, with the day in its name (C4).
  - The details panel at most 360 px, overlaid so the week keeps seven days; "Panel width" renamed (C5).
  - One time format, and a due time shown once (C6).
  - One account tree with a parent checkbox (C15).
  - Contrast and `aria-current="date"` (C16).
  - The first scroll snapped to a full hour (C17).

---

## 5. Information architecture after the remodel

**Rail:** Today, Chat, Inbox, Calendar, Files, Activity (waiting count); at the bottom Search (⌘K), Assistant (⌘J), Settings, the account.
- Safety leaves the rail: customers find it in Settings > Safety; the owner console becomes Settings > Owner.
- At 1280 px and wider, labels sit under the icons in a 72 px rail. This is owner decision 2: a first-click test decides, because `DESIGN.md` chose hover labels on purpose.
- The Assistant gets its own glyph (a speech bubble with a spark), not the logo's (D13).

**Settings** (`/app/settings/<section>`):

| Section | Holds | Comes from |
|---|---|---|
| General | Look and feel ("on this device"), Answer style ("Text only / With tables and charts / Interactive", every description visible) | General |
| Assistant | Your name, Model (Lumina, or your own key), Memory notes | Assistant, B11 |
| Connections | Mail and calendar, Browsing, Apps (W3) | Access, Integrations, Assistant's browser card |
| Safety | The protections you can change, what acts without you, how long Lumina waits | Safety menu (customer part), Access |
| Usage | This month (dates, reset, who pays), spending limits with alerts, the biggest tasks | Usage, D8 |
| Privacy | What Lumina keeps, retention, export and delete, the privacy policy | Access, Account, D7 |
| Account | Email, sign out, **sign out everywhere** (this device included, as `POST /auth/revoke-sessions` does; today only in the old portal), organization, open-source acknowledgements | Account, D3, D8 |
| Owner (owner only) | The operator switches and system status (the console's server items, read-only lines, no switches) | Safety console, D1 |

**Addresses and titles.** Every view has a route and a title, composed by one `usePageTitle(...)` into the existing `useTabSignal` title (which already adds "Needs you"): "Usage · Settings · Lumina", "<chat title> · Lumina", "Week of Nov 23 · Calendar · Lumina". Knowledge becomes **Sources** (`/app/files/sources`, `/app/sources/<id>`, the old routes redirect), shown as a "Files | Sources" switch at the top of both. Commitments move to Today as "Follow-ups" (C14).

**On a phone:** the bottom bar keeps five entries. Settings opens as a list of its sections, each with a back arrow (D20). The composer is one row until focused (B20). Each of these is checked live on a phone before it is built (the audit could not reach live phone views).

---

## 6. Visual system and smoothness

**Tokens (generated, `tokens.css`):**
- Add `--border-control`, at least 3:1 against cards. It draws input edges, off-switch tracks and the selected segment's ring (D14, A7). `theme.test.ts` gains a 3:1 check for it.
- Failed and blocked get a filled mark, the same weight as Done (B13).
- The 30 literal font sizes and 28 radii in the stylesheets move to the scale and the five radius tokens (N14).

**New shared components** (each gets a test and its row in `LAYOUT.md`):

| Component | Replaces |
|---|---|
| `ApprovalCard` | `Permission`, `ChangeApproval`, the MCP wait cards, the approval rows in Activity and Live (N5, N6) |
| `ErrorCard` | the generic failed states and 40 "Please try again" messages (B1, N11) |
| `ConnectSheet`, `ChooseSheet`, `ConnectionRow` | `AddAccount`'s menu, `ChooseAccess` (inline, bare inputs), the MCP add/settings sheets, Access cards |
| `SetupChecklist` | nothing (new, W2) |
| `StatusMark` | the separate status renderings (one vocabulary, section 9) |
| `DateText`, `Count` | ISO slicing in 12 places and scattered locale calls (C12, N13); thousands separators and "999+" (B10, C8) |
| `Choice`, `Check` | 30 bare radio and checkbox inputs (N19) |
| `Toast` with Undo | the per-page undo notices in Mail and Calendar, generalised to Files, chats and approvals |
| Skeleton presets (rows, cards, table) | 23 plain "Loading…" texts (N10, B9) |
| `NotFound` | silent redirects (D12, B18) |

**Smoothness:**
- **Optimistic local actions with Undo** (archive, star, move, delete a file, archive a chat), meeting the 100 ms target.
- **Prefetch on hover and focus** for chats, threads and task records, generalising today's "next thread" prefetch.
- **Route changes cross-fade in 120 ms** with the View Transitions API. They are off under Reduce motion and never move anything already drawn (policy 7).
- **Skeletons draw the final shape.**
- **Sticky headers** on Activity and Files.
- **The 93 inline `style={{…}}` attributes become classes** (N12).
- **The sign-in page shows the still globe** until the form can be used, then loads the 3D globe. The emoji bundle is not loaded there (A12).

**Brand presence:**
- The spark mark becomes `favicon.svg`, `favicon.ico`, `apple-touch-icon.png` and a manifest.
- An Open Graph picture: the mark and the value line on the dark globe.
- Signed in, the tab keeps its live icon (`useTabSignal`).

---

## 7. Surface by surface

- **Public pages:** W1. The privacy policy:
  - Fix the read-only versus send/change paragraph (A5).
  - Add a contents list, ids on headings and 70-character lines.
  - A short version of five or six lines.
  - A closing contact section and footer (A6).
  - A contact address on the domain (A10).
- **Today:** the Get ready card (new accounts), then Needs you (ApprovalCards), Coming up (meetings and deadlines in two lists), Unread ("12,408 unread · newest first", honest until triage exists), Tasks ("Nothing running. Tasks you start above show up here. See past tasks"), This month ("$8.40 of $25 · resets Dec 1"), Follow-ups (from Sources). The greeting uses the profile name or none (B10, B11).
- **Chat:** W4.
  - The header holds the title, "Runs in ▾", Browser and the options menu.
  - "What should we work on?" becomes the empty chat's heading, in the right level (B17).
  - The 24 px overflow is fixed at the frame (B19).
- **Activity and task record:** W6.
- **Inbox and Calendar:** W7.
- **Files and Sources:**
  - One line per file: Name, Kind, Size, Modified ("Nov 15"), Source ("Assistant" / "You").
  - Rename, Versions and Delete go into "More"; Preview and Download appear on hover.
  - A failed preview says "No preview for this spreadsheet. Download it to open in Excel, Numbers or Sheets.".
  - Every folder that holds files is listed, and the assistant's output folder is named "From your assistant".
  - Grid view shows thumbnails or is removed (C11–C13).
  - Sources fix their plurals and the zero-passage words (C14).
- **Settings:** section 5.
  - Copy fixes in General: delete the Ultra sentence; "Turns off the moving background and animations".
  - In Usage, "Credits" becomes "Open-source acknowledgements" under Account (D8, D9).
- **Frame:**
  - Focus returns to the opener after ⌘K and the assistant panel close (D10).
  - The account menu holds Settings, Usage this month, Keyboard shortcuts, Privacy policy, then Sign out with a log-out icon (D18).
  - The command palette shows each recent with its age, hides empty chats, uses the placeholder "Search chats, mail and files, or type a command", and offers "Open Inbox" when accounts exist (D17).
  - Headings follow the page's h1 in reading order (B17, D19).
- **Owner tools:**
  - The Safety console becomes Settings > Owner in the app's own style. It drops the `root@lumina` costume and fake window buttons.
  - Labels are plain: "Let the browser assistant read page text (not just screenshots)" for "Show JEV …".
  - Server items are read-only status lines, and "Not active yet" replaces `[ON]` for what is not enforced.
  - Rows are at least 32 px tall, with 8 px between a switch and its explanation (D1, D15).
  - The rail button goes. A small amber dot on Settings, and a line at the top of Owner, names the protections that guard money or sending when they are off (D2).

---

## 8. Copy and voice

Rules:
- Say what happens, in the customer's words.
- One name per thing.
- Sentences, not system states.
- No internal names (MCP, cell, run, relay, skill, JEV, OpenClaw, SSRF, Caddy, credentials) on a customer screen.
- Developer details sit behind "Details for developers".

| Today | After |
|---|---|
| MCP connections · Custom server | Apps · Add an app by address |
| Integrations · Access | Connections (and Safety, Privacy) |
| Built-in integrations (switched-off service) | not shown |
| Allow changes for <address> | Let Lumina organize <address>? (where it is used) |
| Tools ▾ / Auto ▾ | Mode: Auto ▾ |
| Keep working until complete | Keep going until done (chip: Keeps going ✕) |
| Basic / Medium / Interactive | Text only / With tables and charts / Interactive |
| Done · confirmed / Done · not confirmed / Done / Partly done or blocked | Done, checked / Done, not confirmed / Done / Partly done, Stopped: <cause> (section 9) |
| The run failed. The run ended with an error before it finished. | Stopped: <the cause> + the fix |
| Its access ended / Needs you / Open Access | <address> is disconnected … [Reconnect] |
| Authorization and tool discovery completed. Choose which tools to enable. | Connected to <app>. Choose what Lumina may do with it. |
| Disconnected and local credentials deleted. Provider revocation failed … | Disconnected. Lumina deleted its keys for <app>. To be sure, also remove Lumina in <app>'s settings. |
| Sources and commitments / Knowledge | Sources; Follow-ups on Today |
| Credits (licences) | Open-source acknowledgements |
| Classic view | removed |
| Recover account / Request instructions / Complete verification | Reset your password / Email me a reset code / Change password |
| Sign in to your workspace. Access is by invitation. | Sign in to Lumina · New to Lumina? Request an invitation |

---

## 9. One status vocabulary

The words are produced once, in `work.py`; every screen renders `task.label` (`AGENTS.md`).

| State | Word | Mark | One-line meaning (tooltip, help) |
|---|---|---|---|
| working | the current step ("Searching the web", "Reading 3 pages"); with no tool running, "Deciding the next step" | violet pulse | what Lumina is doing now |
| needs you | Needs you: <what> ("Needs your OK", "Needs your answer", "Needs you in the browser") | hand | the task is waiting for you |
| done, checked (`verified`) | Done, checked | filled check | finished, and Lumina compared the result with what it recorded doing |
| done (`not_applicable`) | Done | hollow check | finished; there was nothing to check (looking something up) |
| done, not confirmed (`unverified`) | Done, not confirmed | hollow check, dashed | the run finished, but nothing Lumina can check confirms the result |
| partly done | Partly done: <reason> | half mark | some of it was done; the reason says what was not |
| blocked | Stopped: <cause> | square | something stopped it that Lumina could not get past; the card has the fix |
| failed | Failed: <cause> | filled alert | it stopped because of the cause; the card has the fix |
| stopped | Stopped by you | square | you stopped it; what was done is kept |

**Corrected on 2026-11-29.** The first version folded "Done · not confirmed" into "Done". That breaks `lumina/AGENTS.md`: "the run finished" and "the result was
confirmed" are separate facts and must stay worded apart. The three Done words stay. The full table, with tones and the `short` cause, is in `r2-endings.md`.

The Activity filters use the same words (Everything, Needs you, Working, Done, Partly done, Stopped, Failed). The live line is "Live" everywhere.

---

## 10. Build order

Each phase is one pull request (two at most), merged, deployed and looked at on `getlumina.pro` before the next. The checks in `AGENTS.md` are mandatory for every phase:
- `npm run build`, which runs the layout and design checks.
- `node tests/layout-browser.mjs --full` and `node tests/visual-browser.mjs`, with baselines approved only after looking at them.
- The mail, calendar and work fixtures for those surfaces.
- The unit tests.
- The platform test suites when the server changes.

New routes and states go into `tests/layout/scenarios.mjs`. Viewport height 836 is added to the sweep, because C4 appears only at that height.

| Phase | What | Size | Server part | Main files | Spec |
|---|---|---|---|---|---|
| **R1 Trust and first impression** | W1 whole; Classic view removed and `/account/` redirected (billing stays); sign out everywhere in Account; privacy policy fixes; favicon, meta, Open Graph, manifest; robots and sitemap; branded 404 | S–M | templates, email subjects, `/account/` redirects, `build.mjs`, `open_signups` switch | `platform/accounts/templates/accounts/*`, `platform/deploy/vercel/*`, `lumina/index.html`, `pages/Login.tsx`, `pages/Settings.tsx` | `r1-trust.md` |
| **R2 Honest endings and addresses** | ErrorCard with `fix`; one status vocabulary; one disconnected message; NotFound; `usePageTitle`; inbox, calendar, files and settings routes; skeletons for every "Loading…"; expired pictures; follow-ups; chat list loading; DateText and Count; headings, focus, the 24 px scroll; switched-off tiles hidden | M | `work.py` words and the fault in the summary, `faults_registry.py` `fix` and `short` | `components/work/*`, `lib/tabSignal.ts`, `lib/useTabSignal.ts`, `App.tsx`, `pages/*`, `lib/format.ts` | `r2-endings.md` |
| **R3 Connections and setup** | Settings IA; Connections page; ConnectSheet and ChooseSheet; app directory and Add by address; tool permissions by group; Runs in; own-model presets; Access dissolved; Safety (read-only for customers) and Privacy; Today renamed; Get Lumina ready; connect card in chat | M | `GET /v1/account/mcp/search`; `readOnlyHint` stored; profile name; `GET /v1/safety/mine`; `connect_suggested` | `components/McpConnections.tsx`, `components/hub/Connect.tsx`, `components/AccessPage.tsx`, `pages/Info.tsx`, `components/YourBrowser.tsx`, `components/BrowserToggle.tsx`, `components/OwnModel.tsx`, `pages/Settings.tsx`, `pages/Home.tsx` | `r3-connections.md` |
| **R4 Composer, chat and records** | Mode menu; Keeps going chip; attach through uploads; titles and date groups; no empty chats; ApprovalCard everywhere; approvals out of Settings; task record language and replay; Activity table; answer-first guidance and citations; `ask_in_place` and `approve_in_place` on | M | `agent_rules.py`; `files` on send; chat list filter; `technical` notes; switches | `components/Composer.tsx`, `components/ChatList.tsx`, `components/work/*`, `pages/Activity.tsx`, `pages/Live.tsx`, `components/response/AgentResponse.tsx` | `r4-chat.md` |
| **R5 Mail, calendar, files** | W7 whole; Files list, previews, folders; Sources and Follow-ups | M | migration `0057` (mark-read default); preview stripping; the archive query checked | `pages/Inbox.tsx`, `components/hub/*`, `pages/CalendarPage.tsx`, `pages/Files.tsx`, `components/files/*`, `pages/Knowledge.tsx` | `r5-mail-files.md` |
| **R6 Visual polish and smoothness** (alongside R2–R5) | `--border-control` and status weights; type and radius cleanup; inline styles out; Choice and Check; Toast with Undo; view transitions and prefetch; rail labels (if decided); Today's cards; Usage; account menu; command palette; owner console as Settings > Owner; live phone check and fixes | M | `/v1/costs` period, reset and payer | `styles/*`, `components/ui/*`, `components/frame/*`, `components/safety/*` | `r6-polish.md` |

R1 can ship on its own in a few days and fixes the three highest-impact findings of the audit.

**Order and dependencies:**
- R1 depends on nothing.
- R2 comes before R3, R4 and R5, because they use its routes, `usePageTitle`, `Skeleton`, `DateText`, `Count` and `ErrorCard`.
- R6a (tokens, `Choice`, `Check`, `Toast`) lands next to R2, so that later phases use the new primitives instead of the bare inputs.
- R4a's ApprovalCard comes before R5, because mail changes that wait use it.
- R6d (the owner console, the rail, phones) comes last.

**Before any phase:**
- Land or park the uncommitted work on `layout-followups`: it touches `Settings.tsx`, `Shell.tsx`, `Chat.tsx`, `Files.tsx`, `Nav.tsx` and the styles.
- Run `lumina-index ensure`.
- Compare `/var/lib/agentai-deploy/last` with `origin/main`.
- Re-run the counts in the phase file's starting point.

---

## 11. Decisions for the owner

Each has a recommended answer and what it rests on.

1. **Mail draws its standard actions and asks for the permission on first use** (changes `DESIGN.md`, "Mail"). *Recommend yes*: the owner's 2026-11-22 goal that the Inbox behave like Gmail; Gmail's toolbar and hover actions; NN/g on asking when the feature is chosen.
2. **Rail labels at 1280 px and wider** (changes `DESIGN.md`, "The workspace frame"). *Recommend trying* it with a 5-person first-click test; it rests on NN/g's icon research, which says navigation icons need visible labels.
3. **Open sign-up as "Request an invitation"**, with approval still one by one. *Recommend yes*: the flow exists and is rate-limited; it gives a stranger a next step.
4. **Google verification for Gmail scopes.** If planned, the public page in R1 is required (Google's homepage rules exclude sign-in pages).
5. **Search engines:** allow `/` and `/privacy`, keep `/app/`, `/account/`, `/auth/`, `/v1/` out. *Recommend yes* once the page exists.
6. **Mark mail read when opened**, on by default for new accounts. *Recommend yes* (mainstream convention); existing accounts keep their setting.
7. **Turn on `ask_in_place` and `approve_in_place`** once the ApprovalCard ships (R4). *Recommend yes*: it removes "Tell Lumina to continue".
8. **The Chrome extension:** publish it in the Chrome Web Store. Until then, show "Your Chrome" only to accounts that already have a paired browser.
9. **`account_self_service`:** its prerequisites are one offboarding of a throwaway account with a real assistant, and the policy text. Until then, the copy change in W6.
10. **Contact addresses on the domain** (`privacy@`, `hello@`), forwarding to the current inbox.
11. **A profile name field** for the greeting and for emails.
12. **Acceptance tests on a dedicated test account**, so they stop filling the owner's Activity. `deploy/acceptance_live.py:29` already uses "the owner's own test
    account". First confirm whether that is the account the audit saw.
13. **(added 2026-11-29) May every customer change their own protections in Settings > Safety?** Today only the owner and accounts the owner granted can reach them
    (`accounts/safety.py`). *Recommend yes*, through the existing "mine" scope, audited, with a confirmation before a money or sending protection is turned off.
    Until then, customers see their protections read-only.

| Decision | Needed by |
|---|---|
| 3, 4, 5, 10 and the policy text diff | R1 |
| 8, 9, 10, 11, 13 | R3 |
| 7, 12 | R4 |
| 1, 6 | R5 |
| 2 | R6d |

---

## 12. How we will know it worked

| Change | Measure | Today |
|---|---|---|
| R1 front page and sign-in | 5-second test, 5–8 outsiders: what it does and what they would do next (target 4 of 5); invitation requests a week | run the test before R1 |
| R1 reset flow | requests → codes entered → passwords set → signed in at `/app/` within 15 min | read from server records before R1 |
| R2 ErrorCard | failures followed by another failure with the same fault code from the same account within 30 min (blind retries); failures followed by the fixing action within 10 min | from the faults records |
| R3 Connections | connect sheets started → accounts sharing something; new accounts finishing Get ready; time from first sign-in to first finished task | from hub link records and task records |
| R3 Connections page | 5-person check: "Is your Gmail connected? What can Lumina read?" (target 5 of 5) | the current page answers both ways |
| R4 approvals | time from "Needs you" to a decision; share decided in place | from handoff records |
| R5 Mail | organize actions a week per active mail account; share of accounts granting changes after the dialog | from receipts and grants |
| Everywhere | the layout sweep at zero defects; contrast tests including `--border-control`; a title on every route (a unit test) | gates exist |

---

## 13. Corrections found while preparing the phases (2026-11-29)

Each phase file's starting point was checked against the code and the live switches. These points of the first version were wrong or incomplete. The phase files
already use the corrected version.

| Where | First version | Checked fact | Now |
|---|---|---|---|
| §1, R1 | the switch `signup` | it is `open_signups` (`switches.py:89`), with no entry live | `open_signups` |
| §9, R2 | "Done, checked / Done / Partly done" | `AGENTS.md` requires the finish and the confirmation to stay worded apart; `unverified` is a real third case | three Done words (§9) |
| §5, R1 | "sign out everywhere else" | `POST /auth/revoke-sessions` signs out this device too | "Sign out everywhere", no server change |
| W5, R2 | a "Nothing running" view for `/live` | `AGENTS.md`: "`/live` alone is not a destination" | `/live` still goes to the open task or Activity; Activity says "No task is running right now." |
| W6, §5, R3 | Safety "moves" the customer part of the Safety menu | the menu is owner and granted accounts only; customers get 404 | read-only `GET /v1/safety/mine`; changing them is decision 13 |
| §1, R3 | "one optional field" on the profile | Django's `auth_user.first_name` already exists | no migration |
| W3, R3 | tools grouped into Reads and Changes | the server keeps no `readOnlyHint`, and "No remote annotations grant authority" (`service.py:3`) | the hint is stored for grouping only; "Always allow all reads" lists its tools and grants each one as the customer's own choice |
| W3, R3 | "+" with an on/off per app for this chat | that needs a per-conversation setting the tool relay respects (new internal part) | R3 ships the read-only list; the per-chat off is proposed separately |
| W3, R3 | a connect card when a request needs a service | with no mail account, `lumina_mail_accounts` returns an empty list, so nothing tells the app | a `connect_suggested` task event becomes a `connect` need |
| R4 | "skills text" | the assistant's guidance is `agent_rules.py` (written into each workspace by `cell_config.py`), not `config/skills/` | `agent_rules.py` |
| W4, R4 | attach "goes through the existing Files upload" | `send` has no attachment field | `send` accepts up to 5 upload ids, checked as the account's own scanned files |
| W7, R5 | "the mark-read default is a stored setting" | the default is in code (`mail_limits.py:11`); accounts without a stored value would flip | migration `0057` writes `false` for existing accounts first |
| §5, R6 | Usage shows the period and reset | `/v1/costs` has no period bounds or payer | a small server part in R6c |
| R6 | "Credits" moves | the OpenMoji credit must be kept word for word (licence) | moved unchanged |
| N10–N14 | 23 / 40 / 93 / 12 / 30 / 28 | recounted: 23 "Loading…", 66 "try again" (case-insensitive), 93 inline styles (77 outside `gen/` and `vendor/`), 12 ISO slices, 34 font-size and 62 radius literals, 31 bare inputs | the phase files give the commands to recount |
| R1 | `/account/login/` redirects to `/app/` | the release's own probe (`deploy/release.py` `PROBES`) expects `/account/login/` to answer 200, and the deploy program updates itself only from the next deploy | `/account/login/` stays a working Lumina sign-in page; it goes to `/app/` after signing in. `/account/` and the old portal pages redirect |
| R1 | delete `home.html` and the portal menu | the old chat, requests, usage and connections pages became unreachable too, with their own views and tests | all five portal pages, their page views and their tests are gone; their addresses redirect. The overview held the only Telegram linking UI (Telegram is not configured on the server); Phase 7 needs linking in the app |
| R1 | front-page pictures as `.webp` screenshots from the fixtures | drawn HTML needs no image files and cannot carry private data | the pictures are drawn in the page's own HTML, as on the concept screen |
| R1 | contact `hello@` on the sign-in card | decision 10 is not taken, and the current address is personal | every Contact link goes to `/privacy#contact`, the policy's new contact section: one place to change when the addresses exist |
| R1 | `login-pending` layout scenario | the pending state needs a real confirmation code | `login-request` (form and sent) and `login-badlink`, which has the same card |

---

## Sources

Research, as of 2026-11-28:
- OpenAI Help, *Connected apps in ChatGPT* (Plugin directory since 9 Jul 2026, default and per-app permissions): https://help.openai.com/en/articles/11487775-connected-apps-in-chatgpt
- OpenAI, *Plugins and skills* walkthrough (connect Gmail and Calendar in Plugins, use with `@`): https://developers.openai.com/training/walkthroughs/plugins-and-skills
- OpenAI Help, *Using cloud browser in ChatGPT* (permission for new websites, take over, secure sign-in, separate sessions): https://help.openai.com/en/articles/20001280-using-cloud-browser-in-chatgpt
- OpenAI Help, *ChatGPT agent FAQ* (replaced by ChatGPT Work): https://help.openai.com/en/articles/11752874-chatgpt-agent-faq
- OpenAI Help, *Privacy Center in ChatGPT* (Sept 2026): https://help.openai.com/en/articles/20001488
- OpenAI, *Introducing ChatGPT Pulse* (daily cards from chats, memory and connected apps): https://openai.com/index/introducing-chatgpt-pulse/
- Claude Help, *Use connectors* and *the connectors directory* (custom connector by name and URL, Always allow / Needs approval / Blocked, unset tools ask first): https://support.claude.com/en/articles/11176164-use-connectors · https://support.claude.com/en/articles/11724452-use-the-connectors-directory-to-extend-claude-s-capabilities
- Claude Help, *How Claude suggests connected apps* (suggestions in the thread, per-chat off from "+", confirmation before booking or buying): https://support.claude.com/en/articles/14730684-how-claude-suggests-connected-apps
- Claude Help, *Understanding Claude error messages* (approaching-limit warnings, when use returns): https://support.claude.com/en/articles/12466728-understanding-claude-error-messages
- Google, *Use Gemini Agent for multi-step tasks* (Confirm / Decline, Confirm all): https://support.google.com/gemini/answer/16596215
- Google, *Put Gemini to work for you* (Tasks with Gmail and Calendar, with permission): https://blog.google/innovation-and-ai/products/gemini-app/tasks-in-gemini-free-new-features/
- Google Workspace Updates, preview cards before sending or scheduling (Sept 2026): https://workspaceupdates.googleblog.com/2026/09/create-content-schedule-events-and-coordinate-tasks-across-Workspace-regardless-of-what-app-you-are-in.html
- Manus, product blog (live computer panel, task replay; secondary sources): https://manus.im/blog/product · https://www.quicknode.com/builders-guide/tools/manus

UX and accessibility research cited through the audit (each finding in `findings-map.md` names its own): Nielsen Norman Group (homepage principles, login walls, error messages, permission requests, empty states, icon usability, state switches, data tables, AI agents), Baymard (line length), GOV.UK Design System (404, disabled buttons), WCAG 2.2 (1.3.1, 1.4.1, 1.4.3, 1.4.11, 2.4.2, 2.4.3, 2.4.6, 2.5.8, 3.2.4, 3.3.3), WAI-ARIA APG (dialog, sortable table).
