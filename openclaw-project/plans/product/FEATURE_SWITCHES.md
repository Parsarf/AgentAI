# Feature switches — turning optional features on and off without code

Open the private ops dashboard (`python3 openclaw-project/bin/open-ops-dashboard.py`), sign in, and choose
**Feature switches**. Each feature is a card in plain English: what it is, what changes when it is on, what it costs,
whether it can be turned on yet, and why not.

## How a switch behaves

- **Turning OFF always works**, immediately, and is read back and written to the audit log.
- **Turning ON works only when** every confirmation is ticked (for example "I read TypeSafe's data terms") and every
  setup step it depends on is really finished. If something is missing the card says exactly what, in words.
- A switch never overrides a safety check. It is the outermost layer: the per-account approvals, budget reservations,
  read-only limits and the isolation boundary still apply underneath.
- **Locked** switches (customer schedules, Claude Code for customers) cannot be turned on here at all until the safety
  proof they depend on exists. Nothing in the UI can unlock them.
- Everything fails closed: if the switch file is missing or unreadable, the feature is off.

## The switches today

Read from the server on 2026-11-20 (release `3bc1f30`): **on** are `customer_execution`, `browse_tasks`, `open_access`, `mail_calendar_dashboard`, `customer_uploads`,
`customer_knowledge` and `mail_calendar_writes`; every other switch is off (`customer_schedules` has no entry: off, and locked in `switches.py`). (The state file also
holds an old `jev_services` entry that is no longer a switch; it is ignored.)

| Switch | Today | What has to happen first |
|---|---|---|
| Smarter page reading for research (Jev) | OFF, blocked | confirm the data terms; the component that identifies public pages must be built; a TypeSafe key must exist |
| Smarter browser actions (Jev) | OFF, blocked | confirm data terms and transport review; the optimized browser route must be deployed |
| Customers connect Gmail/Calendar/Drive/GitHub | OFF, blocked | sign-in apps registered; protected token storage; customer notice confirmed |
| Browser saved logins | OFF, blocked | protected storage; secure login screen |
| A customer may allow the browser to press a button that changes something (`browser_press_approval`, new 2026-11-21) | OFF | the owner's decision and one confirmation. Off: a button that removes, sends, submits or confirms ends the task in a hand-off, as before. On: the customer is asked about that one button and it is pressed with their yes. Buttons that pay, buy, order, book or subscribe are never asked about and never pressed, whatever this says |
| The assistant waits for the customer's answer inside the task (`ask_in_place`, new 2026-11-25, reliability plan Part 6) | OFF | the owner's decision and one confirmation (a waiting task keeps its workspace awake for up to 10 minutes) | Off: a question ends the assistant's turn and the task carries on as a new turn when it is answered, as before. On: the task waits up to 10 minutes for the answer, without holding a running slot, and the same run carries on with it; not answered in time, it falls back to the old way. Scheduled runs never wait |
| The assistant waits for the customer's permission inside the task (`approve_in_place`, new 2026-11-25, reliability plan Part 6) | OFF | the owner's decision and one confirmation (a waiting task keeps its workspace awake for up to 10 minutes) | Off: an approval (an email to send, a calendar change, a change in a connected service, a connected app's call) ends the assistant's turn and the task carries on as a new turn when it is decided, as before. On: the task waits up to 10 minutes for the decision, without holding a running slot; Lumina makes the approved change and the same run carries on with what happened. Nothing is sent without approval either way. Scheduled runs never wait |
| Customer schedules | LOCKED | Phase 15 safety checks |
| Claude Code for customers | LOCKED | isolated workspaces and a metered key |
| Assistants prepare changes in connected services (`connector_writes`) | OFF, blocked | the connector key file installed on the server (`connector_custody_ready`); you confirm that assistants may change things in connected services after each customer's approval |
| Test only: a fake connected service (`synthetic_connector`) | OFF | nothing. Turn it on only to run the live proof (`deploy/phase23_live.py`) with a test account, then off again |
| Customers export their data, delete it and close their account themselves (`account_self_service`) | OFF, blocked | the account-jobs timer and the retention timer installed and running (`data_jobs_timer`); the privacy policy that describes it published; you confirm that a closed account is gone for good after seven days |
| Customers upload their own files: documents, spreadsheets, slides, PDFs, pictures, text (`customer_uploads`) | **ON** since 2026-11-19, for every account | done: `AGENTAI_UPLOADS_ENABLED=1` and storage (`uploads_host_ready`), both confirmations (`scan_understood`, `policy_published`; the policy describing uploads was published that day), recorded on the owner's word | Every file passes the content scan before it is kept; macros, embedded programs, scripts in PDFs, archives and password-protected files are refused |
| The Mail and Calendar pages: one inbox and one calendar for every account a customer connects, read-only (`mail_calendar_dashboard`) | **ON** since 2026-11-16, for every account | done: the connector key file, the sync service, both confirmations; the policy describing the copy was **published on 2026-11-19** (`policy_published` recorded again that day) | Google is the only provider (read only). Gmail read access is a restricted scope: Google's verification before a public launch |
| Assistants search, read and cite customers' own documents (`customer_knowledge`) | **ON** since 2026-11-19, for every account | done: the knowledge database and embedding server (`knowledge_index_installed`), the render service with reader image 2 (`render_service_running`), the knowledge worker (`knowledge_worker_running`); both confirmations (`vision_understood`, `policy_published`) on the owner's word; live proof `deploy/phase45_live.py` passed every gate | Pages with no text are read by the model provider at Lumina's cost (about one to three cents a page) |
| Project boards (`customer_boards`) | **OFF** | Custody, privacy confirmation and per-account `AGENTAI_BOARDS_FILE`. Writes additionally require `connector_writes` and a board write grant. |
| Notification preferences, reminders, in-app updates and opt-in email (`customer_notifications`) | **OFF** | Also requires the account in `AGENTAI_NOTIFICATIONS_FILE` under `customer_notifications`. Disable to suspend delivery. |
| Customers manage their mail and calendars from Lumina: send, organize, change events, each change approved (`mail_calendar_writes`) | **ON for every account** (2026-11-20, owner): calendar changes and series, sending, organizing; Google proven live (`deploy/phase6_live.py`); Microsoft's kinds stay in `proving` until its live run | the connector key file and the sync service (both done); two confirmations: that customers' real mail and calendars are changed when they or their approved assistant ask, and that the policy describing sending and changing is published (not yet written) | Each kind of change asks the customer for that permission at the provider on first use. At most 50 recipients a message, 30 messages an hour per account. The owner chose: on for every account once each kind passes its live write cycle |

"Blocked" cards show a **Before it can be turned on** list. When setup work finishes, the deployment tooling marks the
matching fact true in `feature-switches/facts.json`; the owner never edits that file by hand.

## Where it lives

- Code: `platform/agentai_platform/switches.py` (one file, standard library only; the dashboard ships a copy).
- State: `/opt/openclaw-production/feature-switches/switches.json` (on/off, who, when, confirmations — no secrets) and
  `facts.json` (set by deployment tooling).
- The customer app reads the same file through `AGENTAI_SWITCHES_FILE` (and `AGENTAI_SWITCH_FACTS_FILE`) with read-only
  access. Unset means everything off.
- The research plugin keeps its own `jev-research/config.json`; the switch writes it and reads it back, and the page flags
  any disagreement ("plugin file says ON but the switch is OFF") with a one-click **Turn it off everywhere**.

## Installing this update (one command, backs up first)

`python3 openclaw-project/bin/update-ops-dashboard.py` shows the plan; add `--apply` to run it. It backs up the dashboard,
copies two files, creates the switches folder with empty facts, restarts only the dashboard and checks the sign-in page.
Rollback is printed if any step fails.

## Not covered yet (needs a follow-up, not code changes by you)

- Per-customer approvals for the optimization tracks (data-handling, transport review, account reference) are still
  recorded by an operator tool, not this page, because the customer database is separate from the dashboard.
- Telegram, schedules for the owner, and native OpenClaw settings (sandbox browser) keep their existing controls.
