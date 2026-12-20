"""Owner feature switches (stdlib only, so the dashboard can ship a copy).

One small JSON file records which optional features the owner has turned on,
plus explicit confirmations ("I read the data terms"). A switch is only the
top-level on/off: it can never bypass a gate. Turning a switch ON is refused
until every confirmation is recorded and every required fact is true; turning
OFF is always allowed. Everything fails closed: a missing, unreadable or
malformed file means "off". Facts come from a second file that deployment
tooling writes; an absent fact is false, so nothing becomes available by
accident.
"""
from __future__ import annotations
import json
import os
import tempfile
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class Switch:
    key: str
    title: str
    plain: str                      # what it is, in plain words
    when_on: str                    # what actually changes
    cost_note: str
    risk: str                       # low | high
    confirmations: tuple = ()       # ((id, text), ...) the owner must tick
    needs: tuple = ()               # ((fact_id, text), ...) must be true
    locked: str = ''                # non-empty: cannot be turned on from the UI at all


CATALOG: dict[str, Switch] = {s.key: s for s in (
    Switch('research_optimization', 'Smarter page reading for research (Jev)',
           'Lets a paid TypeSafe model trim the web pages the researcher reads and rank follow-up links.',
           'Fetched public page text is sent to TypeSafe. If anything goes wrong the original page is used unchanged.',
           'Pay-as-you-go, about $0.042 per million input tokens, billed by TypeSafe and separate from your Anthropic caps.',
           'high',
           confirmations=(('data_handling', 'I have read TypeSafe\'s data terms and accept that public page text is sent to them.'),),
           needs=(('typesafe_key_present', 'A TypeSafe key is installed on the server.'),
                  ('research_provenance', 'The part that tells the plugin which pages are public (not built yet).'))),
    Switch('browser_optimization', 'Smarter browser actions (Jev)',
           'Lets a paid TypeSafe model choose the next click or field on pages the browser worker visits.',
           'Page text and element labels are sent to TypeSafe; sensitive buttons (pay, delete, passwords) always still need your normal approval.',
           'Pay-as-you-go, about $0.042 per million input tokens, billed by TypeSafe.',
           'high',
           confirmations=(('data_handling', 'I accept that page text seen by the browser worker is sent to TypeSafe.'),
                          ('transport_review', 'I reviewed how the browser worker reaches TypeSafe (plans/product/phase-12-transport-boundary.md).')),
           needs=(('typesafe_key_present', 'A TypeSafe key is installed on the server.'),
                  ('browser_route_deployed', 'The optimized browser route is deployed and connected (not yet).'))),
    Switch('connectors_linking', 'Let customers connect Gmail, Calendar, Drive and GitHub (read-only)',
           'Shows the Connect buttons to customers. Access is read-only and nothing is ever sent or changed on their accounts.',
           'Customers can start a sign-in with Google or GitHub; their tokens are kept in protected storage.',
           'No direct cost.', 'high',
           confirmations=(('privacy_notice', 'I have a customer-facing notice explaining what is read and how to disconnect.'),),
           needs=(('provider_registered', 'Google and GitHub sign-in apps are registered for this product.'),
                  ('custody_backend', 'Protected storage for sign-in tokens is set up.'))),
    Switch('customer_execution', 'Let customer messages run on the live assistant',
           'Customers\' chat messages are sent to their own isolated assistant, which answers using the live model.',
           'A sent message wakes the customer\'s assistant, runs on the model, and the reply appears in the chat. Each message uses real provider money within the plan caps.',
           'About 1 to 3 cents for a short reply (Haiku); a long task is capped at $5 and each account at $25 a month, paid by you while free access is on.', 'high',
           confirmations=(('execution_cost', 'I accept that customer messages spend real provider money up to the plan caps.'),),
           needs=(('execution_ready', 'The assistant cells, model route and cell bridge are installed and verified on the server.'),)),
    Switch('jev_routing', 'Smart routing: let JEV recommend how each request should run (shadow mode: record only)',
           'JEV (TypeSafe) reads each customer request, recommends the cheapest suitable way to run it, and the recommendation is recorded. In this version nothing is changed: requests still run exactly as before.',
           'The first 2,000 characters of each request (emails, card-like numbers and obvious keys removed) are sent to TypeSafe for classification. Used to measure whether routing would save money.',
           'About $0.00002 per request, paid to TypeSafe by you.', 'high',
           confirmations=(('data_handling', 'I have read TypeSafe\'s data terms and accept that the start of each customer request (with obvious secrets removed) is sent to them.'),),
           needs=(('routing_key_present', 'A TypeSafe key is installed on the server for the app.'),)),
    Switch('browse_tasks', 'Let assistants use a browser for tasks (read-only: stops before any payment)',
           'Gives the assistant Lumina\'s browser as a tool it can call. Goals like "add the cheapest paddle to my cart" or "find a pizza place and fill my order" run in a sandboxed browser: it opens sites, compares, fills carts and forms, and stops at any payment or submit step so the customer takes over. Turning it off also stops browser jobs that are running.',
           'Each browser task changes what the assistant does: it opens real sites in a sandboxed browser (on the server, or inside the customer\'s own cell where that engine is switched on) and stops at any payment step. Cells reach it only through the tool relay.',
           'About 5 to 30 cents of model money per task on the customer\'s key (more when the assistant itself has to drive pages the quick planner cannot), plus a few hundredths of a cent for JEV choices; the server\'s browser stage uses about 1 GB of memory while it runs, and the cell\'s own browser uses memory inside that customer\'s cell.',
           'high',
           confirmations=(('browse_cost', 'I accept that browser tasks spend real model money (about 5 to 30 cents each) within the plan caps, and that sites may block or misbehave.'),),
           needs=(('browse_ready', 'The browse service and browser runner are installed and verified on the server.'),)),
    Switch('jev_display', 'Smart layout for plain answers (Jev)',
           'When the assistant answers in plain text, a paid TypeSafe model chooses how that text is laid out: as it is, as a checklist, with the result first, or as tiles.',
           'Only for replies long and structured enough to be worth it. JEV picks from a fixed list and never changes a word; anything uncertain stays plain. The reply text (obvious secrets removed, at most 1,500 characters) is sent to TypeSafe.',
           'Well under a hundredth of a cent per reply that is asked about (about $0.042 per million input tokens), billed by TypeSafe. Short or unstructured replies are never asked about.',
           'high',
           confirmations=(('data_handling', 'I accept that the text of the assistant\'s plain-text replies (secrets removed) is sent to TypeSafe to choose a layout.'),),
           needs=(('routing_key_present', 'A TypeSafe key is installed on the server for the app.'),)),
    Switch('open_access', 'Free access for every account (no payment needed) until payments are turned on',
           'Every signed-in account can use the service without paying. It ends by itself the moment you turn payments on.',
           'Lumina sets no spending limit: an account spends whatever its tasks cost unless that customer chose a limit in Settings > Usage, or you stored a default for everyone (manage.py spend_limits). You pay that provider cost, not the customer. Turning payments on pauses everyone who has not subscribed.',
           'Unbounded provider cost, paid by you, unless a spending limit is set. Accounts are still invitation-only, so this is bounded only by how many you invite and how much they use.', 'high',
           confirmations=(('cost_accepted', 'I accept paying the provider costs of every account while free access is on, with no limit unless one is set.'),)),
    Switch('open_signups', 'Let people create an account (you approve each one)',
           'Shows "Create account" on the sign-in page. A person enters an email and a password, confirms the email, then waits. Nothing works for them until you approve them in the Customers page.',
           'Anyone can submit a sign-up. They cannot use the service, see anything or cost anything until you approve. Turn it off to stop new sign-ups; existing customers are not affected.',
           'No cost until you approve someone. Each approved customer then spends what their tasks cost (no limit unless one is set) while free access is on.', 'low',
           confirmations=(('approval_only', 'I understand new people can only sign up and wait, and I approve each one myself.'),),
           needs=(('mail_ready', 'Account email (SMTP) is set up and the mail worker is running.'),)),
    Switch('billing_checkout', 'Require payment: let customers subscribe and pay (Stripe test mode)',
           'Shows the Subscribe and Manage billing buttons. Cards are entered only on Stripe\'s own pages.',
           'Payment becomes required: free access ends for everyone who has not subscribed, and customers can start a test-mode subscription. Paid access starts only after Stripe confirms it by webhook.',
           'Stripe fees apply to real payments only (about 2.9% + $0.30 plus 0.7% for Billing); test mode charges nothing.', 'high',
           confirmations=(('test_mode_only', 'I understand this uses Stripe TEST keys only and no real card is charged.'),
                          ('pauses_free_users', 'I understand accounts without a paid plan are paused as soon as this is on.')),
           needs=(('stripe_test_keys_present', 'A Stripe test secret key is installed on the server.'),
                  ('stripe_price_configured', 'The $79 monthly test price exists in Stripe and its ID is configured.'),
                  ('webhook_secret_present', 'The webhook signing secret is installed on the server.'),
                  ('webhook_endpoint_registered', 'The webhook endpoint is registered in Stripe and sends the events listed in the runbook.'))),
    Switch('browser_press_approval', 'Let a customer allow the browser to press a button that changes something',
           'When the browser reaches a button that removes, sends, submits or confirms something, it asks the customer whether to press it, instead of ending the task there.',
           'With the customer\'s yes that one button is pressed and the task goes on. Buttons that pay, buy, order, book or subscribe are never asked about and never pressed. '
           'With this off, every such button ends the task and hands the page to the customer, as before.',
           'No direct cost.', 'high',
           confirmations=(('customer_presses', 'I understand that, with a customer\'s yes, the browser presses a button that can change something for them on a website (remove, send, submit, confirm).'),)),
    Switch('ask_in_place', 'The assistant waits for the customer\'s answer inside the task',
           'When the assistant asks the customer a question, the task waits where it is (for up to 10 minutes) instead of ending its turn, and carries on with the answer.',
           'The question is shown on the task with its options, a box for another answer and a skip. Answered in time, the same run carries on with the answer; not answered, '
           'the question stays open and the task carries on when it is answered, as before. Scheduled runs never wait. With this off, every question ends the turn, as before.',
           'No direct cost. A waiting task keeps its workspace awake, but gives up its running slot.', 'low',
           confirmations=(('waits_in_place', 'I understand that a task waiting for the customer\'s answer keeps their workspace awake for up to 10 minutes.'),)),
    Switch('approve_in_place', 'The assistant waits for the customer\'s permission inside the task',
           'When the assistant prepares a change (an email to send, a calendar change, a change in a connected service) or a connected app\'s call needs the customer\'s '
           'permission, the task waits where it is (for up to 10 minutes) instead of ending its turn, and carries on once they decide.',
           'The approval card is shown on the task as today. Decided in time, Lumina makes the change and the same run carries on with what happened; not decided, the '
           'approval stays open and the task carries on when it is decided, as before. Nothing is ever sent without the customer\'s approval. Scheduled runs never wait. '
           'With this off, every approval ends the turn, as before.',
           'No direct cost. A waiting task keeps its workspace awake, but gives up its running slot.', 'low',
           confirmations=(('waits_in_place', 'I understand that a task waiting for the customer\'s permission keeps their workspace awake for up to 10 minutes.'),)),
    Switch('credentialed_browsing', 'Let the browser worker use saved logins',
           'Lets a customer give the browser worker a website login it can reuse.',
           'Logins are kept in protected storage and used only on the sites the customer allows.',
           'No direct cost.', 'high',
           needs=(('custody_backend', 'Protected storage for logins is set up.'),
                  ('login_flow', 'The secure login screen is built (not yet).'))),
    Switch('customer_boards', 'Connect project boards',
           'Read selected Asana projects and GitHub Issues repositories.',
           'Task changes can notify the people on a board. Write access is separate.',
           'Reading a board does not use the model.', 'high',
           confirmations=(('policy_published', 'The privacy policy covers the board services.'),),
           needs=(('connector_custody_ready', 'Protected token storage is configured.'),)),
    Switch('customer_notifications', 'Deliver reminders and notifications',
           'Customers can choose when to receive updates in Lumina or by email.',
           'Notification email includes a short subject and links. No item body is included.',
           'Email delivery may incur provider charges.', 'high',
           confirmations=(('policy_published', 'The policy describing notification email and retention is published.'),
                          ('mail_ready', 'The mail timer is running and the rollout list is configured.'))),
    Switch('customer_schedules', 'Let customers schedule recurring tasks',
           'Customer tasks that run on a timetable.', 'Tasks start without the customer being present.',
           'Uses the customer\'s task budget each run.', 'high',
           locked='Locked until the safety checks for unattended work have been run (Phase 15).'),
    Switch('connector_writes', 'Let assistants prepare changes in connected services (each one needs the customer\'s approval)',
           'The assistant can prepare a change in a service the customer connected: the customer is shown exactly what will be sent and approves it, or it does not happen. Changes can be undone where the service allows it.',
           'Nothing is ever sent without an approval of the exact content, unless the customer chose to allow one kind of change without asking. Each change is sent once and checked afterwards.',
           'No direct cost. The preparing and the follow-up turn use the customer\'s normal task budget.', 'high',
           confirmations=(('writes_reviewed', 'I understand assistants will be able to change things in services customers connect, after each customer\'s approval.'),),
           needs=(('connector_custody_ready', 'The connector key file is installed on the server (protected storage for the services\' tokens).'),)),
    Switch('customer_uploads', 'Let customers upload their own files',
           'Customers can upload documents, spreadsheets, slides, PDFs, pictures and text files (up to 10 MB each) and organize them in folders with the files their assistant made.',
           'Every file is checked before it is kept: macros, embedded programs, scripts in PDFs, archives and password-protected files are refused. The check looks at structure; it is not an antivirus engine.',
           'Disk space: up to 2 GB per account.', 'high',
           confirmations=(('scan_understood', 'I understand uploads are checked for dangerous structure, not scanned against a list of known malware.'),
                          ('policy_published', 'The privacy policy that covers uploaded files is published.')),
           needs=(('uploads_host_ready', 'File storage is set up on the server and uploads are enabled in its configuration (AGENTAI_UPLOADS_ENABLED=1).'),)),
    Switch('mail_calendar_dashboard', 'Show the Mail and Calendar pages: one inbox and one calendar for every account a customer connects',
           'Customers get an Inbox page and a Calendar page showing the mail and calendars of the accounts they connected, with the assistant beside them. Read-only: nothing is sent, changed or marked as read in their mail or calendar.',
           'Lumina keeps a copy on this server of what the customer chose: who, subject and a short preview of ALL the mail in what they chose, the full text of messages that were opened, and every past calendar event and up to two years ahead. Removing an account deletes its copy.',
           'No model cost by itself. Disk space for the copy, and calls to the mail and calendar services in the background.', 'high',
           confirmations=(('copy_understood', 'I understand Lumina will keep a copy of customers\' mail headers, opened messages and calendar events on this server.'),
                          ('policy_published', 'The privacy policy that describes this copy, where it comes from and how long it is kept is published.')),
           needs=(('connector_custody_ready', 'The connector key file is installed on the server (protected storage for the services\' tokens).'),
                  ('hub_sync_timer', 'The mail and calendar sync timer is installed and running on the server.'))),
    Switch('mail_calendar_writes', 'Let customers manage their mail and calendars from Lumina: send, organize and change events, each change approved',
           'In the Inbox and Calendar, customers can send and reply, organize mail (archive, labels, read, star, bin) and create, change, cancel or answer events in the accounts '
           'they connected; their assistant can prepare the same changes. Each kind of change asks the customer for that permission at the provider the first time it is used.',
           'Changes reach the customer\'s real mailbox and calendar. A change the assistant prepared happens only after the customer approves exactly it; the customer\'s own press '
           'is their approval. Each change is sent at most once and checked afterwards; organizing and calendar changes can be undone, a sent message cannot be unsent '
           '(a correction can be sent). At most 50 recipients a message and 30 messages an hour per account.',
           'No direct cost. Preparing a change uses the customer\'s normal task budget.', 'high',
           confirmations=(('writes_understood', 'I understand customers\' real mail and calendars will be changed when they do it themselves or approve what their assistant prepared.'),
                          ('policy_published', 'The privacy policy that describes sending and changing on a customer\'s behalf, and the receipts kept, is published.')),
           needs=(('connector_custody_ready', 'The connector key file is installed on the server (protected storage for the services\' tokens).'),
                  ('hub_sync_timer', 'The mail and calendar sync service is installed and running on the server.'))),
    Switch('customer_knowledge', 'Let assistants search, read and cite customers\' own documents',
           'Every file a customer uploads, every file they add from Files and every attachment they open is read into a private knowledge index: the assistant can search it, '
           'read it section by section, compare two versions, check its claims against the text and cite the page. Customers see every source on the Sources page and can remove any.',
           'Documents are read on this server (in a sealed reader with no network) and their passages and search vectors are kept in a database on this server, per customer. '
           'Pages that have no text (a scan, a photo) and pictures that may be charts are sent to the model provider to be read. Removing a source removes its passages at once.',
           'Model cost for pages with no text, paid by Lumina (about one to three cents a page), and disk space for the index on this server.', 'high',
           confirmations=(('vision_understood', 'I understand pages with no text and pictures are sent to the model provider to be read, at Lumina\'s cost.'),
                          ('policy_published', 'The privacy policy that describes the knowledge index, the parsed text and the model provider reading pictures is published.')),
           needs=(('knowledge_index_installed', 'The knowledge database and the embedding server are installed and running on this server (deploy/knowledge/install.sh).'),
                  ('render_service_running', 'The render service with reader image 2 is installed and running (deploy/RENDERER.md).'),
                  ('knowledge_worker_running', 'The knowledge worker service is installed and running.'))),
    Switch('synthetic_connector', 'Test only: a fake connected service for proving the action pipeline',
           'Adds a fake service ("Synthetic") that can be connected in Settings. It lives inside Lumina and reaches nothing outside.',
           'Used to prove previews, approvals, undo and workflows on the live system with a test account. It holds only what a test puts in it. Leave it off for customers.',
           'No cost.', 'low',
           confirmations=(('test_only', 'I understand this is a test service and I will turn it off again after the proof.'),)),
    Switch('account_self_service', 'Let customers export their data, delete it and close their account themselves',
           'Shows "Export my data", "Delete this chat" and "Close my account" in Settings. Closing an account stops its work, ends its connections, cancels its subscription, waits seven days (the customer can cancel) and then deletes everything, with a report.',
           'Deleting cannot be taken back once the seven days have passed. The security record of the deletion, the amounts charged and backups (up to 30 days) remain, and the customer is told so.',
           'No direct cost. An export uses disk space for seven days.', 'high',
           confirmations=(('deletion_reviewed', 'I understand a customer who closes their account loses their data for good after seven days.'),
                          ('policy_published', 'The privacy policy that describes export, deletion and the retention times is published.')),
           needs=(('data_jobs_timer', 'The account-jobs timer and the retention timer are installed and running on the server.'),)),
    Switch('claude_code_for_customers', 'Let customer agents use Claude Code for coding',
           'Coding and review agents powered by Claude Code (Sonnet 5.5).', 'Runs code in the customer\'s own workspace.',
           'Uses the customer\'s task budget; not yet metered.', 'high',
           locked='Locked until each customer has an isolated workspace and a metered key (Phase 4 and NATIVE-02).'),
)}


class SwitchError(Exception):
    def __init__(self, reasons):
        super().__init__('; '.join(reasons))
        self.reasons = list(reasons)


def _read_json(path, default):
    try:
        with open(path) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else default
    except (OSError, ValueError, TypeError):
        return default


def load_facts(path) -> dict:
    data = _read_json(path, {}) if path else {}
    return {k: v is True for k, v in data.items() if isinstance(k, str)}


class SwitchStore:
    def __init__(self, path, *, facts_path=None, clock=time.time, catalog=None):
        self.path, self.facts_path, self.clock = path, facts_path, clock
        self.catalog = catalog or CATALOG

    # ---- reading (fail closed) ----

    def _state(self) -> dict:
        data = _read_json(self.path, {}) if self.path else {}
        return data.get('switches', {}) if isinstance(data.get('switches'), dict) else {}

    def facts(self) -> dict:
        return load_facts(self.facts_path)

    def is_on(self, key: str) -> bool:
        """The only question product code asks. True only if recorded on AND still allowed."""
        if key not in self.catalog:
            return False
        entry = self._state().get(key)
        if not isinstance(entry, dict) or entry.get('on') is not True:
            return False
        return not self.blockers(key, entry=entry)

    def blockers(self, key: str, *, entry=None, facts=None) -> list[str]:
        sw = self.catalog[key]
        if sw.locked:
            return [sw.locked]
        entry = entry if entry is not None else self._state().get(key, {})
        facts = facts if facts is not None else self.facts()
        confirmed = entry.get('confirmations', {}) if isinstance(entry, dict) else {}
        reasons = [text for fid, text in sw.needs if facts.get(fid) is not True]
        reasons += ['Confirm: ' + text for cid, text in sw.confirmations if not (isinstance(confirmed, dict) and confirmed.get(cid))]
        return reasons

    def describe(self, key: str) -> dict:
        sw = self.catalog[key]
        entry = self._state().get(key, {})
        entry = entry if isinstance(entry, dict) else {}
        blockers = self.blockers(key, entry=entry)
        recorded_on = entry.get('on') is True
        return {'key': key, 'title': sw.title, 'plain': sw.plain, 'when_on': sw.when_on, 'cost_note': sw.cost_note,
                'risk': sw.risk, 'locked': sw.locked, 'recorded_on': recorded_on,
                # "on" in effect only when recorded on and nothing blocks it
                'effective_on': recorded_on and not blockers,
                'status': 'locked' if sw.locked else ('on' if recorded_on and not blockers else
                                                      ('on_but_blocked' if recorded_on else 'off')),
                'blockers': blockers, 'changed_at': entry.get('changed_at'), 'changed_by': entry.get('changed_by'),
                'confirmations': [{'id': cid, 'text': text, 'at': (entry.get('confirmations') or {}).get(cid)}
                                  for cid, text in sw.confirmations],
                'can_turn_on': not blockers}

    # ---- writing ----

    def _write(self, switches: dict) -> None:
        if not self.path:
            raise SwitchError(['no switch file is configured'])
        directory = os.path.dirname(self.path) or '.'
        tmp = None
        try:
            os.makedirs(directory, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=directory, prefix='.switches-')
            with os.fdopen(fd, 'w') as f:
                json.dump({'version': 1, 'switches': switches}, f, indent=1, sort_keys=True)
                f.flush()
                os.fsync(f.fileno())
            os.chmod(tmp, 0o644)       # states only; no secrets live in this file
            os.replace(tmp, self.path)
        except OSError as exc:
            if tmp:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
            raise SwitchError([f'could not save ({type(exc).__name__})']) from None

    def confirm(self, key: str, confirmation_id: str, by: str) -> None:
        sw = self.catalog.get(key)
        if not sw or sw.locked or confirmation_id not in dict(sw.confirmations):
            raise SwitchError(['unknown confirmation'])
        state = self._state()
        entry = dict(state.get(key, {}))
        confirmations = dict(entry.get('confirmations', {}))
        confirmations[confirmation_id] = {'at': int(self.clock()), 'by': str(by)[:60]}
        entry['confirmations'] = confirmations
        state[key] = entry
        self._write(state)

    def set(self, key: str, on: bool, by: str) -> dict:
        """Turn a switch on or off. ON needs every confirmation and fact; OFF always works.
        Returns the read-back description; raises SwitchError on refusal or a readback mismatch."""
        if key not in self.catalog:
            raise SwitchError(['unknown switch'])
        if on:
            reasons = self.blockers(key)
            if reasons:
                raise SwitchError(reasons)
        state = self._state()
        entry = dict(state.get(key, {}))
        entry.update({'on': bool(on), 'changed_at': int(self.clock()), 'changed_by': str(by)[:60]})
        state[key] = entry
        self._write(state)
        after = self.describe(key)
        if after['recorded_on'] != bool(on):
            raise SwitchError(['readback mismatch — change not confirmed'])
        return after

    def all(self) -> list[dict]:
        return [self.describe(k) for k in self.catalog]


def kill_switches(store: SwitchStore):
    """Adapter for OptimizationGate: re-read on every call."""
    return lambda: {'browser': store.is_on('browser_optimization'), 'research': store.is_on('research_optimization')}
