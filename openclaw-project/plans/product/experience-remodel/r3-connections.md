# Experience remodel R3: Connections and setup

**Status (2026-11-29): READY, NOT STARTED.** The plan is `README.md` (W2, W3, section 5). Findings: B11, B16, D4, D5, D6, D7, N1, N2, N3, N4, N7, N9, N15,
N16, N17, N18.

Size: M, two pull requests:
- **R3a** is the Settings sections, the Connections page, the connect and choose sheets, apps, browsing and your own model.
- **R3b** is Get Lumina ready and the connect card in a chat.

R3 needs R2b (routes, `Skeleton`, `DateText`, `usePageTitle`, the disconnected message).

## Starting point (checked 2026-11-29 on `2b91dd2`)

**Settings** (`lumina/src/pages/Settings.tsx`):
- `TABS` is general, assistant, access, integrations, usage, account.
- `ALIASES` maps `appearance`, `memory`, `model`, `browser` and `data`.
- Assistant holds `YourBrowser`, `OwnModel` and `MemoryNotes`; Access holds `AccessPage`; Integrations holds `Integrations` (`pages/Info.tsx`).
- The old `/integrations` route redirects to `/settings/integrations` (`App.tsx`).

**Access** (`components/AccessPage.tsx`, 208 lines) has five cards:
- "Recent changes in connected services" (line 129)
- "Connected services" (172)
- "What your assistant can do" (187)
- "What it holds for you" (192)
- "What acts without you", with "How long Lumina waits for you" (200–204)

**Apps** (`components/McpConnections.tsx`, 215 lines). Every line reference in `findings-map.md` was re-checked:
- line 65: the raw JSON input schema (N17);
- lines 69–93: `Authentication`, with issuer, OAuth client ID, client authentication, secret and "MCP transport" up front (N3);
- line 137: `presets[0]`, the only entry of "Choose a service" besides "Custom server" (N4, lines 141–147);
- line 162: "Authorization and tool discovery completed…" (N16);
- lines 174–175: the "local credentials deleted / revocation" notices (N15);
- line 188: "Approved for ten minutes. Tell Lumina to continue." (N5, moved in R4).

Per-tool modes already exist (`MODES`, line 51: Off / Ask / Auto), backed by each tool's `enabled` and `auto_approve`, so the three-way permission needs no server
change. `humanize` (line 48) already words tool names.

**App directory** (`platform/agentai_platform/mcp_connections/directory.py`):
- `search(query)` returns the official list (`OFFICIAL`: Vercel and Asana only) plus up to 8 results from `registry.modelcontextprotocol.io`, with a 12 s timeout and
  a `warning` when the registry fails.
- Only the assistant's relay tool uses it (`relay.py:18`). No account route exists.
- `service.py:3` says "No remote annotations grant authority". The server does not keep a tool's `readOnlyHint`.

**Mail and calendar connect** (`components/hub/Connect.tsx`):
- `AddAccount` is a menu used in `hub/Accounts.tsx:31`, `Inbox.tsx:423` (empty state) and `CalendarPage.tsx:529`.
- `ChooseAccess` (line 48) is an inline panel with bare radio and checkbox inputs, and "none" pre-set (N9). It reads `GET /v1/integrations/<id>/resources`.

**Browsing:**
- `components/YourBrowser.tsx:7-8`: `VITE_LUMINA_EXTENSION_ID` is unset, so the customer is told to type a code into an extension the app never links to (N2).
- `components/BrowserToggle.tsx:16`: a 30 px icon button with `aria-pressed` and a `title` only (B16). The choice goes through `/v1/devices/use`.

**Your own model:**
- `components/OwnModel.tsx:56-62`: the endpoint is typed by hand (N18).
- `POST /v1/model-key/save` already probes the key before saving (`accounts/model_key.py`, `mk.probe`). "Test and save" is the existing behaviour, renamed.

**Profile name:**
- None exists. The greeting uses `displayName` from the email (`pages/Home.tsx:85`, B11).
- The project uses Django's default user model (no `AUTH_USER_MODEL`), so `auth_user.first_name` (150 characters) is already there. **No migration.**
- `GET /v1/app` returns `user: {email, role}` (`accounts/api.py:83`).

**Today and the index route:**
- The rail says "Home" (`frame/Nav.tsx:20`, route `/home`); the index route `/` opens Chat.
- `DESIGN.md`'s frame table names "Home" and Safety on the rail.

**Switches** (live, 2026-11-29): `account_self_service` and `connectors_linking` have no entry (off). `mail_calendar_dashboard`, `mail_calendar_writes`,
`customer_uploads` and `browse_tasks` are on.

**How the assistant meets a missing connection:**
- With no mail account, `lumina_mail_accounts` (`hub_tools.py:310` `_accounts`) answers an empty list, not a fault. The app has no signal to draw a connect card from.
- `lumina_mcp_find` (relay) returns directory candidates to the assistant only.

## Work

### R3a: sections, Connections, sheets

1. **Settings sections** (`Settings.tsx`):
   - `TABS` becomes general, assistant, connections, safety, usage, privacy, account. Owner arrives in R6.
   - `ALIASES` adds `access`, `integrations` and `browser` → `connections`, and `data` → `privacy`. `model` and `memory` stay → `assistant`.
   - `/integrations` → `/settings/connections`. R1's `account/connections/` redirect moves to `/app/settings/connections`.
   - Mail links that name a section keep working through the aliases.
2. **The Connections page** (`components/connections/Connections.tsx`, new):
   - Three groups: Mail and calendar, Browsing, Apps.
   - **`ConnectionRow`** (new, shared): icon, name, status in words, one sentence of what it can see and do, and **Manage**.
     - Mail and calendar rows come from `GET /v1/hub` (accounts, shares and grants). The sentence is built from the shares and the write grants. Calendar names
       replace IDs, and "All mail" replaces `mailbox "*"` (D5).
     - The expanded row holds: what is shared (with **Change**, which opens the ChooseSheet), what Lumina may change, "Recent changes" with Undo (the part of
       `AccessPage` that reads the actions list, moved here and filtered by connection), **Reconnect**, and **Disconnect** (with a confirm).
     - A disconnected account uses R2's `Disconnected` notice.
   - **Browsing:** "Lumina's browser · Always available", and "Your Chrome · <n> paired" or "Not set up", from `GET /v1/devices`. Manage opens the "Where browser
     tasks run" sheet (step 6).
   - **Apps:** the connected apps from `GET /v1/account/mcp`, **Browse apps** and **Add an app by address**. Each app row expands to its permissions (step 5).
   - **Removed:** the Access tab and `pages/Info.tsx`'s Integrations page. `AccessPage.tsx` is split by card:
     - "Recent changes" and "Connected services" → Connections;
     - "What your assistant can do" → the Apps group, as its first line;
     - "What it holds for you" → Privacy;
     - "What acts without you" and "How long Lumina waits for you" → Safety.
3. **`ConnectSheet`** (`components/connections/ConnectSheet.tsx`). One pattern, four steps, for mail, calendar and apps:
   - **Step 1**, what Lumina will be able to do. Three lists: *Read*, *Change, asked the first time*, *Never*.
     - The words come from one table in `lib/connections.ts`, per provider and per the live write switch: with `mail_calendar_writes` off, the "Change" list says "Not
       available yet".
     - The table must match the privacy policy (R1, step 12). A unit test fixes its words.
     - Then **Continue to Google**, **Continue to Microsoft** or **Continue to <app>**.
   - **Step 2** is the provider's page, the existing `/v1/hub/link` → provider → `/v1/hub/link/callback` → `/v1/hub/link/finish`.
   - **Step 3** is the ChooseSheet.
   - **Step 4**, done: "Connected. Lumina is loading your mail (this takes a few minutes the first time)." Then a starter, "Ask: What needs a reply today?" (it opens
     Chat with the text seeded, not sent), and **Open Inbox**.
   - `AddAccount` in Accounts, Inbox and Calendar opens this sheet instead of its menu.
4. **`ChooseSheet`** (replaces `ChooseAccess`; a centred `ui/Sheet`):
   - Two cards side by side, **Everything in this account** and **Choose…**. Choose… opens the labels or folders and the calendars, using R6's `Choice` and `Check`,
     or the existing inputs until R6.
   - Nothing is pre-chosen. **Share these** stays disabled until something is chosen.
   - It saves through the same `grants` call `ChooseAccess` uses today.
5. **Apps:**
   - **Server, `GET /v1/account/mcp/search?q=`** (`accounts/mcp_connections.py`; a route row in `accounts/urls.py`; an OpenAPI entry):
     - It wraps `directory.search` (run the coroutine the way `mcp_connections.py` runs the service's other async calls).
     - It answers 404 when `available(account_id)` is false and 400 for an invalid query.
     - It is rate-limited to 10 a minute per account, with the platform's existing limiter.
     - It returns `{results: [{name, url, host, source_url, official, transport}], warning}`.
     - Test it in `tests/test_mcp_connections.py` with a fake `client_factory`: official first, registry failure → warning, rate limit, feature off.
   - **Browse apps sheet:**
     - A search field (debounced 300 ms) that says under it "Searches Lumina's list and the public MCP registry".
     - Each result shows: name, host, **Official** or "Listed in the public registry. Lumina has not checked it", "Your requests are sent to <host>", and **Connect**.
     - With an empty query, it shows the official list.
   - **Add an app by address:** Name and Address. Sign-in method, your own OAuth app (issuer, client ID, client authentication, secret) and transport fold under
     **"Advanced: only if the app's documentation says so"**. Reuse `Authentication` inside the fold.
   - **Permissions, after the sign-in** (`?mcp=connected`; and from Manage):
     - The tools are grouped into **Reads** and **Changes**. Grouping needs the tool's `readOnlyHint`: the server stores it when it lists tools
       (`mcp_connections/service.py`; an additive field in the stored tool JSON, no migration if tools are kept as JSON; check before building).
     - A tool without the hint goes under Changes.
     - The hint only groups tools. It never grants anything (`service.py:3`).
     - Each group has a group switch, **Always allow / Ask first / Off**, which maps to the existing per-tool modes (auto / ask / off). Every tool starts at Ask first;
       check that a new connection's tools start `enabled` and not `auto_approve`, and make them so if not.
     - **"Always allow all reads"** lists the tools it covers before it applies. The grant is still per tool and the customer's own.
     - The input schema sits under "Details for developers".
   - **Words** (section 8): the return notice is "Connected to <app>. Choose what Lumina may do with it." (N16). Disconnect says "Disconnected. Lumina deleted its
     keys for <app>.". When `provider_revocation` is not `accepted`, it adds "To be sure, also remove Lumina in <app>'s settings." (N15).
6. **Browsing: "Where browser tasks run"** (sheet, from Connections and from the chat header):
   - **Lumina's browser** (default): "A private browser on Lumina's servers. Nothing to install. It cannot see sites you are signed in to."
   - **Your Chrome**: "Uses your own Chrome, so it can reach sites you are signed in to. Needs the Lumina extension." The steps are **Get the extension** (a Web Store
     link once `VITE_LUMINA_EXTENSION_ID` is set), then the pairing code (the existing `YourBrowser` flow), then "Paired".
   - Until the extension is published (decision 8), Your Chrome appears only when `GET /v1/devices` lists at least one browser.
   - **The chat header:** `BrowserToggle` becomes a `ui/Menu` button reading **Runs in: Lumina's browser ▾** or **Runs in: Your Chrome ▾**. It has the two choices,
     each with its line, and the same `/v1/devices/use` call (B16).
7. **Your own model** (`OwnModel.tsx`):
   - A provider choice fills the endpoint: OpenAI `https://api.openai.com/v1`, OpenRouter `https://openrouter.ai/api/v1`, Groq `https://api.groq.com/openai/v1`,
     Together `https://api.together.xyz/v1`, or Other OpenAI-compatible (the endpoint field shown).
   - Then the model, the key, and **Test and save**, which is the existing save with its probe.
   - Move the form's inline styles to classes.
8. **Safety and Privacy (customer parts):**
   - **Settings > Safety.** The Safety menu is not a customer feature today. `accounts/safety.py` lets in only the owner (`SAFETY_OWNER_ACCOUNT`) and accounts the
     owner granted, and they change only their own ("mine") switches. Every other customer gets 404, and `SafetyButton` renders nothing for them. So:
     - **Read-only, built in R3 for every customer:** the protections on for their account, in plain words, with their four-part explanations from
       `lib/safetyHelp.ts`.
       - It needs a read-only route, `GET /v1/safety/mine`, open to every customer. It returns only the "mine" scope's titles, states and explanations, and never the
         owner's "all" scope.
       - Platform test: a customer sees their own protections only, and the existing write routes still answer 404 to them.
     - **Changing them** is decision 13, below. Until the owner says yes, the section says "These protections are set by Lumina".
     - It also holds "What acts without you" and "How long Lumina waits for you" (a two-column table), both moved from Access.
     - The rail's Safety button stays for the owner and granted accounts until R6 moves it to Settings > Owner.
   - **Settings > Privacy:**
     - "What Lumina keeps" (from Access) and the retention table (from Account, `DataControls`).
     - Export and delete when `app.features` reports `account_self_service` on. Otherwise: "To get a copy of your data or delete your account, write to privacy@…"
       (decision 10; D7).
     - Remove any pointer to a delete control that is not drawn.
9. **Profile name** (decision 11):
   - `GET /v1/app` → `user.name` (`first_name`, or `null`).
   - `POST /v1/account/profile {name}` (new, in `accounts/views.py`): 1–60 characters, no control characters, trimmed; an empty string clears it. A route row and an
     audit line like the other identity changes.
   - Platform test: set, clear, too long, another account cannot set it.
   - The app's greeting is `greeting(), {name}` when set, or `greeting()` alone; never the email (B11).
   - It is edited in Settings > Assistant, "Your name".

### R3b: Get Lumina ready, and connecting from a chat

10. **Today:** the rail label "Home" becomes **Today**. The route becomes `/today`, `/home` redirects, and the `DESIGN.md` frame row is updated (the word only; the
    rail's layout change is R6, decision 2).
11. **`SetupChecklist`** (`components/SetupChecklist.tsx`; on Today, above everything; a test; a `LAYOUT.md` row):

    | Step | Done when (data already loaded) | Opens |
    |---|---|---|
    | Tell Lumina your name | `app.user.name` | a one-field sheet |
    | Connect your mail and calendar | `GET /v1/hub` has an account sharing something | ConnectSheet |
    | Choose where browsing runs | a paired browser exists, or "Keep Lumina's browser" was pressed | the "Where browser tasks run" sheet |
    | Set a monthly spending limit | `GET /v1/spending-limits` has a `period` | Settings > Usage, the field focused |
    | Try your first task | a completed task in `useWork` (or `GET /v1/work?limit=1`) | three starters, chosen by what is connected |

    - "Hide for now" and "Keep Lumina's browser" are remembered in `localStorage` under the account id. That keeps the server unchanged; the cost is that it is per
      device.
    - When every step is done, the card shrinks to "Ready · 5 of 5". Once hidden, it never comes back.
    - It draws its final height at once (`LAYOUT.md` policy 7): every step's state comes from requests that start together, and the card shows `Skeleton` rows until
      they answer.
    - **Landing:** while the checklist is not done and not hidden, the index route `/` opens Today instead of Chat.
12. **The connect card in a chat:**
    - **Server.** When `_accounts` (`hub_tools.py:310`) answers no account, record the task event `connect_suggested` `{service: 'mail' | 'calendar'}`, in a public
      payload with ids only. When `lumina_mcp_find` (`relay.py`) returns candidates, record `{service: 'app', name, url, official}` for the first official match, or the
      first result.
    - `work.py` turns the newest `connect_suggested` of a task into a `need` of kind `connect`, unless that service is connected now.
    - Test it in `tests/test_work.py` and `tests/test_hub.py`.
    - **App.** `TaskStrip` draws the need as the ConnectSheet's step 1, inline: "To do this, Lumina needs your mail. [Connect Google] [Connect Microsoft]". An app gets
      the directory sheet's line and **Connect**. After connecting, it says "Connected. Ask again to continue." Carrying on in place is R4 territory: R4 decides it
      together with `ask_in_place`.
13. **The "+" in the composer, what this chat may use** (read-only in R3): the list of connected mail and calendar accounts, apps and the browser choice, each with
    **Manage**. A per-chat on/off would need a per-conversation setting that the server and the tool relay respect. That is a new internal part, left out of R3 and
    listed under "Not in this phase".

## Tests and checks

- Platform: the search route, the profile route, `connect_suggested` → need, and a new connection's tools starting at Ask first. Then the `ci_blocking.txt` suite and
  `manage.py test accounts`.
- App:
  - unit tests for `Connections`, `ConnectionRow`, `ConnectSheet` (the words table for writes on and off), `ChooseSheet` (nothing pre-chosen; Share disabled),
    the apps search (debounce, warning, official badge), the permission groups (bulk reads lists its tools; unknown → Changes), the Runs-in menu, the own-model
    presets, `SetupChecklist` (0, 3 and 5 of 5; hidden stays hidden; landing on Today) and the Settings aliases.
  - Delete `Integrations.test.tsx` and `AccessPage.test.tsx`, after moving each of their assertions to where its card went.
- Layout scenarios: `settings-connections`, `connection-expanded`, `connect-sheet-1`, `connect-sheet-done`, `choose-sheet`, `apps-browse`,
  `apps-browse-warning`, `apps-add-address`, `apps-permissions`, `runs-in-menu`, `own-model`, `today-checklist-new`, `today-checklist-ready`,
  `chat-connect-card`. Add visual baselines for Connections, the connect sheet and the checklist.
- The mail fixture (`tests/preview_mail.py` + `mail-browser.mjs`) for Add account → ConnectSheet → ChooseSheet against the stand-in provider.

## Done when (on getlumina.pro)

- The 5-person check: "Is your Gmail connected? What can Lumina read?" Target: 5 of 5 answer from the Connections page alone.
- A fresh test account: Today shows the checklist. Connecting Google goes through the four steps. Choose… with two labels saves. The Inbox fills. The checklist ticks
  the step.
- Browse apps finds Asana (official) and a registry result. Connecting Asana ends on the permissions screen with every tool at Ask first. Disconnect gives the new
  words.
- Asking "what needs a reply today?" on an account with no mail shows the connect card in the chat.
- No customer screen shows "MCP", "transport", "OAuth client authentication" or "credentials" outside "Advanced" and "Details for developers". Check with `rg` on
  the built text and a look at each screen.

## Decisions this phase needs (README section 11)

- **8. The Chrome extension:** publish it in the Chrome Web Store? Until then, Your Chrome appears only to accounts with a paired browser.
- **9. `account_self_service`:** its prerequisites are one offboarding of a throwaway account with a real assistant, and the policy text. Until then, Privacy shows
  the write-to line.
- **10. `privacy@` on the domain** (shared with R1).
- **11. The profile name field.** Recommended: yes, stored in `first_name`.
- **13 (new). May every customer change their own protections?** For example "Hand checkout back to me", "Ask me before buying, sending or deleting", "Stop at
  blocked sites and 'Are you human?' checks". Recommended: yes, through the existing "mine" scope that granted accounts already use. Each change is audited, and
  the money and sending protections ask for confirmation before they are turned off. If no, Safety stays read-only for customers.

## Defaults I will take

- The app search goes from the server to the public MCP registry with the words typed. The assistant already does this. The field says so, and the query is never
  stored.
- Every tool of a new app starts at Ask first. "Always allow" is always the customer's choice, per tool.
- The checklist's "hidden" and "kept Lumina's browser" are per device (`localStorage`).

## Not in this phase

- Turning an app off for one chat (it needs a per-conversation setting honoured by the relay). Propose it to the owner separately if the read-only list is not enough.
- Approvals waiting in Settings > Integrations: they move into the ApprovalCard in R4. Until then the wait cards stay, under Connections > Apps.
