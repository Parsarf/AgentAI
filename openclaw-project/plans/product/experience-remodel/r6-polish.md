# Experience remodel R6: visual polish and smoothness

**Status (2026-11-29): READY, NOT STARTED.** The plan is `README.md` (sections 5, 6 and 7, "Frame" and "Owner tools"). Findings: A12, B10, B20, C21, D1, D2, D8,
D9, D13, D14, D15, D17, D18, D20, N12, N14, N19. Decision 2.

R6 runs **alongside R2–R5**, as small pull requests. The tokens and primitives (R6a) come first, so that later phases use them:

| Part | What | When |
|---|---|---|
| R6a | `--border-control`, status weights, type and radius cleanup, `Choice`, `Check`, `Toast` with Undo | with R2 |
| R6b | inline styles out, view transitions, prefetch, the still globe on sign-in | after R2b |
| R6c | Today's cards, Usage, the account menu, the command palette, General's words | after R3 |
| R6d | Settings > Owner (the console rebuilt), the rail (decision 2), the live phone check and its fixes | last |

## Starting point (checked 2026-11-29 on `2b91dd2`)

- **Tokens.** `scripts/tokens/generate.mjs` (with `oklch.mjs`) writes `src/styles/tokens.css`. `npm run build` runs it with `--check`. The radius tokens are
  `--radius-xs`, `-sm`, `-md`, `-lg` and `-pill`. `theme.test.ts` checks contrast. There is no 3:1 edge token for inputs, off switches or the selected segment
  (D14, A7).
- **Literals** (re-run at the start):
  - 34 `font-size` literals (`rg -o 'font-size:\s*[0-9.]+(px|rem|em)' src -g '*.css'`; the README said 30);
  - 62 `border-radius` literals (28 distinct values in the README);
  - 93 inline `style={{…}}` attributes, 77 of them outside `src/gen` and `src/vendor` (N12);
  - 31 bare radio and checkbox inputs (N19).
- **Primitives present:** `ui/Menu`, `ui/Sheet`, `ui/Toggle`, `ui/Field`. Absent: `Choice`, `Check` and a shared Toast. The Mail and Calendar pages keep their own undo
  notices.
- **The rail** (`components/frame/Nav.tsx`): 60 px, labels on hover (`rail-tip`), per `DESIGN.md` "The workspace frame". The Assistant button reuses the logo glyph
  (D13).
  - `SafetyButton` sits in the rail (line 66) and in the phone's More sheet (line 90). It shows only for the owner and granted accounts.
  - The account menu (lines 44–46) has "Reduce motion" and "Sign out" (`I.Out`) (D18).
- **The command palette** (`frame/CommandBar.tsx:108`) placeholder is "Search, or type a command · chats, mail, files" or "· anything" (D17).
- **The owner console** (`components/safety/SafetyDialog.tsx`, `ConsoleParts.tsx`): a terminal costume ("root@lumina: ~" at line 59, `[ON]` / `[OFF]` at 111,
  box-drawing trees), with 18 px targets (D1, D15).
- **Usage** (`pages/Settings.tsx`, `UsageCard`): "This period" with used, last 24 hours and held amounts.
  - `/v1/costs` has `period_limit_microusd` and `period_remaining_microusd` but **no period start or reset date**, and no payer (D8). That is a small server part.
  - **Credits** (`components/Credits.tsx`) carries the OpenMoji credit, which its licence requires word for word ("Keep the sentence exactly as written").
- **General** (`Settings.tsx`) still says "Ultra (generated code in a sandbox) is planned and not available." and "Stops the planet and animations" (D9).
- **Today** (`pages/Home.tsx`, 119 lines): its cards over-promise (B10). R3 has already renamed it Today and added the checklist; R5 has added Follow-ups.
- **The sign-in page** draws the 3D globe (`Globe.tsx`, `Backdrop.tsx`) at once (A12). `AGENTS.md` already allows the static fallback while loading.

## Work

### R6a: tokens and primitives

1. **`--border-control`** in `generate.mjs`: at least 3:1 against `--surface-card` in both themes and in "More contrast". Use it for input edges, off-switch tracks and
   the selected segment's ring (`ui.css` `.input`, `.toggle`, `.seg-item[aria-checked=true]`). `theme.test.ts` gains the 3:1 check.
2. **Status weights:** failed and blocked marks are filled, the same weight as Done (B13). The colours come from the existing tone tokens.
3. **Type and radius:**
   - Map each `font-size` literal to the nearest step of the type scale, and each radius to the five tokens.
   - Where a value has no near token, keep it with a `/* design: … */` reason. `check-design.mjs` gains a rule that rejects new literals outside tokens. The existing
     exceptions list in the same file holds the reasons.
   - Look at the visual baselines after this change, at every width.
4. **`components/ui/Choice.tsx` and `Check.tsx`:** a labelled radio group and checkbox, using `--border-control` and a visible focus ring, each with a test and a
   `LAYOUT.md` row. Replace the 31 bare inputs, starting with the ChooseSheet (R3) and `McpConnections`.
5. **`components/ui/Toast.tsx` with Undo:** one region (`role="status"`, polite), at most one toast at a time with its Undo, 6 s by default and kept while hovered or
   focused. Move the Mail and Calendar undo notices onto it, then use it for Files delete, chat archive and approval decisions.

### R6b: smoothness

6. **Inline styles out:** move the 77 attributes outside `gen/` and `vendor/` to classes. Keep only values computed at run time (a meter's width), each written as a
   CSS variable (`style={{ '--pct': … }}`).
7. **Route cross-fade:** 120 ms with the View Transitions API (`document.startViewTransition`, where supported) on route changes only. Off under Reduce motion. It
   never animates a box that stays in place (`LAYOUT.md` policy 7). The sweep's layout-shift count must stay at zero.
8. **Prefetch on hover and focus:** chats (`/v1/conversations/<id>/messages`), threads (the existing next-thread prefetch, generalised) and task records
   (`/v1/work/<id>`). Start after 80 ms of hover, at most one in flight, and only into the caches those pages already read.
9. **Sign-in page** (A12): draw the still globe (the existing fallback) until the form can be used, then load `Globe.tsx` lazily. Do not load the emoji bundle on the
   sign-in page: check with the build's chunk report that `openmoji` is not in the login chunk.

### R6c: Today, Usage, menus, words

10. **Today** (B10):
    - **Needs you:** ApprovalCards from R4.
    - **Coming up:** meetings and deadlines as two lists.
    - **Unread:** "12,408 unread · newest first", using `Count`. Say only that, until triage exists.
    - **Tasks:** "Nothing running. Tasks you start above show up here. See past tasks".
    - **This month:** "$8.40 of $25 · resets Dec 1".
    - **Follow-ups:** from R5.
    Every card's words come from data it holds; no card says "Nothing today" without a next step.
11. **Usage** (D8):
    - **Server:** `/v1/costs` gains `period_start`, `period_resets_on` and `payer` (`'lumina'` while `open_access` is on, `'subscription'`, or `'own_key'` when the
      account runs on its own model). Find where `period_remaining_microusd` is computed (`rg -n period_remaining platform/`) and return that period's bounds; no new
      storage is expected. Add a platform test.
    - **App:** "This month · Nov 1 – Nov 30 · resets Dec 1 · paid by Lumina (free access)", the limit with alerts at 80%, the biggest tasks, and "Open-source
      acknowledgements" moved to Account. The OpenMoji sentence is kept exactly as written.
12. **The account menu** (D18): Settings, Usage this month, Keyboard shortcuts, Privacy policy, then a separator and **Sign out**. Use a log-out glyph in
    `Icons.tsx`, not an external-link look. "Reduce motion" stays in Settings > General.
13. **The command palette** (D17): each recent with its age (`DateText` relative). Hide empty chats (R4's filter does it at the source). The placeholder is "Search
    chats, mail and files, or type a command". Offer "Open Inbox" only when accounts exist.
14. **General** (D9): delete the Ultra sentence. Reduce motion's hint becomes "Turns off the moving background and animations". Mark settings that belong to this
    device: "Look and feel · on this device".

### R6d: the owner console, the rail, phones

15. **Settings > Owner** (owner only; D1, D2, D15):
    - The console's content, in the app's own style: sections, `Toggle` rows at least 32 px tall, and 8 px between a switch and its explanation.
    - Plain labels. For example, "Let the browser assistant read page text (not just screenshots)" replaces "Show JEV …".
    - Server items are read-only status lines. "Not active yet" replaces `[ON]` for what is not enforced.
    - It keeps every confirmation the console has today.
    - The rail's Safety button goes. A small amber dot on Settings, and one line at the top of Owner, name the protections that guard money or sending while they are
      off. "Safety · 5 off" goes.
    - `SafetyDialog.tsx` and `ConsoleParts.tsx` are deleted once Owner covers them. The `Safety.test.tsx` cases move to the Owner section's test.
    - Granted (non-owner) accounts keep their own switches in Settings > Safety (R3, decision 13).
16. **The rail** (decision 2, D13):
    - At 1280 px and wider, try labels under the icons in a 72 px rail, behind a local flag. Run a 5-person first-click test, with and without labels. Keep what
      wins.
    - If labels win, update `DESIGN.md` "The workspace frame" (60 px, hover labels) and the width classes' docked-zone arithmetic in `layout.ts` in the same PR.
    - The Assistant gets its own glyph, a speech bubble with a spark, in `Icons.tsx`.
    - Either way, update the `DESIGN.md` rail row: Today instead of Home, and no Safety button.
17. **Phones** (B20, C21, D20): first look live on a phone, or the sweep at 390×844 with the test account. The audit only had mock data there. Then:
    - the composer is one row until focused;
    - Inbox search becomes a button under 480 px;
    - Settings opens as a list of sections, each with a back arrow.
    Only fix what the live check shows.

## Tests and checks

- `npm run build`: the token check, the design check (with the new literal rule), the layout check, `tsc` and `vite build`.
- `theme.test.ts`: `--border-control` is at least 3:1 in all three contrast settings and both themes.
- Unit tests for `Choice`, `Check`, `Toast` (Undo, kept while focused, one at a time), the account menu items, the palette placeholder and ages, the Owner section
  (owner only; read-only server lines; confirmations) and the Usage period words.
- `node tests/layout-browser.mjs --full` and `node tests/visual-browser.mjs` after every R6 part. Expect baseline changes from the type, radius and edge work: look
  at each one before approving it. `--approve` is only for a change you meant (`AGENTS.md`).
- The chat checks in `AGENTS.md` after any change to the composer or the transcript: both motion settings, desktop and phone.

## Done when (on getlumina.pro)

- The layout sweep is at zero defects, and the contrast tests pass, `--border-control` included. `rg` finds no new hardcoded colour, font size or radius.
- The owner opens Settings > Owner, which has no terminal costume. The rail has no Safety button. The amber dot appears when a money or sending protection is off.
- A phone check of Today, Chat, Inbox and Settings on the test account shows nothing clipped and the composer at one row.
- The rail decision is recorded with the test's result.

## Decisions this phase needs (README section 11)

- **2. Rail labels at 1280 px and wider** (changes `DESIGN.md` "The workspace frame"). Recommended: try it with a 5-person first-click test, then decide.

## Defaults I will take

- Owner switches keep today's confirmations and audit lines. Only their look and words change.
- The view transition is a progressive enhancement: browsers without the API change routes as today.

## Known before starting

- R6a's type and radius work changes the visual baselines across the app. Land it in its own small PR, so that R2–R5's baseline reviews stay readable.
