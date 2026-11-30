# Experience remodel R2: honest endings and addresses

**Status (2026-11-29): READY, NOT STARTED.** The plan is `README.md` (W5, sections 5, 6 and 9). Findings: B1, B2 (the verdict and `why` part), B4, B9, B13, B14, B17,
B18, B19, C3, C7, D10, D11, D12, D16, D19, N8, N10, N11, N13, N20.

Size: M, two pull requests:
- **R2a** is the server words and the ErrorCard.
- **R2b** is the addresses, titles, skeletons, NotFound and the date and count components.

R2a needs no migration. R3–R5 build on R2b's routes, `usePageTitle`, `Skeleton`, `DateText` and `Count`, so R2 comes before them.

## Starting point (checked 2026-11-29 on `2b91dd2`)

**Server words** (`platform/agentai_platform/work.py`):
- `label_of` (line 92) produces "Done · confirmed" (`verification == 'verified'`), "Done · not confirmed" (`'unverified'`) and "Done" (`'not_applicable'`). It also
  produces "Partly done", "Continuing towards your goal", "Blocked", "Failed", "Stopped" and "Ended".
- `NEEDS` (line 43) says "Waiting for your permission", "Waiting for your answer", "You have the browser", "Waiting for you in the browser", "Waiting for location
  permission", "Goal on hold" and "Paused".
- `WAITS` says "Waiting for the model", "Waiting for the model provider" and "Waking your workspace". `DOING` says "Searching the web", "Reading a page", "Using the
  browser" and others.
- `tone_of` gives `ok`, `unsure`, `bad`, `attention`, `live`, `muted` or `pending`.

**A written rule the plan's section 9 broke.** `lumina/AGENTS.md` says: *"The run finished" and "the result was confirmed" are separate facts (`outcome`,
`verification`) and must stay worded apart.* `outcome.py` sets `unverified` when "a claim the page does not back, or a job that did not finish" exists. Folding
"Done · not confirmed" into plain "Done", as section 9 proposed, would hide that fact. R2 keeps three words for a completed task (see the vocabulary below), and the
README's section 9 is corrected to match.

**Faults:**
- Every failed or stopped request already has a row in `faults` (migration `0055_faults.sql`, indexed `faults_request(account_id, request_id)`), written by
  `chat_driver._close(…, fault=…)`.
- `faults_registry.REASONS` holds 76 reasons. Each has `kind`, `actor`, `customer` (the sentence), `assistant`, `effect`, `alert` and `expected`. **None has a
  fix.**
- The task summary (`work.py`, `summary`, around line 494) sends `outcome`, `verification` and `note`, but not the fault's reason. So the app cannot choose a fix
  button today.
- `tests/test_faults.py` checks every row of the registry.

**App:**
- **Routes** (`lumina/src/App.tsx`):
  - `path="*"` sends any unknown address to `/` without a word (D12). `/live` and `/browser` redirect (B18).
  - `inbox`, `calendar`, `files` and `knowledge` carry no folder, thread or view (C3). The Inbox holds its mailbox in component state: `only` (the account),
    `label` (`'inbox'`…) and `providerLabel` (`Inbox.tsx:62`). The Calendar holds `view` and `anchor` (`CalendarPage.tsx:47`).
  - Settings already has `/settings/:section`.
- **Titles:**
  - Only `lib/useTabSignal.ts` sets `document.title`, with `tabTitle(signal, needs)`; no view has a title of its own (D11, N20).
  - `lumina/AGENTS.md` keeps a rule for `/live`: "`/live` alone is not a destination (it goes to the open task, or to Activity)". R2 keeps that rule and only says
    why, instead of adding a "Nothing running" page.
- **Counts** (re-run each command at the start; the numbers move):
  - "Loading…": 23, from `rg -c 'Loading…|Loading\.\.\.' src -g '!*.test.*'`.
  - "try again", case-insensitive: 66, from `rg -ci 'try again'`. The README's 40 counted whole messages only.
  - ISO slicing: 12, from `toISOString().slice`, `.slice(0,10)` and `.slice(0,16)`.
  - Locale formatting spread over 13 files.
- **Follow-ups** (`pages/Chat.tsx:203-209`): three fixed chips ("Show as table", "Show as chart", "Compare side by side") under the last agent answer longer than 160
  characters. `askAgain` sends at once (B14). `Composer` already takes `seed={{ text, n }}`, which fills the composer without sending.
- **Expired pictures:** `components/LiveScreen.tsx:67` hides a picture that fails to load (`style.display = 'none'`), which leaves a black frame (B4).
  `pages/Live.tsx:96` says "The last picture saved for this task. Pictures are kept for 24 hours."
- **Chat list** (`components/ChatList.tsx:13`): it says "Your chats will appear here." whenever the list is empty, including while it is loading. `state/data.tsx:22`
  starts `chats` as `[]` with no loaded flag (B9).
- **Built-in integrations tiles** (`pages/Info.tsx`): they read `/v1/account/connections`, the `connectors_linking` service, which has no entry on the live server.
  So Gmail shows "not connected" while the Inbox has accounts (N8, the cause of D4). `app.features.connectors` already says whether that service is on.
- **Assistant panel** (`components/frame/Assistant.tsx`): D16 says it calls a failed request "Done" and counts failures twice. Its turns use `TaskStrip`; find
  where it words the ending or the count (`rg -n "Done|failed|count" src/components/frame/Assistant.tsx`) and remove that wording in favour of `task.label` and the
  ErrorCard.

## The vocabulary (replaces README section 9)

| Server state | Word (`task.label`) | Mark | Tone |
|---|---|---|---|
| working, a tool running | `DOING` words, made specific where the count is known: "Reading 3 pages" when three reads run at once | violet pulse | live |
| working, no tool | "Deciding the next step" (`WAITS['model']`, today "Waiting for the model"), "Waiting for the model provider", "Waking your workspace" | violet pulse | live |
| queued, starting, reconnecting, stopping | unchanged ("Next in line", "Getting ready", "Reconnecting", "Stopping") | dotted ring | pending |
| needs you | "Needs your OK" (approval), "Needs your answer" (question), "Needs you in the browser" (handoff), "You have the browser" (control), "Needs your location" | hand | attention |
| completed, `verified` | **Done, checked** | filled check | ok |
| completed, `not_applicable` | **Done** | hollow check | ok |
| completed, `unverified` | **Done, not confirmed** | hollow check, dashed | unsure |
| partial | "Partly done" or "Continuing towards your goal" | half mark | attention or live |
| blocked | "Stopped: <short cause>" (the verdict already says "Stopped: " + note) | square | attention |
| failed | "Failed: <short cause>" | filled alert | bad |
| cancelled | "Stopped by you" | square | muted |

The short cause is the fault's new `short` field: at most 40 characters, written once per reason in the registry ("allowance used up", "account disconnected",
"site refused automated browsing"). The full sentence stays in `note`.

The Activity filters use the same words: Everything, Needs you, Working, Done, Partly done, Stopped, Failed (`pages/Activity.tsx:33-34`).

## Work

### R2a: server words and the ErrorCard

1. **`faults_registry.py`:**
   - `Reason` gains `fix: str = ''` and `short: str = ''`. `fix` comes from a closed list, `FIXES`:
     - `retry`: try again now.
     - `retry_later`: try again later; `retry_after_epoch` says when.
     - `smaller_request`
     - `open_model_settings`: Settings > Assistant > Model.
     - `open_usage`: Settings > Usage, with the limit field focused.
     - `reconnect`: Settings > Connections, or the account's row when the fault's `detail_json` names the connection.
     - `take_over`: open the live view's Take control.
     - `use_own_browser`: the "Runs in" choice, R3.
     - `owner_told`: nothing for the customer to do.
     - `open_task`: open the record.
   - Fill `fix` and `short` for all 76 reasons. For example: `model.allowance_exhausted` → `open_model_settings`; `task.spending_limit` → `open_usage`;
     `connector.needs_customer` → `reconnect`; `browser.human_check` and `browser.site_refused` → `take_over` (plus `use_own_browser` as the second choice once R3
     exists); every reason with `actor == 'owner'` → `owner_told`; `retry_later` kinds → `retry_later`.
   - `tests/test_faults.py` gains:
     - every reason has a `fix` in `FIXES` and a `short` of 1–40 characters;
     - the sentence names no provider or host (the existing rule).
2. **`work.py`:**
   - `label_of` uses the vocabulary above. The `Done · …` strings go. `DOING['read']` gets a count when several reads are in `now`.
   - The summary gains `fault`: `{reason, kind, actor, effect, fix, short, retry_after_epoch}`. It comes from the newest `faults` row of the request
     (`SELECT … FROM faults WHERE account_id=? AND request_id=? ORDER BY created_epoch DESC LIMIT 1`, which uses the existing index), and only for an ended task whose
     outcome is `failed`, `blocked` or `partial`. `note` is unchanged.
   - `tests/test_work.py`: one case per row of the vocabulary table, plus "the fault reaches the summary" and "a completed task has no fault".
3. **App, `lib/work.ts`:** add `fault?` to `TaskSummary`, `verdict()` keeps its sentences, and a new `FIX_ACTION` maps a fix id to `{ label, to | action }`. The
   labels, in order: "Choose a model", "Change the limit", "Reconnect", "Take over", "Try it in your Chrome", "Try again", "Try again in N min", "Open the task".
   `owner_told` shows the line "We have been told. Nothing for you to do." and no button.
4. **`components/work/ErrorCard.tsx`** (new, with a test and a `LAYOUT.md` row):
   - It shows the cause sentence (`task.note`), then who acts ("You can fix this" or "On our side"), the fix button as the primary action, and **Try again**
     (`controls.retry`) as the secondary one.
   - Try again is disabled, with its reason shown, only where the cause is visible: `owner_told` ("We are fixing this; trying again now would fail the same way") and
     `retry_later` until `retry_after_epoch`.
   - It is used by `TaskStrip`'s ended record, the Assistant panel, Activity's inspector and `pages/Live.tsx`. The 48 px orb stays as it is: no looping orb on an error
     (`AGENTS.md`).
5. **Status marks.** `components/work/parts.tsx` and the status-dot CSS: a filled mark for failed, the same weight as Done (B13). R6 moves the colours to tokens.
6. **API errors** outside tasks (the "try again" strings): one `errorWords(e: unknown, context)` in `lib/api.ts`. It maps `ApiError.code` and `status` to a sentence
   (429 → "Too many requests. Wait a moment."; 409 → "This changed meanwhile. Reload to see the latest."; offline → "You're offline. Lumina will retry when you're
   back."). Replace the generic strings where a code is known. Keep the specific ones (`lib/signup.ts`, `Composer.tsx` `ERRORS`).

### R2b: addresses, titles, loading, not found, dates

7. **Routes** (`App.tsx` and each page reads and writes its part of the address with `useParams` and `useNavigate`, replace-on-filter, push-on-open):
   - `/inbox`; `/inbox/:box` (`inbox`, `sent`, `drafts`, `starred`, `archive`, `trash` and the other boxes `Inbox.tsx` knows); `/inbox/label/:account/:labelId`;
     `/inbox/:box/t/:thread`; and the account filter as `?account=`.
   - `/calendar/:view/:date` (`view` is `day`, `week`, `month` or `agenda`; `date` is `YYYY-MM-DD`); `/calendar` opens today's week.
   - `/files/:folder?`.
   - Settings is already done.
   - Old addresses still open the same place.
8. **NotFound** (`components/frame/NotFound.tsx`: "This page isn't here", Go to Today, Search):
   - It replaces `path="*"`.
   - An unknown chat id (`/chat/:id` whose `GET` returns 404) shows "This chat doesn't exist or was deleted" with **New chat**. Unknown ids under `/activity/:id`,
     `/live/:id` and `/knowledge/:id` show the same view.
   - `/live` alone keeps its rule and goes to the open task, or to Activity. Activity then shows one status line, "No task is running right now." (B18).
9. **Titles.**
   - `lib/usePageTitle.ts`: `usePageTitle('Usage', 'Settings')` puts the parts into a small context.
   - `tabTitle(signal, needs, parts)` composes "Needs you · Usage · Settings · Lumina".
   - Every route calls it, with values like "<chat title> · Lumina", "Week of Nov 23 · Calendar · Lumina", "Inbox (999+) · Lumina" (using `Count`).
   - A unit test renders every route of `App.tsx` in a `MemoryRouter` and fails on a page left titled just "Lumina".
10. **Skeletons** (`components/ui/Skeleton.tsx`: `rows`, `cards`, `table` presets). Each preset draws the final box sizes at once (`LAYOUT.md` policy 7), with an
    `aria-busy` region and one visually hidden "Loading <what>".
    - Replace the 23 "Loading…" texts. List them with the command above and tick them off in the PR description.
    - `state/data.tsx` gains `chatsLoaded`. `ChatList` shows the rows preset until it is true, and "Your chats will appear here." only after it (B9).
    - The app's first screen (`App.tsx`, `status === 'loading'`) keeps the still globe and the mark instead of the word.
11. **Dates and counts:**
    - `components/ui/DateText.tsx` renders `<time dateTime=… title={full date and time}>` with one formatter in `lib/format.ts`: `formatWhen(value, 'short' | 'day' |
      'time' | 'range' | 'relative')`, using the browser's locale and zone.
    - Replace the 12 ISO slices and the scattered `toLocale*String` calls (13 files).
    - `components/ui/Count.tsx` (and `count(n)` in `format.ts`) adds thousands separators and caps badges at "999+".
12. **One disconnected message** (C7):
    - `disconnectedWords(account)` in `lib/hub.ts` returns "<address> is disconnected. <Provider> ended Lumina's access, so new mail and events stop arriving.
      Everything already here stays."
    - `components/hub/Disconnected.tsx` shows it with the existing `Reconnect` button from `hub/Connect.tsx`. Use it on the account rows (`hub/Accounts.tsx`), above the
      Inbox and Calendar lists, and in Settings > Access.
13. **Expired pictures** (B4):
    - `LiveScreen.tsx`: when the task ended more than 24 hours ago, or the picture fails, draw one line instead of the frame. The line: "The picture from this task was
      deleted after 24 hours, as we do for every task. The steps are below."
    - The same line replaces the `Live.tsx:96` text when there is no picture.
14. **Follow-ups that fit** (B14), in `Chat.tsx`. A small `followUps(content)` in `lib/answer.ts`, tested:
    - "Show as table" when the answer has a list of 3 or more items and no table.
    - "Show as chart" when it has a table with a numeric column.
    - "Compare side by side" when it names two or more options (two or more list items or headings that each start with a name).
    - Otherwise nothing.
    Pressing one fills the composer through `seed` and does not send.
15. **Frame fixes:**
    - **Headings** (B17, D19): titles in the context zone become `aria-labelledby` labels of their `nav` or `section` instead of `h2`/`h3` (for example,
      `Activity.tsx:101` `<h3 className="ci-h">`). The canvas toolbar title is the page's only h1, and headings inside the page go down in order. A unit test walks each
      page's headings.
    - **The 24 px scroll on Chat** (B19): reproduce it with the layout sweep on `/chat/<id>` at 1440×900 and find the box that adds the 24 px. The likely cause is a
      canvas padding added to a `100dvh` child. Fix it in `components/frame/`, not in Chat.
    - **Focus** (D10): `CommandBar` and the Assistant sheet remember `document.activeElement` when they open and return focus to it when they close, including when
      opened from the keyboard. `ui/Sheet` already returns focus for sheets opened from a button.
16. **Built-in integrations** (N8): `pages/Info.tsx` draws the "Built-in integrations" section only when `app.features.connectors` is true. `DESIGN.md` says a place
    whose feature is off has no entry.

## Tests and checks

- Platform: `tests/test_faults.py` and `tests/test_work.py` as above, then the `ci_blocking.txt` suite (about 90 s; command in `CLAUDE.local.md`).
- App:
  - unit tests for `ErrorCard` (each fix id, a disabled Try again with its reason, `owner_told`), `followUps`, `usePageTitle` (every route), `NotFound`, `Skeleton`,
    `DateText`, `Count` and `disconnectedWords`;
  - update `TaskStrip.test.tsx`, `Activity.test.tsx`, `Live.test.tsx` and `Assistant.test.tsx` for the new words;
  - `npx tsc --noEmit && npx vitest run`.
- Layout and visual:
  - Add scenarios: `task-failed-fix`, `task-failed-owner`, `task-done-unconfirmed`, `not-found`, `chat-not-found`, `chat-list-loading`, `inbox-sent`,
    `calendar-month-836` (add the 836 px height to the sweep), `live-expired`.
  - `npm run build`, then `node tests/layout-browser.mjs --full` and `node tests/visual-browser.mjs`.
  - Mail and calendar fixtures: `npm run build && ../platform/.venv/bin/python tests/preview_mail.py`, then `node tests/mail-browser.mjs` and
    `node tests/calendar-browser.mjs`. Start the fixture anew before each.
  - The work fixture: `tests/preview_work.py`, with `PREVIEW_PUSH=0` once.

## Done when (on getlumina.pro)

- A failed task on the test account shows its cause and the fix as the main button. Make it fail with a very small task spending limit: you should see "Change the
  limit". A finished browser cart task without proof reads "Done, not confirmed".
- `/app/nothing` shows the NotFound view. A deleted chat's address says it was deleted. Every tab title names its view.
- Reloading `/app/inbox/sent`, a thread address or `/app/calendar/week/2026-11-23` opens the same place.
- No "Loading…" text is left (`rg` shows 0 outside tests). Settings > Integrations no longer shows the switched-off tiles.
- **Measure (README section 12):** blind retries are a failure followed, within 30 minutes, by another failure with the same reason from the same account. Read the
  `faults` table for the 14 days before and after the release.

## Decisions this phase needs

None. The vocabulary change keeps the `AGENTS.md` rule. `/live` keeps its written behaviour.

## Defaults I will take

- "Deciding the next step" replaces "Waiting for the model" while no tool runs: it is still a fact Lumina holds (a model call is open), in words a customer reads, and it is not the vague "Thinking…" the audit flagged.
- Fix buttons go to existing places until R3 builds Connections. `reconnect` opens Settings > Access, and the alias moves with R3.
- Date formats follow the browser's locale. Times use the account's hub time zone where the Calendar already uses one (`lib/hub.ts` `validZone`).

## Known before starting

- `PlanBlock.tsx:27` relies on the server's words for phases. Check it after the label change.
- `gen/components/agent.tsx:20` has its own `stateWord` for generated agent cards. That is generated UI (`gen/`) and stays outside the vocabulary.
