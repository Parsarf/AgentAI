# Experience remodel R1: trust and first impression

**Status (2026-11-29): BUILT on branch `experience-r1`; not merged.** The policy text is published text, so the owner reviews its diff before the merge (step 12).
What was built, and where it differs from the plan below, is in "Built" at the end. This file holds what R1 started from (checked in the code and on the server),
the work file by file, the checks, and the owner decisions it needs. The plan is `README.md` (W1, sections 6–8). Findings: A1–A11, D3, and the signed-out half of N20. A12 (the globe on the sign-in page) is R6.

Size: S–M, one pull request. It can ship alone; nothing in R2–R6 depends on it except the contact address (R3 Privacy uses it).

## Starting point (checked 2026-11-29)

- **Release.** Server `/var/lib/agentai-deploy/last` = `origin/main` = `2b91dd2` (PR #107). The local branch `layout-followups` holds uncommitted layout work in
  `Settings.tsx`, `Shell.tsx`, `Chat.tsx`, `Files.tsx`, `Nav.tsx` and the styles. Land or park it before starting, because R1 touches `Settings.tsx`.
- **The front door.** `getlumina.pro` is the Vercel project `platform/deploy/vercel/`. It proxies to `backend.getlumina.pro` (Caddy,
  `platform/deploy/caddy/Caddyfile.getlumina`), which proxies to Django on `127.0.0.1:18800`. A static front page is a Vercel change only: no Caddy or Django route changes.
- **`build.mjs`** (26 lines). With `BACKEND_ORIGIN` set it routes `^/$` to the backend's `/app/`, and `public/index.html` is not copied. That file is a setup page
  titled "AgentAI — Setup in progress". The last route is `{ src: '^/.*$', status: 404 }`, so a wrong address gets Vercel's default 404 (A4). `/privacy` is served
  from `public/privacy.html` in both modes. `/oauth/client-metadata.json` is the public MCP identity, and it must not change.
- **`check.mjs`** asserts the current routing: `/` goes to `…/app/`, and live mode has no `index.html`. Both assertions change in R1.
- **`public/robots.txt`** is `Disallow: /` (A9).
- **Account pages** (Django, `platform/accounts/templates/accounts/`, 12 templates, 19 "AgentAI" strings):
  - `base.html` draws the wordmark "AgentAI" with a teal mark (`#8bdfcd`), a "Private beta" pill and the footer "Invitation-only private beta.". Signed in, it adds a
    portal menu: Overview, Chat, Requests, Usage, Connections, Billing. This is the "Classic view" (D3).
  - `form.html` serves `login`, `recover`, `reset`, `activate` and `mfa`. Its words are "Recover account", "Request instructions", "Complete verification" and
    "Paste the long verification code from your newest AgentAI account email" (A11). Its links go to `/account/` and `/account/login/`, never back to `/app/` (A2).
  - `views.py:128` `account_page` allows `home, login, recover, reset, activate, mfa`. `home` renders the old portal (`home.html`, with `deployment_state`).
- **Mail subjects.** `accounts/services.py:66` sends "AgentAI account verification" and "AgentAI account recovery", with a body pointing to `/account/{page}/`.
  Sign-up and approval mail already say Lumina (`signup.py:104,122,156`; `signup_admin.py:161` "Your Lumina account is ready").
- **Sign-in page** (`lumina/src/pages/Login.tsx`, 75 lines):
  - The labels exist but have the class `sr` (screen readers only), so sighted people see placeholders only (A7).
  - The brand is a `div` reading "LUMINA". There is no h1.
  - The value line is "Sign in to your workspace. Access is by invitation.".
  - The sign-up mode appears only when `GET /v1/signup/config` says `open`. "Forgot your password?" goes to `/account/recover/`.
  - The page uses 14 inline `style={{…}}` attributes.
- **The switch is `open_signups`** (`agentai_platform/switches.py:89`). The plan's README called it `signup`. On the live server
  (`/opt/openclaw-production/feature-switches/switches.json`, 2026-11-29) it has no entry, so it is off.
- **Settings > Account** (`Settings.tsx:102`) has Sign out and "Classic view" (to `/account/`). `POST /auth/revoke-sessions` exists (`views.py:178`). It raises the
  identity's epoch and signs out the current session too, so the honest label is **"Sign out everywhere"** (this device included). "Everywhere else" would need a
  server change. Do not make that change.
- **`lumina/index.html`** has `<title>Lumina</title>` and no icon, description or manifest. Signed in, `lib/useTabSignal.ts` creates an icon link if there is none and
  sets it from `tabIcon(signal)`. Signed out, there is no icon at all (N20).
- **Privacy policy:** `public/privacy.html`, 210 lines (A5, A6).

## Work, file by file

1. **The front page**, `platform/deploy/vercel/public/index.html`, rewritten:
   - A single page with inline CSS and no script. It uses the app's colours, copied from `lumina/src/styles/tokens.css`, because the generator does not reach this folder.
   - The page, top to bottom:
     - The mark, with **Sign in** at top right (to `/app/`).
     - The h1 and the value line from W1.
     - Three blocks with pictures: "Browses for you", "Mail and calendar", "You stay in charge".
     - "How access works", then **Request an invitation** (to `/app/?signup=1`; see step 5).
     - A footer: Privacy · Contact.
   - Pictures: `public/img/*.webp`, at most 120 KB each, with width and height set so nothing moves when they load. Make them from the fixtures
     (`tests/preview_mail.py`, `tests/preview_work.py`). **Never from the live site**: its screenshots show the owner's mail.
   - Keep the setup page as `public/setup.html`, served at `/` only when `BACKEND_ORIGIN` is unset.
2. **`build.mjs`:**
   - Always copy `index.html`, `404.html`, `robots.txt`, `img/`, the icons and the manifest.
   - With a backend, drop the `^/$` → backend route, so `/` falls through to the filesystem (`index.html`). Keep `/account`, `/auth`, `/v1` and `/app` going to the
     backend, unchanged.
   - Replace the last route with `{ src: '^/.*$', dest: '/404.html', status: 404 }`.
3. **`public/404.html`:** the mark, "This page isn't here", **Go to Lumina** (`/app/`) and **Home** (`/`). Same CSS as the front page.
4. **Icons and preview:**
   - `public/favicon.svg` (the spark from `lumina/src/components/Icons.tsx` `Spark`), `favicon.ico` (32 px), `apple-touch-icon.png` (180 px), `site.webmanifest`
     (name "Lumina", theme colour from the tokens) and `og.png` (1200×630: the mark and the value line on the dark globe, made from `lumina/public/earth.jpg`).
   - In `lumina/index.html`: `<link rel="icon" href="/favicon.svg" type="image/svg+xml">`, the apple-touch icon, the manifest, `<meta name="description">` and
     `theme-color`. Vercel serves `/favicon.svg` at the root for every page, `/app/` included. `useTabSignal` then finds this link and swaps its `href`, as today.
   - The front page and `privacy.html` also get `og:title`, `og:description`, `og:image` (an absolute `https://getlumina.pro/og.png`) and `twitter:card`.
5. **Request an invitation** (decision 3):
   - In `Login.tsx`, read `?signup=1` and open the sign-up mode when sign-ups are open.
   - Rename the mode: heading "Request an invitation", button "Request an invitation". Keep the existing explanation, "You will confirm your email, then we approve new
     accounts one by one".
   - The sign-in mode shows "New to Lumina? Request an invitation".
   - When sign-ups are closed, the request link is replaced by "Lumina is in private beta. To ask for an invitation, write to hello@…", using the address from
     decision 10.
6. **Sign-in card** (`Login.tsx`):
   - An h1 "Sign in to Lumina", the value line under it, and visible labels (remove `sr` and keep `htmlFor`). Placeholders move out of the label's role.
   - The footer: Privacy · Contact.
   - Move the 14 inline styles to classes in `styles/app.css` (`.login …`).
   - Field edges use `--border-control`, which R6 adds. If R6 has not landed, use the existing strongest border token and leave a `TODO(R6)` comment.
7. **Account templates** (`base.html`, `form.html`, `result.html`, `activation_error.html`, `csrf_error.html`, and `static/ui.css` for colours):
   - The wordmark becomes "Lumina" with the same spark path as the app, in the app's violet. The title block reads `Lumina`.
   - The footer becomes "Lumina · Privacy (`/privacy`) · Contact".
   - Words, from section 8 of the README:
     - "Reset your password"; the button "Email me a reset code"; "Already have a code? Enter it here".
     - The code page: "Paste the code from the email we sent you. It works for 15 minutes."; the button "Change password".
     - Activation: "Activate your account" / "Activate".
   - The bottom actions become one link: "Back to sign in" (`/app/`).
   - `result.html` after a reset says "Your password is changed." with **Sign in to Lumina** (`/app/`).
8. **The old portal goes** (D3):
   - In `views.py` `account_page`, `home` (`/account/`) redirects with 302 to `/app/settings/account` when signed in, and to `/app/` when not. `login` (GET) redirects to
     `/app/`. The POST `/auth/login` is unchanged.
   - The other portal pages have routes of their own in `accounts/urls.py` (line 24 for `account/chat/`, and lines 92, 93 and 99, inserted at the front of the list).
     Each gets a redirect view, a GET-only route registered ahead of the page view, rather than a change inside `account_page`:
     - `account/chat/` → `/app/chat`;
     - `account/requests/` → `/app/activity`;
     - `account/usage/` → `/app/settings/usage`;
     - `account/connections/` → `/app/settings/access`. R3 renames that one to `/app/settings/connections` and keeps the alias.
     The `v1/…` routes behind those pages are unchanged.
   - **`account/billing/` stays** (restyled by `base.html`), because Stripe checkout and its portal live only there. `billing_checkout` is off. Drop the portal menu
     from `base.html`; billing keeps one "Back to Lumina" link.
   - `home.html` and the portal menu block are then unused. Delete them, and delete their tests' assertions.
9. **Mail subjects** (`services.py:66`): "Activate your Lumina account" and "Your Lumina password reset code". The body names Lumina, the page, the 15 minutes, and
   "If you did not ask for this, ignore this email".
10. **Settings > Account** (`Settings.tsx`):
    - Remove "Classic view".
    - Add **Sign out everywhere**: a confirm dialog (`ui/Sheet`) saying "This signs you out on every device and browser, this one included." Then `POST
      /auth/revoke-sessions` and back to sign-in.
11. **`robots.txt`** (decision 5): `Allow: /$` and `Allow: /privacy`, `Disallow: /app/`, `/account/`, `/auth/`, `/v1/`, `/oauth/`, then `Sitemap:
    https://getlumina.pro/sitemap.xml`. Add `public/sitemap.xml` listing `/` and `/privacy`. Remove `noindex` from the front page; keep it on `404.html` and
    `setup.html`.
12. **Privacy policy** (`public/privacy.html`; A5, A6, A10):
    - One paragraph on mail and calendar that matches the live switches: read by default; send, organize and change events only with the customer's approval each time,
      since `mail_calendar_writes` is on.
    - A short version of five or six lines at the top, a contents list, `id`s on every heading, lines at most 70 characters (`max-width: 70ch`), a closing contact
      section and the footer.
    - The policy is published text. Show the owner the diff before merging, as for PRs #74 and #81.

## Tests and checks

- `node platform/deploy/vercel/check.mjs`, updated:
  - `/` serves `/index.html` in both modes, and `index.html` exists in live mode.
  - `/app/`, `/account/…`, `/auth/…` and `/v1/…` still go to the backend.
  - An unknown path gets `/404.html` with status 404.
  - `robots.txt` allows `/` and `/privacy` and disallows the four prefixes.
  - The icons, the manifest and `og.png` exist in the output. The privacy and OAuth identity checks are unchanged.
- Django (`platform/accounts/test_*.py`): grep for "AgentAI", "Recover account", "Request instructions", "Complete verification" and the two mail subjects, and update
  those assertions. Add:
  - A test that renders every account template and finds no "AgentAI".
  - `/account/` redirects signed in and signed out.
  - `/account/billing/` still answers.
  - The recovery mail subject.
  Run `manage.py test accounts` (about 4 minutes; command in `CLAUDE.local.md`).
- App:
  - `Login` unit test: visible labels, one h1, the request link only when sign-ups are open, `?signup=1` opens the request form, closed sign-ups show the contact
    line.
  - `Settings.test.tsx`: no Classic view, and Sign out everywhere asks first.
  - `npm run build`, then `node tests/layout-browser.mjs --full` and `node tests/visual-browser.mjs`. The `login` scenario exists; add `login-request`,
    `login-sent` and `login-pending` to `tests/layout/scenarios.mjs`. Approve the new login baselines only after looking at them.
- Static pages: open `index.html`, `404.html` and `privacy.html` at 390, 768 and 1440 px, at 200% zoom and 150% text. Check that nothing is clipped, that no page
  scrolls sideways, and that the contrast is at least 4.5:1 for text and 3:1 for edges.

## Done when (checked on getlumina.pro after the deploy)

- `curl -sI https://getlumina.pro/` returns 200 and the front page. `/app/` signs in. `/nothing-here` returns 404 with the branded page. `/robots.txt` and
  `/sitemap.xml` are the new ones.
- The browser tab shows the spark on the front page, the sign-in page and inside the app. A link pasted into a chat or social app shows the preview card. Check with
  the platforms' own preview validators, or read the `og:` tags with `curl`.
- A full reset on the test account: Forgot your password → the mail subject says Lumina → the code → "Your password is changed." → Sign in to Lumina → `/app/`. Every
  page says Lumina, and every page has a way back to `/app/`.
- `/account/` signed in lands on Settings > Account. Sign out everywhere signs out a second browser.
- With `open_signups` on (decision 3): "Request an invitation" → "Check your email" → confirm → "Email confirmed, waiting for approval". Approve with
  `manage.py signup_admin approve` and the approval mail arrives. Use a throwaway address and decline it afterwards, or approve it into the test pool.
- The 5-second test (README section 12): run it on the current page before the merge and on the new page after it.

## Decisions this phase needs (README section 11)

- **3. Open sign-up as "Request an invitation"** (turns `open_signups` on). Recommended: yes. If no, the page ships with the contact line instead.
- **4. Google verification for Gmail scopes.** If it is planned, this front page is the homepage Google asks for. It needs the privacy link and a description of what
  the app does with Google data: both are in step 12.
- **5. Search engines.** Recommended: allow `/` and `/privacy` only.
- **10. Contact addresses** `hello@` and `privacy@` on the domain, forwarding to the current inbox. This is the owner's DNS or mail-host step; I cannot see where the
  domain's mail is hosted. Until they exist, the pages keep today's contact address.
- **The policy text diff** (step 12), before it is published.

## Defaults I will take (not questions)

- "Sign out everywhere" signs out this device too, as the existing route does.
- `account/billing/` stays as a restyled Django page until billing exists in the app.
- The front page has no analytics and no script. "Sign in" always goes to `/app/`, which opens the app directly for someone already signed in.
- No new security headers on routes that go to the backend: Django sets its own, and a Vercel route header could override them.

## Known before starting

- `lib/path.ts` `canonical()` moves a root-mounted app to `/app/`. With `/` static it no longer runs for `/`, and it stays correct for every other path.
- The Vercel project builds from GitHub on merge, and the server deploys on merge too (memory: deploy pipeline facts). The front page is live as soon as the merge's
  Vercel build finishes, before the server deploy. The two halves do not depend on each other.
- The repository is public. Do not commit pictures or text taken from the live, signed-in site.

## Built (2026-11-29, branch `experience-r1`)

Every step above is built, with these differences, all found while building:

- **`/account/login/` stays a working page (200)**, in Lumina's look, and sends people to `/app/` after signing in. The release's own probe
  (`platform/deploy/release.py` `PROBES`) and `tests/check_account_http.py` load it and expect 200. The deploy program updates itself only from the next deploy,
  so a redirect would fail this deploy's probe and roll it back. Nothing in the product links to it any more.
- **The whole old portal is gone, not only `home.html`:** the chat, requests, usage and connections pages, their page views (`chat.chat_page`, `requests.page`,
  the `page=True` branches of `usage.usage` and `connections.connections`) and their tests. Their addresses redirect (`views.PORTAL_MOVED`); their forms posted to
  `/v1/…` routes, which are unchanged. The overview held the only Telegram linking UI. Telegram is not configured on the server (no bot token), so nothing live
  is lost, but Phase 7 needs Telegram linking in the app.
- **A reset or an activation ends on "Your password is set"** with **Sign in to Lumina** (a new form result, `password`), instead of a silent redirect.
- **The front page's three pictures are drawn in its HTML** (the approval card and three icons), as on the concept screen, instead of `.webp` screenshots: no image
  files, nothing private can leak into the public repository.
- **Contact** links go to `/privacy#contact` (the policy's new closing section), until decision 10 gives `hello@` and `privacy@`.
- **Vercel previews show the front page:** `/` is the front page in both modes; without a backend the setup note is at `/setup`.
- **The privacy policy** keeps its eleven-line short version (several lines hold statements `privacy/facts.json` requires). It gains a contents list, an `id` on
  every heading, 70-character lines, a closing Contact section, a footer and Open Graph tags. The contradiction (A5) is fixed in the short version and in the
  Google and Microsoft lines. `facts.json` has `policy_updated` 2026-11-29 and a `review_log` line; `tests/test_privacy_policy.py` now allows links within the
  site (`#…`, `/…`) and still refuses anything from another host.
- **Layout scenarios:** `login-request` (form, sent) and `login-badlink` instead of `login-pending`, which needs a real confirmation code. The mail fixture turns
  `open_signups` on. Every control on the sign-in card is a 44 px target.
- **Mail:** "Your Lumina password reset code" and "Activate your Lumina account", with the 15 minutes, single use, and "If you did not ask for this, ignore this
  email".

Checked: `check.mjs`; the policy tests; `manage.py test accounts`; `npx tsc`, `npx vitest run` (708) and `npm run build`; the layout sweep `--full` on the sign-in
states and Settings > Account (110 states, no errors, no warnings); `visual-browser.mjs` (only the two sign-in states changed; their macOS baselines approved after
looking; the Linux ones come from CI); the static pages at 390, 768, 1440, 200% zoom and 150% text (no sideways scroll, nothing clipped).

Still to do after the merge: the "Done when" checks on getlumina.pro, a full password reset on the test account, and turning on `open_signups` if the owner takes
decision 3.

