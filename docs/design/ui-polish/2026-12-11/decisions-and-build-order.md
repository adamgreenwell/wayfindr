# Wayfindr UI polish: decisions and build order

Date: 2026-12-11
Status: 42 decisions, all decided by Adam on 2026-12-11. Nothing is built yet.
Visual record: the Penpot file, pages `00 · Foundations` to `08 · Widget`. Each page holds the mocks and a decision log that records what lost and why.
Walked against: the live instance at wayfindr.on-forge.com (v1.7.x) and `packages/design-tokens/tokens.json`.

This is a draft for the owner to edit. It proposes an order; it does not decide the release, version or branch names.

## What the walk found

The token system from ADR 0014 is sound, and the shell (rail, top bar, command bar) uses it. Most content does not. `.panel`, `.section`, `.field` and `.button` predate the tokens and hardcode their own radii, heights and spacing, so every page shows two generations side by side. The same split shows up as three list designs, two tab designs, two link styles and two navigation models for settings.

Almost every decision below is "make the older component follow the rule the newer one already follows".

## How to ship it

ADR 0014 §7 set the precedent: one coordinated visual release, built from ordered PRs into an integration branch (`release/0.6.0-ui`, merged as #729). The same shape fits here, because every screen changes and operators have to explain it to their agents once, not eight times.

Each phase below is sized to be one reviewable PR, or a short stack.

## Build order

### Phase 1. Tokens and primitives

Decisions: D01, D02, D03, D04, D05, D09, D10, D11, D33.

- `packages/design-tokens/tokens.json`: add `rule-control` (light `#85898C`, dark `#6E7377`; both about 3.5:1 on their surface). Consider adding the two control heights (32 and 40) as structure tokens so they stop being literals.
- Run `make design-tokens`, commit `tokens.json` and both regenerated blocks, and let `make design-tokens-test` confirm them.
- `apps/server/resources/views/components/layouts/app.blade.php` (the inline stylesheet): move `.panel`, `.section`, `.field`, `.button` to `--wf-radius`, the 4px spacing scale and the two control heights. Add a visual rule for `[aria-invalid]`. Turn `.status-message` and `.field-error` into the signal rail block. Turn `.readiness-status` from a pill into a dot and a word, with "ready" on `signal-go` instead of brand. Make `.text-link` the single link style.
- This phase is mostly CSS, which is why it goes first. The classes it touches are used widely: `.section` in 71 view files, `.button` in 71, `.field` in 62, `.readiness-status` in 37, `.text-link` in 31.

Check: the whole suite, then light and dark at 1440 and 390 wide on sign-in, the dashboard, one queue, one conversation and site settings. Expect things to look half-finished between this phase and the later ones; that is what the integration branch is for.

### Phase 2. Sign-in

Decisions: D06, D07, D08 (and D04 seen in use).

- `auth/login.blade.php`, plus `forgot-password`, `reset-password`, `two-factor-challenge` and `errors/429`, which share `.panel`.
- New: a bookmarkable SSO step, and hiding the SSO button when no account has an enabled connection.
- Copy changes ("Sign in", "Forgot password?", "Account"). `AgentAuthenticationTest` asserts the string "Agent Login".
- Sign-in strings are hardcoded English today while the two-factor page uses language keys. Worth deciding whether to extract them while the file is open.

Small and self-contained, so it makes a good first proof that phase 1 landed.

### Phase 3. Lists

Decisions: D15 to D21, D28, D29, D31, D32, D35.

- `agent/conversations/index.blade.php`, `agent/tickets/index.blade.php`, `agent/visitors/index.blade.php`, `agent/alerts/index.blade.php`, `agent/sites/index.blade.php`. The `wf-queue` table appears in 9 view files.
- Keep the row hooks the scripts depend on: `data-agent-shortcut-row`, `data-agent-shortcut-open`, `data-queue-bulk-row` and the select inputs.
- Lanes change (D21, D29). Old lane URLs such as `?conversation_presence=active` and the ticket status and assignee combinations should keep working as filters.
- Alerts loses its per-alert explanation and becomes rows (D32). The page is renamed "Alerts" (D35).
- `AgentNotificationTest` asserts the string "Alert center".

### Phase 4. Dashboard

Decisions: D12, D13, D14, D38.

- `agent/dashboard.blade.php` (201 lines). Tiles, one Next steps card, readiness rows.
- D14 needs a role check: non-operators get one line about instance checks.
- `AgentDashboardManagementTest` asserts "Conversation next steps" and "Support queues"; `AgentSupportQueueRoutesTest` asserts "Support queues".

### Phase 5. Conversation and ticket pages

Decisions: D22 to D27, D30.

- `agent/conversations/show.blade.php` (2,384 lines) and its partials (`chat-workspace`, `assist-rail`, `draft-refinement`, `message-list`, and the script partials), then `agent/tickets/show.blade.php`.
- This is the riskiest phase. The page carries a lot of script bound to its markup: Assist preparation and polling, draft refinement, feedback, live updates.
- D23 (docked composer) has to respect the existing rule that the Assist rail moves above the conversation at 1,100px and below.
- D24 folds the AI disclosure. The wording must stay exactly as it is and one click away (ADR 0004, `docs/product/ai-support-assist-rail.md`).
- D27 changes behaviour, not just looks: a closed conversation no longer offers the composer.
- The Assist rail's structure is settled (#1171) and does not change. Only its controls move onto the system.

### Phase 6. Settings

Decisions: D36, D37, D38.

- `agent/sites/show.blade.php` splits into five pages; `components/layouts/site.blade.php` gains the sidebar entries. `agent/profile/show.blade.php` splits into three.
- Redirects: links to sections of the old page use `#fragments`, which never reach the server. The old Settings URL needs a small script that maps each old fragment to its new page.
- `SiteAgentAccessTest` asserts the string "Site map"; `AgentProfileTest` and `AgentAppShellTest` assert "Agent profile" (renamed by D35). `docs/product/accounts-and-roles.md` is one of the six documents under test; grep before editing.
- Account, Operator and the Sites list need no new decisions here. They pick up phases 1 and 3.

### Phase 7. Reports

Decision: D34.

- `agent/reports/index.blade.php` and its partials; the `.chart` rules in the layout stylesheet.
- Update `docs/development/typography.md`, which currently records that long charts overflow and open on the latest days.

### Phase 8. Widget

Decisions: D39, D40, D41, D42.

- `packages/widget-js/src/wayfindr-widget.js`, the CSS strings around lines 8950 to 9130. Today: 14 uses of `6px`, 7 of `999px`, 3 of `8px`, and one of `var(--wf-radius)`.
- D40: the panel's top stripe and the proactive message's edge read `--wf-site-accent`. Both move to the accent (`--wf-brand`).
- D42: before changing message sides, send one test message through the tester and confirm how the widget renders today. The finding came from the stylesheet, not from a live message.
- Run `npm run build` from `packages/widget-js` and commit `dist/` with the source. Run `node --test` and `npm run test:dist` from that directory.
- ADR 0014 asks for live validation on a real site before a widget change ships, because visitors never agreed to run Wayfindr.
- Add a note to ADR 0014 §3, which this reverses in part.

## Things that cut across phases

- **Translations.** Copy changes in D06, D08, D32, D35 and D41 need German and Italian updates alongside English, and have to pass the dashboard-language guards.
- **Documents under test.** Six shipped documents are asserted by tests. Grep before editing any of them.
- **Dark mode and phone width.** Check both in every phase. On the live site the walk only looked at dark mode on sign-in and the dashboard, and at phone width on the same two pages.
- **Records to update when this ships.** `typography.md` (D34), ADR 0014 §3 (D40), and a changelog entry with screenshots for operators to forward.

## Not covered by the walk

Top-level pages were walked. These were not opened: the sub-pages under Account and Operator, the Cobrowse and Visitor tabs on a conversation, the ticket's other tabs, visitor detail, site Status and Proactive messages, password reset and two-factor screens, emails, setup and onboarding, and error pages. The system decisions should carry to all of them. None of them has been looked at.

## Decision index

| # | Decision | Phase |
|---|---|---|
| D01 | 2px token radius everywhere | 1 |
| D02 | Form fields and form buttons are 40px | 1 |
| D03 | New `rule-control` token for control edges | 1 |
| D04 | Feedback is a signal rail block; invalid fields get a red edge | 1 |
| D05 | Spacing snaps to the 4px scale | 1 |
| D06 | Sign-in shows the mark; heading is "Sign in" | 2 |
| D07 | SSO is a secondary button with its own step | 2 |
| D08 | "Forgot password?" on the password row; the tenant is "Account" | 2 |
| D09 | Content cards take the shell's values | 1 |
| D10 | Two control heights: 32 compact, 40 on forms | 1 |
| D11 | Status is a dot and a word in signal colours | 1 |
| D12 | Dashboard queue counts are figures in two tiles | 4 |
| D13 | One Next steps card with two groups | 4 |
| D14 | Readiness shows only what needs someone | 4 |
| D15 | Queues fit their container: seven columns | 3 |
| D16 | One line per row, 40px | 3 |
| D17 | Support code in its own mono column; Copy on hover | 3 |
| D18 | Site shown once: rail plus name | 3 |
| D19 | One Status column; signals only on open work | 3 |
| D20 | One filter line; bulk bar appears on selection | 3 |
| D21 | Lanes are work states only; zero counts hide | 3 |
| D22 | Conversation context is a strip under the title | 5 |
| D23 | Composer docks and stays on screen | 5 |
| D24 | Composer keeps one tool row; explanations fold, wording unchanged | 5 |
| D25 | One tab style: ink, like lanes | 5 |
| D26 | Read receipts muted; Messages header removed | 5 |
| D27 | Closed conversations show "Reopen to reply", not a composer | 5 |
| D28 | Tickets use the conversations queue pattern | 3 |
| D29 | One lane row of next steps; assignee is a dropdown | 3 |
| D30 | Ticket detail uses the conversation layout | 5 |
| D31 | Every list uses the queue pattern | 3 |
| D32 | Alerts become one-line rows | 3 |
| D33 | One link style; row titles ink, actions teal | 1 |
| D34 | Reports: filter line; charts fit; ink bars | 7 |
| D35 | One name per page; subtitles only when useful | 3 |
| D36 | Settings sections are two columns; fields up to 560px | 6 |
| D37 | Long settings pages split into sidebar pages | 6 |
| D38 | Summary cells hold a label and a figure | 4, 6 |
| D39 | Widget uses 2px corners, launcher included | 8 |
| D40 | Visitors see one colour, the operator's accent | 8 |
| D41 | Widget: 600 weight, line icons, one greeting | 8 |
| D42 | Visitor's own messages sit on the right | 8 |
