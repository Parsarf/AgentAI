# Experience remodel R4: composer, chat and records

**Status (2026-11-29): READY, NOT STARTED.** The plan is `README.md` (W4, W6, and "Approving an action" in section 3). Findings: B2 (the record part), B3, B5, B6,
B7, B8, B12, B15, N5, N6. Decisions 7 and 12.

Size: M, two pull requests:
- **R4a** is the ApprovalCard everywhere, approvals out of Settings, and the in-place switches.
- **R4b** is the composer, the chat list, the task record, Activity, and answers with citations.

R4 needs R2 (ErrorCard, vocabulary, `DateText`) and R3 (the "+" list, Connections, where the old wait cards were left).

## Starting point (checked 2026-11-29 on `2b91dd2`)

**Composer** (`lumina/src/components/Composer.tsx`, 116 lines):
- Line 101: a **Tools** menu (starter prefixes "Web / Code / Data / Automate" at line 10, the goal switch "Keep working until complete" at 63, and "Attach files ·
  Soon", disabled, at 70).
- Line 104: a second menu, "How should Lumina respond" (Auto, Text, Plan, Browse; B5).
- Line 100: a disabled paperclip (B7).
- Line 106: a "Keep working" chip with `aria-pressed`, when live and not planning (B6).
- `createChat` makes the conversation on the first send (line 24).

**Uploads:**
- `customer_uploads` is on live. The upload is `POST /v1/projects/<id>/files` (`accounts/files.py:99`).
- `POST /v1/conversations/<id>/send` takes only `message, key, mode, goal, ui` (`accounts/chat.py:144`).
- The assistant reaches uploads through the knowledge tools ("Search the customer's own documents (their uploads…)", `knowledge_tools.py:48`).
  `customer_knowledge` is on.

**Chat list:**
- `components/ChatList.tsx`. The title is the stored title or the first 90 characters of the first message (`agentai_platform/chat.py:119`). `lib/chats.ts:15` falls
  back to "New chat".
- The list query (`chat.py:113-130`) has no filter for chats without messages. The assistant panel creates its chat up front (`frame/Assistant.tsx:86`, `place:
  'assistant'`).

**Approvals are drawn by six things** (N6):
- `work/Permission.tsx` (tool approvals);
- `work/ChangeApproval.tsx` (connected-service and mail or calendar changes);
- the prompts inside `work/TaskStrip.tsx`;
- rows in `pages/Activity.tsx` and `pages/Live.tsx`;
- the MCP wait cards in `McpConnections.tsx:188-205`.

The server already puts a waiting MCP call into the task's needs (`work.py:382`, `_approval(call, connections)`), so the Settings cards duplicate something every
task view can show.

**Waiting in place:**
- `agentai_platform/in_place.py` exists (reliability Part 6): the call stays open, the run parks, and the answer comes back to the same run.
- It is gated by `ask_in_place` and `approve_in_place`, which have no entry live (off). Migration `0056_mcp_calls_wait_in_place.sql` is applied.
- Tests: `tests/test_approve_in_place.py`.
- With the switches off, a decision ends in "Tell Lumina to continue" (N5).

**Task record:**
- `components/work/TaskDetail.tsx` and `parts.tsx` (`ROW_END`, `STEP_WORD`).
- The server's `work.py` already rewrites the assistant's reads of its own instruction files (`plain_file`, `_SKILL`) and sends `why` on failed steps (line 342).
- B3 remains: the assistant's own notes about validators, widgets and frozen results reach the record as ordinary lines.

**Activity** (`pages/Activity.tsx`, 124 lines): the columns include **Kind** (line 117) even when every row is a task. The filters are `KINDS` and the outcome filters
(lines 33–37, renamed in R2).

**The assistant's guidance** is `platform/agentai_platform/agent_rules.py`: `CORE`, `BROWSING`, `FILES`, `INTEGRATIONS`, and `show_skill()` at line 161. It is written
into each workspace by `lifecycle/cell_config.py:299-310`. It is not a set of files in `config/skills/`; the README's "skills text" means this module. The rules reach a
running workspace when its config is rewritten. Memory: "prove new tools through a real cell".

**Acceptance account** (decision 12): `platform/deploy/acceptance_live.py:29` uses account `f40a5f6b…`, "the owner's own test account". B12 saw acceptance tasks in
the owner's Activity. Confirm with the owner whether the audited account is the same one before creating another.

## Work

### R4a: one ApprovalCard

1. **`components/work/ApprovalCard.tsx`** (new; a test; a `LAYOUT.md` row; replaces `Permission.tsx` and `ChangeApproval.tsx`):
   - **Head:** what will happen, in one sentence ("Send this email to 2 people", "Move 3 messages to Archive", "Run Asana: create task"), and the account or app it
     touches.
   - **Preview:** the exact change, the same data `ChangeApproval` shows today (mail: To, Subject, body excerpt; event: time, people; app: the arguments through
     `argumentLine`, the full arguments under "Details for developers").
   - **Edit**, where the change allows it: a mail draft opens `DraftEditor`, an event opens `EventEditor`. An app call has no Edit.
   - **Approve** and **Decline**. While the decision is being sent, both are disabled with "Sending your answer…". If the request is no longer waiting, the card says
     "This request is no longer waiting." The 409 path in `Permission.tsx:19` already exists.
   - **Approve all (n)** when several needs of one task wait, as Gemini's "Confirm all". It lists the n heads first and asks once.
   - The words of the decision recorded in the chat stay a `system` line written by the server (`AGENTS.md`: never post in the customer's name).
2. **Use it everywhere a need is drawn:** `TaskStrip` prompts, the Assistant panel, Activity's "Needs you" rows and inspector, `pages/Live.tsx`, and the Inbox and
   Calendar where a change waits. Delete `Permission.tsx` and `ChangeApproval.tsx` once nothing imports them; move their tests' cases into
   `ApprovalCard.test.tsx`.
3. **Approvals leave Settings:** remove the `pending_calls` wait cards from `McpConnections.tsx` (R3 left them under Connections > Apps). `GET /v1/account/mcp` can
   keep returning `pending_calls`; nothing draws them. A waiting app call is seen where every need is seen.
4. **Switches** (decision 7): once R4a is deployed, the owner turns on `ask_in_place` and `approve_in_place`. Then prove it through a real cell on the test account:
   - an app call (Asana from R3) that waits, is approved in the chat, and carries on in the same run;
   - a mail send that waits and is approved from Activity;
   - a question answered in the strip.
   Each must finish without "Tell Lumina to continue". Record the request ids in the PR.
   R3's connect card ("Connected. Ask again to continue.") is reviewed here: with `ask_in_place` on, a connect need answered while the run is parked could resume it.
   Decide after the proof. The default is to leave it as "ask again".

### R4b: composer, list, record, Activity, answers

5. **Composer** (`Composer.tsx`):
   - **+ menu:** **Attach a file** (an `<input type=file>` going through the existing upload), then R3's "Can use in this chat" list.
   - **Mode ▾** merges the two menus: Auto, Answer only, Plan first and Browse the web (only when `features.browse`), each with its line. Then a separator and the
     switch **Keep going until done** (disabled while Plan first, with its reason).
   - When the switch is on, a chip **Keeps going ✕** sits in the composer. ✕ turns it off.
   - The starter prefixes leave the composer and stay on Today and the empty chat. Answer style stays in Settings > General only.
   - The disabled paperclip and "Attach files · Soon" go.
   - Send becomes Stop while a task runs, as today.
   - **Attaching, server part** (small): `send` accepts `files` (at most 5 upload ids). `accounts/chat.py` checks each is the account's own file in state `scanned`.
     The driver adds one line to the turn: "The customer attached: <name> (<id>)." Names go through `neutralize`, as dashboard notes do.
     - Check at the start whether a just-uploaded file can be read before the knowledge worker has indexed it. If it cannot, the line says so and names the file read
       tool the assistant should use.
     - Tests in `accounts/test_chat*.py`: another account's id is refused; a file not yet scanned gets 409; more than 5 files is refused.
6. **Chat list** (`ChatList.tsx`, `lib/chats.ts`):
   - **Short titles:** `shortTitle(text)` takes up to 6 words, in sentence case, without leading "please / can you / could you", and with no trailing punctuation. It is
     used when the stored title is null. The server keeps its 90 characters for search. An assistant-written title is a later step.
   - **No empty chats:** the list query adds `AND EXISTS (SELECT 1 FROM chat_messages m WHERE m.account_id=c.account_id AND m.conversation_id=c.id)`. The open chat is
     always shown, even before its first message. Test it in `tests/test_chat*.py`.
   - **Date groups inside each project:** Today, Yesterday, Previous 7 days, Earlier, by `last_activity`.
   - **A dot** on a row with a running task (`active > 0`) or whose newest task ended `failed` (from `useWork`; no new request).
   - **The end of the list:** "Showing your <n> most recent chats · See all" (to `/history`), with n the limit the request uses.
7. **The task record** (`TaskDetail.tsx`, `parts.tsx`, `work.py`):
   - Once the task has ended, the first line is in the past tense ("Lumina received your request").
   - Durations read "took 3 s".
   - Failed steps carry their `why` above Output (B2).
   - **Technical notes:** `work.py` gives the assistant's own note rows the category `technical` when they match a fixed, tested word list (`validator`, `widget`,
     `schema`, `JSON`, `frozen`, `render`, `component`). The record folds them under "Technical notes". The same words are added to `agent_rules.py` `CORE`: "Do not
     narrate your own tooling to the customer". So it is prevented at the source and folded where it still happens.
   - **Replay:** a finished task's record gains **Replay steps**, which walks the rows one at a time with each row's picture while pictures are kept (24 h) and the steps
     alone after. Build it last in R4b; it can slip to R6 without blocking the rest.
8. **Activity** (`pages/Activity.tsx`):
   - The columns become: **Task** (the chat title, with the prompt under it), **Outcome** (the R2 word and the short cause), **Took**, and **Started** (`DateText`, with
     the full date on hover).
   - The header is sticky, with `aria-sort` (the `Table` primitive already sorts).
   - **Kind** shows only when more than one kind is listed (B12).
9. **Answers** (B15):
   - `agent_rules.py` `CORE` (and the `show_skill` text where it speaks of answers) gains two rules:
     - put the result first, meaning the table, the verdict or the number, and the reasoning after;
     - mark claims taken from a source with `[1]`, `[2]` matching a numbered "Sources" list at the end.
   - `components/response/AgentResponse.tsx` renders `[n]` as a link to the n-th entry of the Sources list, with the source's host as its accessible name. A number
     without a matching entry stays plain text.
   - **Working files:** files the assistant saves for itself while building a card should not appear as answer files. The rule in `agent_rules.py` `FILES` says to
     keep working files out of `lumina_file_deliver`. Check at the start what produced the `.json` the audit saw (a delivered file, or a genui asset). Hide only what is
     provably working data, and list it under the record's Details.
   - "Changes saved" shows only after the customer edited a block: "Your edits to this table are saved".

## Tests and checks

- Platform:
  - `tests/test_approve_in_place.py` and `tests/test_work.py` (the `technical` category);
  - the chat list filter and the `files` field on send;
  - the `ci_blocking.txt` suite and `manage.py test accounts`.
- App:
  - unit tests for `ApprovalCard` (each kind, Edit, Approve all, 409, both disabled while sending), the Mode menu and the chip, `shortTitle`, the date groups, the
    citation links (and a number without a source), and the Activity columns (Kind hidden with one kind);
  - update `TaskStrip.test.tsx`, `Activity.test.tsx`, `Live.test.tsx` and `Composer.test.tsx`.
- Layout and visual:
  - Scenarios: `approval-mail`, `approval-app`, `approval-many`, `composer-mode-menu`, `composer-keeps-going`, `composer-attached`, `chatlist-groups`,
    `task-record-technical`, `activity-table`, `answer-citations`. Visual baselines for the ApprovalCard and Activity.
  - Run the work fixture (`tests/preview_work.py`) and the chat fixture (`tests/preview_chat.py`, which needs `dataset.layoutCheck === 'passed'`), with the chat
    checks in `AGENTS.md`: short message while working, completed reply, long message, several turns, both motion settings.

## Done when (on getlumina.pro)

- The three in-place proofs of step 4 pass on the test account.
- No approval is drawn outside the ApprovalCard: `rg` finds no import of `Permission` or `ChangeApproval`, and Settings has no wait cards.
- Attaching a PDF from the composer: the assistant names a fact from it in its answer.
- The chat list has no "New chat" rows without messages, and the titles are short.
- **Measure (README section 12):** the time from "Needs you" to a decision, and the share of decisions taken in place, from the hand-off records, for 14 days
  before and after.

## Decisions this phase needs (README section 11)

- **7. Turn on `ask_in_place` and `approve_in_place`** after R4a. Recommended: yes.
- **12. Acceptance tests on a dedicated test account.** First confirm which account `acceptance_live.py` uses and which account the audit saw.

## Defaults I will take

- Short titles are made in the app. The server's title stays the first 90 characters until an assistant-written title is built.
- An app call never offers Edit, because its arguments are the assistant's. Decline and ask again in words.
- Technical notes are folded, never deleted. The record keeps everything Lumina observed.

## Known before starting

- `PlanBlock.tsx` draws phase approvals itself ("Needs approval", line 16). Move it onto the ApprovalCard in R4a, or note it as the one remaining exception with its
  reason.
- `agent_rules.py` changes reach customers only when each workspace's config is rewritten. Check how `cell_config.py` applies new rules to running cells (memory:
  "deploy restarts the supervisor; stale cells restart"), and prove the citation rule through a real cell.
