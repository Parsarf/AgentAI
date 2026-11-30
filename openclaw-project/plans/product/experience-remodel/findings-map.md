# Every finding and where the remodel fixes it

A = first visit and public pages, B = chat and tasks, C = mail, calendar, files and sources, D = frame, settings and accessibility: the four agent reports of the site
audit (2026-11-28, kept off the repository because their screenshots show private data). N = the code audit of the same day on `2b91dd2`. "W" and section numbers refer to
`README.md`. Kind: **V** visible problem, **H** hypothesis to test before or while building.

Each phase has its implementation file: R1 `r1-trust.md`, R2 `r2-endings.md`, R3 `r3-connections.md`, R4 `r4-chat.md`, R5 `r5-mail-files.md`, R6 `r6-polish.md`. Each file names its findings in its first paragraph, and its "Done when" says how the finding is checked as fixed on the live site. Corrections to this map made while writing them (2026-11-29) are in `README.md` section 13.

## Site audit

| ID | Finding | Kind | Fix | Phase |
|---|---|---|---|---|
| A1 | A stranger cannot tell what Lumina is or how to get an invitation | V | W1: value line, h1, Request an invitation, footer | R1 |
| A2 | "Forgot your password?" leads into "AgentAI" pages and never back | V | W1: account templates in Lumina's look, links to `/app/`, email subject | R1 |
| A3 | No public homepage (needed for Google verification) | V | W1: static front page at `/` | R1 |
| A4 | Vercel's default 404 | V | W1, W5: branded 404 | R1 |
| A5 | Privacy policy contradicts itself on mail and calendar | V | §7 Public pages | R1 |
| A6 | Privacy policy hard to navigate | V | §7: contents, ids, line length, short version, contact, footer | R1 |
| A7 | Sign-in labels are placeholders only; weak field edges | V | W1; §6 `--border-control` | R1 |
| A8 | No favicon, description or preview card; generic titles | V | §6 Brand presence; §5 titles | R1 |
| A9 | `robots.txt` blocks everything; the name finds other products | V | W1; decision 5 | R1 |
| A10 | Personal webmail as the only contact | H | decision 10; §7 | R1 |
| A11 | Recovery wording is system-speak | H | §8 copy; W1 | R1 |
| A12 | The sign-in page loads the 3D globe first | H | §6: still globe until the form can be used | R6 |
| B1 | A failed task hides its cause; no way to fix it | V | W5 ErrorCard with `fix` | R2 |
| B2 | The task record contradicts itself; failed steps give no reason | V | W5, W6: verdict line, `why` above Output, "took" | R2/R4 |
| B3 | Internal agent chatter and jargon in the record | V | W6: Technical notes fold, past tense, no skill names | R4 |
| B4 | Expired browser pictures as black frames | V | W5: one-line notice | R2 |
| B5 | Tools and Auto menus overlap and scroll | V | W4: Mode menu | R4 |
| B6 | "Keep working until complete" hides its state | V | W4: switch in Mode, "Keeps going ✕" chip | R4 |
| B7 | The paperclip is always disabled | V | W4: + attaches through the Files upload | R4 |
| B8 | Chat list hard to scan | V | W4: titles, date groups, no empty chats, status dots, limit stated | R4 |
| B9 | Loading list says there are no chats | V | §6 skeletons | R2 |
| B10 | Home cards over-promise | V/H | §7 Today | R6 |
| B11 | Greeting uses the email username | V | W2 name step; profile name | R3 |
| B12 | Activity spends its columns on blanks and constants | V | W6 Activity; decision 12 | R4 |
| B13 | Status words vary; failures look weaker | V | §9 one vocabulary; §6 filled failed mark | R2 |
| B14 | The same follow-up chips under every answer, sending at once | V | W4: fitting follow-ups that fill the composer | R2 |
| B15 | The clearest result comes last; sources are a footnote | H | W4: result first, numbered citations, working files to Details | R4 |
| B16 | Where browsing runs is an unlabelled icon toggle | H | W3: "Runs in ▾" | R3 |
| B17 | Headings start in the sidebar and skip levels | V | §7 Frame | R2 |
| B18 | `/app/live` and `/app/browser` redirect silently | V | W5 NotFound and "Nothing running" view | R2 |
| B19 | The chat page scrolls by 24 px | V | §7 Chat (frame fix) | R2 |
| B20 | Phone: composer and tab bar take a third of the screen (mock data) | H | §5 phone; live check first | R6 |
| C1 | Mail has no archive, delete, star or mark-unread controls | V | W7; decision 1 | R5 |
| C2 | Previews show blank padding | V | W7 list | R5 |
| C3 | Folder, thread and view are not in the URL; one tab title | V | §5 addresses and titles | R2 |
| C4 | Month view "N more" covers the next week's dates | V | W7 calendar; sweep at 836 px height | R5 |
| C5 | Event details panel hides the weekend; "Event options" offers widths | V | W7 calendar | R5 |
| C6 | "2:00 PM to 2:00 PM"; range formats differ | V | W7; `DateText` | R5 |
| C7 | A disconnected account is described four ways; a link looks like text | V | W5 one message with a button | R2 |
| C8 | Labels repeat system labels with raw names and conflicting counts | V | W7 list; `Count` | R5 |
| C9 | Every row repeats the full account address | H | W7: account marker (test first) | R5 |
| C10 | Empty views do not say why | V | W7, §6 empty states | R5 |
| C11 | Preview fails silently for a spreadsheet | V | §7 Files | R5 |
| C12 | Files list sparse; delete always in view; ISO dates | V | §7 Files; `DateText` | R5 |
| C13 | Files sit in a folder the Folders column does not list | V | §7 Files | R5 |
| C14 | Knowledge hard to find, three names, two features | V | §5 Sources and Follow-ups | R5 |
| C15 | Calendar sidebar duplicates and conflicting states | V | W7 account tree | R5 |
| C16 | Calendar contrast, tiny labels, today not announced | V | W7 | R5 |
| C17 | Week view opens with an event cut in half | V | W7 | R5 |
| C18 | Rows lack a full date on hover; very long row names | V | W7 list | R5 |
| C19 | Opening a message does not mark it read by default | H | decision 6 | R5 |
| C20 | Mail does not show what the assistant can do | H | W7: Ask Lumina in the thread | R5 |
| C21 | Phone: Inbox search placeholder clipped (mock data) | V (weak) | §5 phone; search as a button under 480 px | R6 |
| C22 | Archive lists 3 conversations | H | W7: say what is synced; check the query against the server first | R5 |
| D1 | The Safety menu is an operator console full of internal names (owner only) | V | §7 Owner tools; §5 Settings > Owner | R6 |
| D2 | "Safety · 5 off" does not say which; a check-mark shield beside it (owner only) | V/H | §7 Owner tools | R6 |
| D3 | "Classic view" opens the old AgentAI portal with contradicting plan and status | V | W1; §5 Account (sign out everywhere) | R1 |
| D4 | Integrations says Gmail "not connected" while Access lists accounts | V | W3 (cause: N8) | R3 |
| D5 | Access shows raw IDs and tool names | V | W3 connection rows | R3 |
| D6 | Contradictions inside Settings | V | W3; §5 Safety table | R3 |
| D7 | Retention table points to a delete control that is not shown | V | W6 Privacy; decision 9 | R3 |
| D8 | Usage lacks period and payer; "Credits" holds licences | V/H | §5 Usage and Account | R6 |
| D9 | General settings jargon and per-device settings unsaid | V | §5 General; §7 | R6 |
| D10 | Focus lost after ⌘K and the assistant panel | V | §7 Frame | R2 |
| D11 | Every view titled "Lumina" | V | §5 titles (`usePageTitle`) | R2 |
| D12 | No in-app not-found | V | W5 NotFound | R2 |
| D13 | Icon-only rail with room for words | H | §5 rail; decision 2 | R6 |
| D14 | Off switches, inputs, selected segment under 3:1 | V | §6 `--border-control` | R6 |
| D15 | Safety console targets 18 px and touching (owner only) | V | §7 Owner tools | R6 |
| D16 | Assistant panel calls a failed request "Done" and counts failures twice | V | W5 ErrorCard; §9 | R2 |
| D17 | Command palette: identical recents, odd placeholder, irrelevant suggestion | V | §7 Frame | R6 |
| D18 | Account menu offers almost nothing; Sign out uses an external-link icon | V | §7 Frame | R6 |
| D19 | Sidebar headings before the h1 | V | §7 Frame | R2 |
| D20 | Phone Settings sections hard to reach (mock data) | H | §5 phone | R6 |

## Code audit (new)

| ID | Finding (evidence) | Fix | Phase |
|---|---|---|---|
| N1 | No first-run guidance: nothing in `lumina/src` helps a new account connect mail, choose where browsing runs, set a limit or try a task | W2 Get Lumina ready | R3 |
| N2 | Browser pairing asks people to type a code into an extension the app never links to; `VITE_LUMINA_EXTENSION_ID` is unset (`components/YourBrowser.tsx` lines 7–8 and 88) | W3 Browsing; decision 8 | R3 |
| N3 | "Custom server" and "Connection settings" show sign-in methods, OAuth client authentication, issuer and MCP transport up front (`components/McpConnections.tsx` 69–93) | W3: name and address, Advanced folded | R3 |
| N4 | "Choose a service" lists only the first preset; the server's `mcp_connections/directory.search` (official list plus the public registry) is used only by the assistant (`McpConnections.tsx` 137–146, `directory.py`) | W3 directory; `GET /v1/account/mcp/search` | R3 |
| N5 | App approvals wait in Settings > Integrations and end "Approved for ten minutes. Tell Lumina to continue." (`McpConnections.tsx` 188, 197–205) | ApprovalCard; `approve_in_place` (decision 7) | R4 |
| N6 | Approvals are drawn by five components (`work/Permission.tsx`, `work/ChangeApproval.tsx`, `work/TaskStrip.tsx`, `pages/Activity.tsx`, `pages/Live.tsx`, and the MCP wait cards) | ApprovalCard | R4 |
| N7 | Connections live in five places (Inbox/Calendar add account, Settings > Access, Integrations, Assistant's browser and model cards, the Safety menu) | Connections page | R3 |
| N8 | The "Built-in integrations" tiles read `/v1/account/connections`, the `connectors_linking` service, which is off in production (`pages/Info.tsx` 15–27, `accounts/connections.py` 17): the cause of D4 | hide them while the service is off (`DESIGN.md`: a place whose feature is off has no entry) | R2 (quick) |
| N9 | After connecting, "choose what to read" is an inline panel with bare radio and checkbox inputs, pointing to "Settings, Access" in words (`components/hub/Connect.tsx` 48–91) | ChooseSheet with Everything / Choose | R3 |
| N10 | 23 plain "Loading…" texts where `DESIGN.md` asks for skeletons | skeleton presets | R2 |
| N11 | 40 generic "Please try again" / "Try again." messages | ErrorCard and the faults' own sentences | R2 |
| N12 | 93 inline `style={{…}}` attributes in components and pages | classes | R6 |
| N13 | Dates: ISO slicing in 12 places, locale formatting spread over 6 files, no shared component | `DateText` (one formatter, full date on hover, `datetime`) | R2 |
| N14 | 30 literal font sizes outside the type scale; 28 radius values for 5 radius tokens | §6 tokens | R6 |
| N15 | Disconnect notices say "local credentials deleted", "Provider revocation failed", "Remote revocation was not available" (`McpConnections.tsx` 174–175) | §8 copy | R3 |
| N16 | After an app's sign-in: "Authorization and tool discovery completed. Choose which tools to enable." (`McpConnections.tsx` 162) | §8 copy | R3 |
| N17 | A tool row expands to its raw JSON input schema (`McpConnections.tsx` 65) | "Details for developers" | R3 |
| N18 | Using your own model needs an OpenAI-compatible endpoint typed by hand (`components/OwnModel.tsx`) | provider presets | R3 |
| N19 | 30 bare radio and checkbox inputs | `Choice`, `Check` | R6 |
| N20 | Signed in, the tab's title and icon follow tasks (`lib/useTabSignal.ts`), but no view sets its own title; signed out there is no icon at all | `usePageTitle` composed into the tab signal; favicon set | R1/R2 |
| N21 | Nobody is told when a task needs them and the tab is closed (no web push; the mail channel exists) | Roadmap Phase 7 (#80, #81), not this remodel; the ApprovalCard and Today are built to receive it | — |

Totals: 74 audit findings (59 visible problems, 15 hypotheses or mixed) and 21 code findings, every one placed in a phase except N21, which belongs to roadmap Phase 7.
