# Experience remodel R5: mail, calendar, files and sources

**Status (2026-11-29): READY, NOT STARTED.** The plan is `README.md` (W7, section 7 "Files and Sources", section 5 "Sources"). Findings: C1, C2, C4, C5, C6, C8–C20
and C22. C3 and C7 are done in R2, and C21 is in R6. Decisions 1 and 6.

Size: M, two pull requests:
- **R5a** is mail and the calendar.
- **R5b** is files, Sources and Follow-ups.

R5 needs R2 (routes, `DateText`, `Count`, the disconnected message) and R4's ApprovalCard, for changes that wait.

## Starting point (checked 2026-11-29 on `2b91dd2`)

**The Inbox** (`pages/Inbox.tsx`, 480 lines; `components/hub/`; `styles/mail.css`):
- The organize operations already exist (`OP_WORDS`, line 52: archive, inbox, star, unstar, read, unread…). They are drawn only for an account that has the change
  permission.
- Where the permission is missing, `hub/AllowChanges.tsx` explains it and asks at the provider.
- A read-only account gets the line "These accounts are read only here. You can ask your assistant about them." (`Inbox.tsx:408`, C1).

**`DESIGN.md` "Mail"** (line 124) says: *"What an account may not do is not drawn disabled: it is not drawn, and where a permission would make it possible that is
offered once, where it would be used (`AllowChanges`)."* Decision 1 changes that rule.

**Mail settings:**
- `hub_settings.mail_json` (migration `0054`), with the defaults in `agentai_platform/mail_limits.py:11`: `MAIL_DEFAULTS = {'undo_send_seconds': 10,
  'mark_read_on_open': False}`.
- `hub.py:188-200` validates changes. An account without a stored value gets the code default. So changing the default would also change it for existing accounts
  unless their value is written down first (decision 6).

**Writes are on live** (`mail_calendar_writes`), each change approved.

**The Calendar** (`pages/CalendarPage.tsx`, 578 lines; `styles/hub.css`):
- "+N more" is a `Menu` button (`HubMore`, lines 77–82) whose grid room is computed at line 428. C4 appears at a viewport height of 836.
- The details panel and its "Event options" (width choices) are C5. The time formats are C6. The sidebar duplicates entries (C15). Contrast and today's
  announcement are C16. The first scroll lands mid-event (C17).

**Files** (`pages/Files.tsx`, 223 lines; `components/files/`):
- Sorting (`newest`, `oldest`, `name`, `size`, `kind`, lines 22–24), with ISO dates (C12, `DateText` from R2).
- Delete is always in view. A spreadsheet's preview fails silently (C11). Files sit in a folder the Folders column does not list (C13).

**Knowledge** (`pages/Knowledge.tsx`, 132 lines; `pages/DocumentView.tsx`):
- "the Sources" and "the Commitments" on one page (line 81), with commitments from `GET/POST /v1/commitments`.
- The routes are `knowledge` and `knowledge/:sourceId` (C14).

**Fixtures:** `tests/preview_mail.py` (stand-in mail services and a dense week of events), `tests/mail-browser.mjs` and `tests/calendar-browser.mjs`.

## Work

### R5a: mail and calendar

1. **Mail actions are always drawn** (decision 1):
   - The open thread's toolbar: Archive, Delete, Mark unread, Star, Move.
   - Row hover and focus actions, with the keys already in `lib/shortcuts.ts`.
   - The select-all box, and an action bar for a selection: "3 selected · Archive · Delete · Mark read · Move · ✕".
   - **First use without the permission** opens a dialog (`ui/Sheet`, the content of `AllowChanges` made into a dialog):
     - "Let Lumina organize <address>?"
     - "To archive, label, star or delete mail from here, Google needs to give Lumina permission to change this mailbox. Every change can be undone."
     - **Continue to Google** / Not now.
     After the grant the customer comes back to the same thread, and the action they pressed is applied once.
   - Remove the read-only line (`Inbox.tsx:408`) and the paragraph above Reply.
   - **Update `DESIGN.md` "Mail" in the same PR:** "Every standard action is drawn. Using one that the account has not allowed opens the permission dialog once; Not now
     leaves the mail as it was."
   - Actions are optimistic with Undo (the Mail page's existing undo notice; R6 moves it to the shared Toast).
2. **The list:**
   - Strip invisible preview padding (C2). The server builds previews (`hub_html.py` or the sync's snippet): strip zero-width and padding characters (U+034F, U+200B–U+200D,
     U+FEFF, runs of `&nbsp;`) there, with a test in `tests/test_hub*.py`.
   - Only the person's own labels, with `Count` (C8). Hide the provider's system labels that already have a mailbox, and use the provider's display names.
   - An account marker (C9, hypothesis): test it before building. Build the marker (the account's short name from `DESIGN.md`'s rule, or a colour chip) behind a URL
     flag, show both versions to 3–5 people, and keep the one they read faster. The full address stays as the title.
   - The full date on hover (`DateText`), and a short accessible name per row: "<sender>, <subject>, <date>, unread" (C18).
   - Empty views say why: "No mail in <address>'s Inbox. Last checked 12 min ago." with **[Show all accounts]** when filtered (C10). The check time comes from the hub
     overview's sync times.
   - **Archive shows 3 conversations** (C22, hypothesis): first compare what the server returns for the archive box with what the provider holds (the mail fixture, then
     one read on the test account). If the server limits it on purpose (for example, sync only keeps recent mail), the view says so: "Lumina keeps the last <n> days
     of archived mail. Older mail is searched at Google." That is the existing `search-older` route.
3. **Ask Lumina in the thread:**
   - A button in the thread toolbar opens the Assistant panel scoped to this thread. `useSelection` already sends the thread. It offers Summarize, Draft a reply and
     Add to calendar (C20).
   - The empty reading pane adds "Or ask Lumina: 'What needs a reply today?'", which opens the panel seeded with it.
4. **Mark read when opened** (decision 6):
   - Migration `0057`: for every existing account, write `mark_read_on_open: false` into `hub_settings.mail_json` where the key is absent. Insert the row for accounts
     that have none, so their behaviour does not change.
   - Then `MAIL_DEFAULTS['mark_read_on_open'] = True`, so new accounts match Gmail.
   - Test it: an existing account keeps false, a new account gets true, and an explicit choice wins.
   - Back up the database before applying the migration (deploy checklist). This release cannot be rolled back past `0057` without a restore (memory: deploy rollback
     defect).
5. **Calendar** (`CalendarPage.tsx`, `styles/hub.css`):
   - "+N more" sits inside its own cell, never over the next week (C4). Its accessible name includes the day ("3 more on Tuesday, Nov 25"). Add viewport height 836 to
     the calendar sweep.
   - The details panel is at most 360 px and overlays the grid, so the week keeps seven days. "Event options" → "Panel width" becomes a plain "Panel size" with two
     choices, or goes (C5).
   - One time format through `formatWhen(…, 'range')`. A zero-length or same-start-and-end event shows one time ("2:00 PM"), and a due time is shown once (C6).
   - One account tree in the sidebar, with a parent checkbox per account (C15).
   - Contrast of at least 4.5:1 on day labels, `aria-current="date"` on today, and labels of at least 12 px (C16).
   - The first scroll is snapped to the full hour before the first event, or 8 AM (C17).

### R5b: files, Sources, Follow-ups

6. **Files** (`Files.tsx`, `components/files/`):
   - One line per file: Name, Kind, Size, Modified ("Nov 15", via `DateText`), Source ("Assistant" / "You").
   - Preview and Download on hover and focus. Rename, Versions and Delete under **More** (`ui/Menu`). Delete is optimistic with Undo (R6's Toast; the Mail notice
     until then).
   - A failed preview says "No preview for this spreadsheet. Download it to open in Excel, Numbers or Sheets." Use the kind's own word.
   - Every folder that holds files is listed (C13). The assistant's output folder is named **From your assistant** (a display name; the stored folder is unchanged).
   - Grid view: show thumbnails where previews exist, else remove the grid (C11–C13). Check how many file kinds have previews before choosing.
7. **Sources:**
   - Knowledge becomes **Sources**. The routes are `/files/sources` (the list) and `/sources/:id` (a document), and `/knowledge` and `/knowledge/:id` redirect.
   - A "Files | Sources" switch at the top of both pages (a `seg` control).
   - Fix the plurals and the zero-passage words: "1 passage", "No passages yet: this file is still being read." (C14).
   - The rail's Files entry keeps `also: ['/knowledge', '/sources']` (`Nav.tsx:24`).
8. **Follow-ups on Today:** the commitments card moves from Knowledge to Today as **Follow-ups**, with the same `GET/POST /v1/commitments` calls and the same states.
   Knowledge loses that half.

## Tests and checks

- Platform: migration `0057` and the defaults, preview stripping, and the C22 archive query (a test that pins what the archive box returns). Then the `ci_blocking.txt`
  suite and `manage.py test accounts`.
- App:
  - unit tests for the permission dialog (first use opens it, Not now changes nothing, after the grant the action runs once), the action bar, the empty-view words, the
    calendar range formatter (same start and end, all day, across midnight), `aria-current`, the Files More menu, the preview failure words, the Sources redirects and
    Follow-ups on Today;
  - update `Inbox.test.tsx`, `CalendarPage.test.tsx`, `Files.test.tsx` and `Knowledge.test.tsx`.
- Real browser:
  - The mail and calendar fixtures, each started anew: `npm run build && ../platform/.venv/bin/python tests/preview_mail.py`, then `node tests/mail-browser.mjs` and
    `node tests/calendar-browser.mjs`.
  - Layout scenarios: `inbox-selection-bar`, `inbox-permission-dialog`, `inbox-empty-filtered`, `calendar-month-836`, `calendar-panel-open`, `files-list`,
    `files-more-menu`, `sources`, `today-follow-ups`.
  - Visual baselines for the Inbox with a selection and the month view at 836.

## Done when (on getlumina.pro, on the test account; never screenshots of the owner's mail in the repository)

- From a read-only Google account: pressing Archive opens the dialog. Continue to Google grants the permission, and the thread is archived once. Undo puts it back.
- The month view at 1440×836 shows no "+N more" over another week. Opening an event keeps seven days.
- A new test account opens a message and it is marked read at Google. An existing account's setting is unchanged.
- Files lists every folder. A spreadsheet's preview gives the download sentence. `/knowledge` lands on Sources.
- **Measure (README section 12):** organize actions a week per active mail account, and the share of accounts granting changes after the dialog. Both come from
  receipts and grants.

## Decisions this phase needs (README section 11)

- **1. Mail draws its standard actions and asks for the permission on first use.** This changes `DESIGN.md` "Mail". Recommended: yes (the owner's 2026-11-22 goal
  that the Inbox behave like Gmail).
- **6. Mark mail read when opened**, on by default for new accounts. Existing accounts keep their setting. Recommended: yes.

## Defaults I will take

- The account marker ships only if the comparison favours it. Otherwise rows keep the address.
- "From your assistant" is a display name only. The folder's stored name and id are unchanged.

## Known before starting

- Microsoft accounts: the permission dialog names the provider ("Microsoft needs to give Lumina permission…"). Microsoft connect was fixed but is untried with a real
  account (memory: Phase 6 state). Check the dialog's words against the Microsoft scopes, and do not claim it works there until a real account has used it.
