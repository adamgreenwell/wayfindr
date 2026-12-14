@props([
    'title' => config('app.name', 'Wayfindr'),
    // A document title that is the USER's words -- an article's title, a
    // conversation's subject -- is not the dashboard's language. Pass '' for
    // HTML's "unknown"; leave null when the title is our own copy.
    //
    // `lang` is a global attribute and applies to `<title>` like anything else.
    // Support in assistive technology is uneven, but the alternative is a
    // document title that positively claims the wrong language, which is worse
    // than one that declines to say.
    'titleLang' => null,
    'agent' => null,
    'account' => null,
    // A deeper crumb for surfaces that have their own sections, so the bar can
    // say "Operator > Backups" rather than stopping at the rail item.
    'crumb' => null,
    // One sidebar that changes with where you are. A surface with sections of
    // its own -- the account, the operator console, one site -- hands the rail
    // its sections and the rail shows those INSTEAD of the product's, with a
    // way back up one level. Two sidebars side by side left the page body
    // ~600px wide at 1100px and made the reader work out which column was
    // which. Shape:
    //
    //   label    the nav's accessible name ("Account sections")
    //   title    what you are inside ("Account", or a site's name)
    //   titleLang  '' when the title is the user's words, as a site name is
    //   icon     an icon name for the title
    //   color    optional CSS variable carrying the object's wayfinding colour
    //   back     ['href' => ..., 'label' => ...], the level above
    //   groups   list of ['label' => ?string, 'sections' => list of
    //            ['label' => ..., 'href' => ..., 'active' => bool]]
    'context' => null,
])

<!DOCTYPE html>
{{-- The whole document's language.

     This was split for a while: the root stated the SHELL's language and
     `<main>` the page's, because the shell was English inside pages that were
     not. The shell is extracted now, so on a surface that has been extracted
     every word here is the agent's language, and on one that has not the locale
     is English and so is everything -- see DashboardLanguage::EXTRACTED_ROUTES.
     There is no longer a mixed document to describe, so there is one attribute
     again.

     The recorded exceptions still carry their own `lang`: they are English
     inside German pages by design, and they say so. --}}
<html lang="{{ str_replace('_', '-', app()->getLocale()) }}">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    {{-- Built inline so a title with no language declaration renders exactly
         `<title>`, not `<title >`. Only the attribute is unescaped; its value
         is escaped on the way in. --}}
    <title{!! $titleLang !== null ? ' lang="'.e(str_replace('_', '-', $titleLang)).'"' : '' !!}>{{ $title }}</title>
    <link rel="icon" href="{{ asset('favicon.ico') }}" data-agent-alert-favicon>
    <script>
        (function () {
            try {
                var stored = localStorage.getItem('wayfindr:theme');

                if (stored === 'light' || stored === 'dark') {
                    document.documentElement.setAttribute('data-wf-theme', stored);
                }
            } catch (error) {
                // Private mode and blocked storage both throw here. Falling
                // through leaves the OS preference in charge, which is the
                // right answer when we cannot remember a choice.
            }
        })();
    </script>
    <style>
        /* IBM Plex, served from this install (ADR 0014). Never a third-party
           request: Wayfindr runs on localhost, bare IPs and air-gapped networks,
           where a CDN font does not fail loudly -- it silently renders the system
           stack. Provenance and hashes: public/fonts/README.md.

           `swap` because an agent reading a queue must not wait on a typeface.
           These faces are declared but unused until the shell consumes
           --wf-font-*, and a declared-but-unused @font-face is never fetched. */
        @font-face {
            font-family: 'IBM Plex Sans';
            src: url('{{ asset('fonts/IBMPlexSans-Regular.woff2') }}') format('woff2');
            font-weight: 400;
            font-style: normal;
            font-display: swap;
        }

        @font-face {
            font-family: 'IBM Plex Sans';
            src: url('{{ asset('fonts/IBMPlexSans-Medium.woff2') }}') format('woff2');
            font-weight: 500;
            font-style: normal;
            font-display: swap;
        }

        @font-face {
            font-family: 'IBM Plex Sans';
            src: url('{{ asset('fonts/IBMPlexSans-SemiBold.woff2') }}') format('woff2');
            font-weight: 600;
            font-style: normal;
            font-display: swap;
        }

        @font-face {
            font-family: 'IBM Plex Sans Condensed';
            src: url('{{ asset('fonts/IBMPlexSansCondensed-SemiBold.woff2') }}') format('woff2');
            font-weight: 600;
            font-style: normal;
            font-display: swap;
        }

        @font-face {
            font-family: 'IBM Plex Mono';
            src: url('{{ asset('fonts/IBMPlexMono-Regular.woff2') }}') format('woff2');
            font-weight: 400;
            font-style: normal;
            font-display: swap;
        }

        @font-face {
            font-family: 'IBM Plex Mono';
            src: url('{{ asset('fonts/IBMPlexMono-Medium.woff2') }}') format('woff2');
            font-weight: 500;
            font-style: normal;
            font-display: swap;
        }

        /* wayfindr:tokens:start */
        /* Generated from packages/design-tokens/tokens.json by scripts/generate-design-tokens.php. Do not edit by hand -- run `make design-tokens`. */
        :root {
            --wf-paper: #F1F1EE;
            --wf-surface: #FFFFFF;
            --wf-surface-2: #E9E9E4;
            --wf-ink: #16181A;
            --wf-ink-invert: var(--wf-brand-ink-configured,#F1F1EE);
            --wf-muted: #63676A;
            --wf-rule: #DCDCD6;
            --wf-rule-firm: #C4C4BD;
            --wf-rule-control: #85898C;
            --wf-brand: var(--wf-brand-configured,#0D6F68);
            --wf-signal-rest: #8C9194;
            --wf-signal-go: #1E7A4C;
            --wf-signal-hold: #C98A06;
            --wf-signal-stop: #C3352B;
            --wf-site-red: #C3352B;
            --wf-site-blue: #2D4EA2;
            --wf-site-ochre: #C98A06;
            --wf-site-pine: #1E7A4C;
            --wf-site-violet: #6B4E9B;
            --wf-site-rust: #B5542A;
            --wf-font-sans: "IBM Plex Sans", ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
            --wf-font-cond: "IBM Plex Sans Condensed", "IBM Plex Sans", ui-sans-serif, system-ui, sans-serif;
            --wf-font-mono: "IBM Plex Mono", ui-monospace, "SF Mono", Menlo, Consolas, monospace;
            --wf-text-display: 1.75rem;
            --wf-text-title: 1.125rem;
            --wf-text-body: 0.97rem;
            --wf-text-ui: 0.875rem;
            --wf-text-small: 0.8125rem;
            --wf-text-label: 0.75rem;
            --wf-text-micro: 0.6875rem;
            --wf-text-code: 0.86rem;
            --wf-space-1: 4px;
            --wf-space-2: 8px;
            --wf-space-3: 12px;
            --wf-space-4: 16px;
            --wf-space-5: 24px;
            --wf-space-6: 32px;
            --wf-space-7: 48px;
            --wf-radius: 2px;
            --wf-radius-full: 999px;
            --wf-border: 1px;
            --wf-rail: 3px;
            --wf-row-min: 34px;
            --wf-control-compact: 32px;
            --wf-control-form: 40px;
        }

        @media (prefers-color-scheme: dark) {
            :root:not([data-wf-theme="light"]) {
                --wf-paper: #141517;
                --wf-surface: #1B1D20;
                --wf-surface-2: #24272A;
                --wf-ink: #ECECE8;
                --wf-ink-invert: var(--wf-brand-ink-configured-dark,#16181A);
                --wf-muted: #9BA0A3;
                --wf-rule: #2E3134;
                --wf-rule-firm: #3D4145;
                --wf-rule-control: #6E7377;
                --wf-brand: var(--wf-brand-configured-dark,#3FA69D);
                --wf-signal-rest: #7E8386;
                --wf-signal-go: #4CA97A;
                --wf-signal-hold: #E0A72A;
                --wf-signal-stop: #E2685C;
                --wf-site-red: #D54C43;
                --wf-site-blue: #5578D0;
                --wf-site-ochre: #A57105;
                --wf-site-pine: #238C57;
                --wf-site-violet: #896EB6;
                --wf-site-rust: #C65C2E;
            }
        }

        :root[data-wf-theme="dark"] {
            --wf-paper: #141517;
            --wf-surface: #1B1D20;
            --wf-surface-2: #24272A;
            --wf-ink: #ECECE8;
            --wf-ink-invert: var(--wf-brand-ink-configured-dark,#16181A);
            --wf-muted: #9BA0A3;
            --wf-rule: #2E3134;
            --wf-rule-firm: #3D4145;
            --wf-rule-control: #6E7377;
            --wf-brand: var(--wf-brand-configured-dark,#3FA69D);
            --wf-signal-rest: #7E8386;
            --wf-signal-go: #4CA97A;
            --wf-signal-hold: #E0A72A;
            --wf-signal-stop: #E2685C;
            --wf-site-red: #D54C43;
            --wf-site-blue: #5578D0;
            --wf-site-ochre: #A57105;
            --wf-site-pine: #238C57;
            --wf-site-violet: #896EB6;
            --wf-site-rust: #C65C2E;
        }
        /* wayfindr:tokens:end */
        /* The legacy palette, repointed at the tokens above (ADR 0014).
           The ~140 hand-rolled classes below still name --bg, --surface,
           --accent and so on. Rebinding them in one place moves the whole
           application onto the new palette and into dark mode without
           touching those classes, which the later steps rewrite anyway.

           --accent stays the brand hue here because the legacy components use
           it for tints, focus rings and selected states, where a hue still
           carries meaning. Primary BUTTONS move to ink below, which is the
           change that actually reads. */
        :root {
            /* Both, so "Auto" hands native controls to the OS. The explicit
               choices below pin it, or a dark-mode agent choosing Light keeps
               dark scrollbars and select popups. */
            color-scheme: light dark;
            --bg: var(--wf-paper);
            --surface: var(--wf-surface);
            --surface-muted: var(--wf-surface-2);
            --text: var(--wf-ink);
            --muted: var(--wf-muted);
            --border: var(--wf-rule);
            --accent: var(--wf-brand);
            --accent-strong: var(--wf-brand);
            --danger: var(--wf-signal-stop);
        }

        /* An explicit choice must pin the native controls too, or an agent on a
           dark OS who picks Light keeps dark scrollbars, checkboxes and select
           popups -- the exact case the toggle exists for. */
        :root[data-wf-theme="light"] {
            color-scheme: light;
        }

        :root[data-wf-theme="dark"] {
            color-scheme: dark;
        }

        * {
            box-sizing: border-box;
        }

        body {
            margin: 0;
            background: var(--bg);
            color: var(--text);
            font-family: var(--wf-font-sans);
            font-size: var(--wf-text-body);
            line-height: 1.5;
        }

        /* The vendored Sans family stops at 600. Headings and emphasis use
           that real face rather than the browser's default bold weight. */
        h1,
        h2,
        h3,
        h4,
        h5,
        h6,
        b,
        strong {
            font-weight: 600;
        }

        a {
            color: var(--accent-strong);
        }

        button,
        input,
        select,
        textarea {
            font: inherit;
        }

        /* ── Application shell (ADR 0014) ────────────────────────────────
           A persistent rail and a fixed frame, rather than a centred document.
           The rail is zoned -- daily work at the top, configuration and
           identity pinned to the bottom -- so "Conversations" and "Operator"
           stop ranking equally, which is what nine identical pills did. */

        .wf-app {
            display: grid;
            grid-template-columns: 236px minmax(0, 1fr);
            min-height: 100vh;
        }

        .wf-rail {
            display: flex;
            flex-direction: column;
            gap: var(--wf-space-5);
            padding: var(--wf-space-4) 0;
            background: var(--wf-surface);
            border-right: var(--wf-border) solid var(--wf-rule);
            position: sticky;
            top: 0;
            height: 100vh;
            overflow-y: auto;
        }

        .wf-mark {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 0 var(--wf-space-4);
            color: var(--wf-ink);
            text-decoration: none;
        }

        /* Three flat planes. The brand mark is the one place these hues appear
           without carrying data, and it is deliberately small. */
        .wf-mark-planes {
            display: flex;
            flex: none;
        }

        .wf-mark-planes i {
            display: block;
            width: 7px;
            height: 18px;
        }

        .wf-mark-planes i:nth-child(1) { background: var(--wf-site-red); }
        .wf-mark-planes i:nth-child(2) { background: var(--wf-site-ochre); }
        .wf-mark-planes i:nth-child(3) { background: var(--wf-brand); }

        .wf-mark-name {
            font-family: var(--wf-font-mono);
            font-size: var(--wf-text-micro);
            font-weight: 500;
            letter-spacing: 0.14em;
            text-transform: uppercase;
        }

        .wf-nav {
            display: flex;
            flex-direction: column;
            gap: 1px;
            padding: 0 var(--wf-space-2);
        }

        .wf-nav-heading {
            font-family: var(--wf-font-cond);
            font-size: var(--wf-text-micro);
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: var(--wf-muted);
            padding: var(--wf-space-2) var(--wf-space-3) var(--wf-space-1);
            margin: 0;
        }

        .wf-nav-link {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 7px var(--wf-space-3);
            border-radius: var(--wf-radius);
            color: var(--wf-muted);
            font-size: var(--wf-text-ui);
            font-weight: 500;
            text-decoration: none;
        }

        .wf-nav-link:hover {
            background: var(--wf-surface-2);
            color: var(--wf-ink);
        }

        .wf-nav-link[aria-current="page"] {
            background: var(--wf-surface-2);
            color: var(--wf-ink);
            font-weight: 600;
            box-shadow: inset var(--wf-rail) 0 0 var(--wf-brand);
        }

        .wf-nav-link:focus-visible,
        .wf-mark:focus-visible,
        .wf-identity:focus-visible {
            outline: 2px solid var(--wf-brand);
            outline-offset: -2px;
        }

        .wf-icon {
            display: block;
            flex: none;
        }

        .wf-rail-foot {
            margin-top: auto;
            display: flex;
            flex-direction: column;
            gap: var(--wf-space-3);
        }

        .wf-theme {
            display: flex;
            gap: 1px;
            margin: 0 var(--wf-space-3);
            border: var(--wf-border) solid var(--wf-rule-control);
            border-radius: var(--wf-radius);
            overflow: hidden;
        }

        .wf-theme button {
            flex: 1;
            appearance: none;
            border: 0;
            background: var(--wf-surface);
            color: var(--wf-muted);
            font-family: var(--wf-font-cond);
            font-size: var(--wf-text-micro);
            font-weight: 600;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            padding: 5px 0;
            cursor: pointer;
        }

        .wf-theme button:hover {
            color: var(--wf-ink);
        }

        .wf-theme button[aria-pressed="true"] {
            background: var(--wf-ink);
            color: var(--wf-ink-invert);
        }

        .wf-identity {
            display: flex;
            flex-direction: column;
            gap: 1px;
            padding: var(--wf-space-2) var(--wf-space-3);
            margin: 0 var(--wf-space-2);
            border-radius: var(--wf-radius);
            text-decoration: none;
            min-width: 0;
        }

        .wf-identity:hover {
            background: var(--wf-surface-2);
        }

        .wf-identity-name {
            font-size: var(--wf-text-small);
            font-weight: 600;
            color: var(--wf-ink);
        }

        .wf-identity-sub {
            font-size: var(--wf-text-label);
            color: var(--wf-muted);
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        .wf-signout {
            margin: 0 var(--wf-space-2);
        }

        .wf-signout button {
            width: 100%;
            appearance: none;
            border: var(--wf-border) solid var(--wf-rule-control);
            border-radius: var(--wf-radius);
            background: transparent;
            color: var(--wf-muted);
            font-size: var(--wf-text-label);
            font-weight: 500;
            padding: 6px 0;
            cursor: pointer;
        }

        .wf-signout button:hover {
            color: var(--wf-ink);
            border-color: var(--wf-ink);
        }

        .wf-main {
            display: flex;
            flex-direction: column;
            min-width: 0;
        }

        /* Location lives here; navigation lives in the rail. Two jobs, two
           places -- the old topbar did both and did neither well. */
        .wf-topbar {
            display: flex;
            align-items: center;
            gap: var(--wf-space-4);
            min-height: 52px;
            padding: 0 var(--wf-space-5);
            background: var(--wf-surface);
            border-bottom: var(--wf-border) solid var(--wf-rule);
            position: sticky;
            top: 0;
            z-index: 5;
        }

        .wf-crumbs {
            display: flex;
            align-items: center;
            gap: 7px;
            min-width: 0;
            font-size: var(--wf-text-ui);
            color: var(--wf-muted);
        }

        .wf-crumbs a {
            color: var(--wf-muted);
            text-decoration: none;
        }

        .wf-crumbs a:hover {
            color: var(--wf-ink);
        }

        .wf-crumb-current {
            color: var(--wf-ink);
            font-weight: 600;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        .wf-topbar-search {
            margin-left: auto;
            display: flex;
            gap: var(--wf-space-2);
            align-items: center;
        }

        .wf-topbar-search input {
            width: 232px;
            max-width: 40vw;
            border: var(--wf-border) solid var(--wf-rule-control);
            border-radius: var(--wf-radius);
            background: var(--wf-paper);
            color: var(--wf-ink);
            min-height: var(--wf-control-compact);
            padding: calc((var(--wf-control-compact) - 1.5em - 2 * var(--wf-border)) / 2) var(--wf-space-2);
            line-height: 1.5;
            font-size: var(--wf-text-small);
        }

        .wf-topbar-search input:focus {
            outline: 2px solid var(--wf-brand);
            outline-offset: -1px;
        }

        .wf-topbar-search button {
            appearance: none;
            border: var(--wf-border) solid var(--wf-rule-control);
            border-radius: var(--wf-radius);
            background: transparent;
            color: var(--wf-muted);
            font-size: var(--wf-text-small);
            font-weight: 500;
            min-height: var(--wf-control-compact);
            padding: 0 var(--wf-space-3);
            cursor: pointer;
        }

        .wf-topbar-search button:hover {
            color: var(--wf-ink);
            border-color: var(--wf-ink);
        }

        .wf-command-trigger,
        .wf-command-dismiss {
            appearance: none;
            border: var(--wf-border) solid var(--wf-rule-control);
            border-radius: var(--wf-radius);
            background: transparent;
            color: var(--wf-muted);
            cursor: pointer;
        }

        .wf-command-trigger {
            display: inline-flex;
            align-items: center;
            gap: var(--wf-space-2);
            flex: none;
            padding: 5px var(--wf-space-2);
            font-size: var(--wf-text-small);
            font-weight: 500;
            white-space: nowrap;
        }

        .wf-command-trigger:hover,
        .wf-command-trigger:focus-visible,
        .wf-command-dismiss:hover,
        .wf-command-dismiss:focus-visible {
            color: var(--wf-ink);
            border-color: var(--wf-ink);
        }

        .wf-command-trigger:focus-visible,
        .wf-command-dismiss:focus-visible {
            outline: 2px solid var(--wf-brand);
            outline-offset: 2px;
        }

        .wf-command-trigger kbd,
        .wf-command-item kbd,
        .wf-shortcut-row kbd {
            border: var(--wf-border) solid var(--wf-rule-firm);
            border-radius: var(--wf-radius);
            background: var(--wf-surface-2);
            color: var(--wf-muted);
            padding: 1px 5px;
            font-family: var(--wf-font-mono);
            font-size: var(--wf-text-micro);
            line-height: 1.5;
        }

        .wf-command-dialog {
            width: min(560px, calc(100vw - 32px));
            max-height: min(680px, calc(100vh - 32px));
            margin: auto;
            padding: 0;
            overflow: hidden;
            border: var(--wf-border) solid var(--wf-rule-firm);
            border-radius: var(--wf-radius);
            background: var(--wf-surface);
            color: var(--wf-ink);
            box-shadow: 0 24px 80px rgba(19, 25, 25, 0.24);
        }

        .wf-command-dialog[open] {
            display: flex;
            flex-direction: column;
        }

        .wf-command-dialog::backdrop {
            background: rgba(19, 25, 25, 0.42);
        }

        .wf-command-header {
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: var(--wf-space-4);
            padding: var(--wf-space-4) var(--wf-space-5) var(--wf-space-3);
            border-bottom: var(--wf-border) solid var(--wf-rule);
        }

        .wf-command-header .meta-label {
            margin: 0 0 var(--wf-space-1);
        }

        .wf-command-header h2 {
            margin: 0;
            font-size: var(--wf-text-title);
        }

        .wf-command-dismiss {
            width: 30px;
            height: 30px;
            flex: none;
            padding: 0;
            /* A glyph, sized as an icon rather than as type. */
            font-size: 20px;
            line-height: 1;
        }

        .wf-command-search {
            margin: 0;
            padding: var(--wf-space-4) var(--wf-space-5);
        }

        .wf-command-search input {
            width: 100%;
            /* Below 16px, iOS zooms the page into a focused field. */
            font-size: 16px;
        }

        .wf-command-groups {
            min-height: 0;
            overflow-y: auto;
            padding: 0 var(--wf-space-5) var(--wf-space-5);
        }

        .wf-command-group + .wf-command-group {
            margin-top: var(--wf-space-4);
        }

        .wf-command-group h3 {
            margin: 0 0 var(--wf-space-2);
            color: var(--wf-muted);
            font-size: var(--wf-text-micro);
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }

        .wf-command-list {
            display: flex;
            flex-direction: column;
            gap: var(--wf-space-1);
        }

        .wf-command-item {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: var(--wf-space-3);
            width: 100%;
            appearance: none;
            border: var(--wf-border) solid transparent;
            border-radius: var(--wf-radius);
            background: transparent;
            color: var(--wf-ink);
            padding: 8px var(--wf-space-3);
            font: inherit;
            text-align: left;
            text-decoration: none;
            cursor: pointer;
        }

        .wf-command-item:hover,
        .wf-command-item:focus-visible {
            border-color: var(--wf-rule);
            background: var(--wf-surface-2);
            outline: none;
        }

        .wf-command-item[aria-current="page"] {
            box-shadow: inset 3px 0 0 var(--wf-brand);
        }

        .wf-command-item[hidden],
        .wf-command-group[hidden] {
            display: none;
        }

        .wf-command-current {
            color: var(--wf-muted);
            font-size: var(--wf-text-label);
        }

        .wf-command-empty {
            margin: 0 var(--wf-space-5) var(--wf-space-5);
        }

        .wf-shortcut-content {
            min-height: 0;
            overflow-y: auto;
            padding: var(--wf-space-4) var(--wf-space-5) var(--wf-space-5);
        }

        .wf-shortcut-description {
            margin: 0 0 var(--wf-space-4);
            color: var(--wf-muted);
        }

        .wf-shortcut-group + .wf-shortcut-group {
            margin-top: var(--wf-space-4);
        }

        .wf-shortcut-group h3 {
            margin: 0 0 var(--wf-space-2);
            color: var(--wf-muted);
            font-size: var(--wf-text-micro);
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }

        .wf-shortcut-list {
            margin: 0;
        }

        .wf-shortcut-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: var(--wf-space-4);
            padding: 9px var(--wf-space-3);
            border-top: var(--wf-border) solid var(--wf-rule);
        }

        .wf-shortcut-row:first-child {
            border-top: 0;
        }

        .wf-shortcut-row dt,
        .wf-shortcut-row dd {
            margin: 0;
        }

        .wf-shortcut-row[hidden],
        .wf-shortcut-group[hidden] {
            display: none;
        }

        /* Full bleed rather than a 1120px column, but capped so a line of body
           text does not run the width of an ultrawide display. Left-aligned
           inside the cap on purpose: asymmetry is the point. */
        .page {
            width: auto;
            max-width: 1360px;
            margin: 0;
            padding: var(--wf-space-5) var(--wf-space-5) var(--wf-space-7);
        }

        /* ── Site colour (ADR 0014) ───────────────────────────────────────
           One operator choice, three surfaces. Every consumer resolves the
           stored key through --wf-site-<key>, so a hue retuned in tokens.json
           reaches all of them and the dark variants apply for free. */
        .wf-site-dot {
            display: inline-block;
            width: 9px;
            height: 9px;
            flex: none;
            vertical-align: -1px;
        }

        .wf-color-picker {
            display: flex;
            flex-wrap: wrap;
            gap: var(--wf-space-2);
            margin-top: var(--wf-space-2);
        }

        .wf-color-option {
            position: relative;
        }

        /* The input stays in the layout and keeps its focus ring via the label
           below; opacity rather than display:none, so it remains focusable and
           announced as the radio it is. */
        .wf-color-option input {
            position: absolute;
            inset: 0;
            width: 100%;
            height: 100%;
            margin: 0;
            opacity: 0;
            cursor: pointer;
        }

        .wf-color-swatch {
            display: flex;
            align-items: center;
            gap: var(--wf-space-2);
            padding: 6px 12px 6px 8px;
            border: var(--wf-border) solid var(--wf-rule);
            border-radius: var(--wf-radius);
            font-size: var(--wf-text-small);
            font-weight: 500;
            cursor: pointer;
        }

        .wf-color-swatch i {
            display: block;
            width: 14px;
            height: 14px;
            flex: none;
        }

        .wf-color-option input:checked + .wf-color-swatch {
            border-color: var(--wf-ink);
            box-shadow: inset 0 0 0 1px var(--wf-ink);
        }

        .wf-color-option input:focus-visible + .wf-color-swatch {
            outline: 2px solid var(--wf-brand);
            outline-offset: 2px;
        }

        /* ── Queues (ADR 0014) ────────────────────────────────────────────
           The old queue put three bands of chrome above the first row and gave
           each row ~130px, so three conversations fitted a screen. Lanes now
           carry their own counts (which deletes the separate snapshot band),
           filters collapse to one line, and a row states only what is true:
           a resting presence or an unavailable cobrowse says nothing, so it
           shows nothing. */

        .wf-lanes {
            display: flex;
            flex-wrap: wrap;
            gap: 2px;
            border-bottom: var(--wf-border) solid var(--wf-rule-firm);
        }

        .wf-lane {
            display: inline-flex;
            align-items: center;
            gap: 7px;
            padding: 7px 12px;
            margin-bottom: -1px;
            border-bottom: 2px solid transparent;
            color: var(--wf-muted);
            font-size: var(--wf-text-ui);
            font-weight: 500;
            text-decoration: none;
            white-space: nowrap;
        }

        .wf-lane:hover {
            color: var(--wf-ink);
        }

        .wf-lane[aria-current="page"] {
            color: var(--wf-ink);
            font-weight: 600;
            border-bottom-color: var(--wf-ink);
        }

        .wf-lane-count {
            font-family: var(--wf-font-mono);
            font-size: var(--wf-text-label);
            font-weight: 500;
            font-variant-numeric: tabular-nums;
            color: var(--wf-muted);
        }

        /* Red on the two lanes that mean somebody is waiting, and only when
           the count is not zero. Everything else stays neutral -- a queue
           where every number is coloured has no signal in it. */
        .wf-lane-count[data-tone="waiting"] {
            color: var(--wf-signal-stop);
        }

        /* A second row of lanes for a queue with more than one axis. Tickets
           have both "which tickets" (status, owner) and "what needs doing"
           (next step), and flattening them into one row lost which was which. */
        .wf-lanes-secondary {
            border-bottom: 0;
            padding-top: var(--wf-space-1);
        }

        .wf-lanes-secondary .wf-lane[aria-current="page"] {
            border-bottom-color: var(--wf-brand);
        }

        .wf-lane-divider {
            align-self: center;
            width: var(--wf-border);
            height: 16px;
            margin: 0 var(--wf-space-2);
            background: var(--wf-rule-firm);
        }

        .wf-filters {
            display: flex;
            flex-wrap: wrap;
            /* Help text belongs below its control. It must not push the
               other controls down to the bottom of a taller column. */
            align-items: flex-start;
            gap: var(--wf-space-3);
            padding: var(--wf-space-3) 0 var(--wf-space-4);
        }

        .wf-filter {
            display: flex;
            flex-direction: column;
            gap: 4px;
            min-width: 0;
            max-width: 100%;
        }

        .wf-filter > label {
            font-family: var(--wf-font-cond);
            font-size: var(--wf-text-micro);
            font-weight: 600;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: var(--wf-muted);
        }

        .wf-filter input,
        .wf-filter select {
            border: var(--wf-border) solid var(--wf-rule-control);
            border-radius: var(--wf-radius);
            background: var(--wf-surface);
            color: var(--wf-ink);
            min-height: var(--wf-control-compact);
            padding: calc((var(--wf-control-compact) - 1.5em - 2 * var(--wf-border)) / 2) var(--wf-space-2);
            line-height: 1.5;
            font-size: var(--wf-text-small);
        }

        .wf-filter input:focus,
        .wf-filter select:focus {
            outline: 2px solid var(--wf-brand);
            outline-offset: -1px;
        }

        .wf-filter-search input {
            width: 280px;
            max-width: 100%;
        }

        .wf-filter-actions {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: var(--wf-space-2);
            max-width: 100%;
            /* Match the label-and-gap space above the adjacent controls. */
            padding-top: calc(var(--wf-space-4) + var(--wf-space-1));
        }

        .wf-filter-actions .button {
            min-height: var(--wf-control-compact);
            padding: 0 12px;
            font-size: var(--wf-text-small);
        }

        .wf-filter-help {
            font-size: var(--wf-text-label);
            color: var(--wf-muted);
        }

        /* A filter bar standing between two cards belongs to the list below
           it. Without these it sat 12px under the card above and 44px over the
           list it filters, and read as part of the wrong one. */
        .section + .wf-filters {
            margin-top: 16px;
        }

        .wf-filters + .section {
            margin-top: 0;
        }

        .section > .wf-filters {
            padding: var(--wf-space-3) var(--wf-space-5) var(--wf-space-4);
        }

        .section > .filter-summary {
            margin: 0;
            padding: 0 var(--wf-space-5) var(--wf-space-4);
        }

        .wf-queue-summary {
            margin: 0 0 var(--wf-space-3);
            font-size: var(--wf-text-small);
            color: var(--wf-muted);
        }

        .wf-queue-summary strong {
            color: var(--wf-ink);
        }

        .wf-bulk-result {
            align-items: center;
            display: flex;
            flex-wrap: wrap;
            gap: var(--wf-space-3);
            justify-content: space-between;
        }

        .wf-bulk-result form {
            margin: 0;
        }

        .wf-bulk-toolbar {
            align-items: center;
            background: var(--wf-surface-2);
            border: var(--wf-border) solid var(--wf-rule);
            border-bottom: 0;
            display: flex;
            flex-wrap: wrap;
            gap: var(--wf-space-2);
            padding: var(--wf-space-3);
        }

        .wf-bulk-toolbar > strong {
            min-width: 92px;
        }

        .wf-bulk-toolbar > label:not(.sr-only) {
            color: var(--wf-muted);
            font-family: var(--wf-font-cond);
            font-size: var(--wf-text-micro);
            font-weight: 600;
            letter-spacing: 0.06em;
            text-transform: uppercase;
        }

        .wf-bulk-toolbar select {
            background: var(--wf-surface);
            border: var(--wf-border) solid var(--wf-rule-control);
            border-radius: var(--wf-radius);
            color: var(--wf-ink);
            min-height: var(--wf-control-compact);
            padding: 4px 8px;
        }

        .wf-queue .wf-queue-select {
            padding-left: 12px;
            padding-right: 4px;
            text-align: center;
            width: 34px;
        }

        .wf-queue [data-queue-bulk-row][data-selected] td {
            background: color-mix(in srgb, var(--wf-brand) 9%, var(--wf-surface));
        }

        .wf-queue [data-agent-shortcut-row][data-shortcut-active] td:first-child {
            box-shadow: inset 3px 0 0 var(--wf-brand);
        }

        .wf-bulk-caution {
            background: var(--wf-surface-2);
            border-left: 3px solid var(--wf-brand);
            color: var(--wf-muted);
            margin: 0 0 var(--wf-space-4);
            padding: var(--wf-space-3);
        }

        .wf-bulk-confirm-actions {
            display: flex;
            flex-wrap: wrap;
            gap: var(--wf-space-2);
            margin-top: var(--wf-space-4);
        }

        .wf-bulk-confirm-actions form {
            margin: 0;
        }

        @media (max-width: 700px) {
            .wf-queue.wf-bulk-review-table,
            .wf-queue.wf-bulk-review-table tbody,
            .wf-queue.wf-bulk-review-table tr,
            .wf-queue.wf-bulk-review-table td {
                display: block;
                width: 100%;
            }

            .wf-queue.wf-bulk-review-table thead {
                clip: rect(0 0 0 0);
                clip-path: inset(50%);
                height: 1px;
                overflow: hidden;
                position: absolute;
                white-space: nowrap;
                width: 1px;
            }

            .wf-queue.wf-bulk-review-table tr {
                border: var(--wf-border) solid var(--wf-rule);
                border-left: 3px solid var(--wf-brand);
                margin-bottom: var(--wf-space-3);
                padding: var(--wf-space-2) var(--wf-space-3);
            }

            .wf-queue.wf-bulk-review-table tbody td,
            .wf-queue.wf-bulk-review-table tbody .wf-queue-subject {
                align-items: baseline;
                border: 0;
                display: grid;
                gap: var(--wf-space-2);
                grid-template-columns: minmax(72px, 0.35fr) minmax(0, 1fr);
                min-width: 0;
                padding: 5px 0;
            }

            .wf-queue.wf-bulk-review-table td::before {
                color: var(--wf-muted);
                content: attr(data-label);
                font-family: var(--wf-font-cond);
                font-size: var(--wf-text-micro);
                font-weight: 600;
                letter-spacing: 0.06em;
                text-transform: uppercase;
            }
        }

        .wf-queue {
            width: 100%;
            border-collapse: collapse;
            font-size: var(--wf-text-small);
        }

        .wf-queue thead th {
            padding: 6px 10px;
            border-bottom: var(--wf-border) solid var(--wf-rule-firm);
            font-family: var(--wf-font-cond);
            font-size: var(--wf-text-micro);
            font-weight: 600;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: var(--wf-muted);
            text-align: left;
            white-space: nowrap;
        }

        .wf-queue tbody td {
            padding: 7px 10px;
            border-bottom: var(--wf-border) solid var(--wf-rule);
            vertical-align: middle;
        }

        .wf-queue tbody tr:hover td {
            background: var(--wf-surface-2);
        }

        /* The site rail. Same device as the transcript chip and the widget's
           panel edge, all resolving the same token. */
        .wf-queue-subject {
            border-left: var(--wf-rail) solid var(--wf-row-site, var(--wf-rule-firm));
            min-width: 220px;
        }

        .wf-queue-subject a {
            color: var(--wf-ink);
            font-weight: 600;
            text-decoration: none;
        }

        .wf-queue-subject a:hover {
            text-decoration: underline;
        }

        .wf-queue-preview {
            display: block;
            margin-top: 2px;
            color: var(--wf-muted);
            font-size: var(--wf-text-label);
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
            /* Narrow by default: several of these sit in the same row, and at
               52ch each they pushed the last two columns of the ticket queue
               off the edge entirely. The columns that carry real prose opt
               into more width below. */
            max-width: 30ch;
        }

        .wf-queue-subject .wf-queue-preview,
        .ticket-activity-preview .wf-queue-preview {
            max-width: 44ch;
        }

        .wf-queue-cobrowse {
            color: var(--wf-muted);
            white-space: nowrap;
        }

        .wf-queue-cobrowse[data-tone="live"] {
            color: var(--wf-signal-go);
        }

        .wf-queue-cobrowse[data-tone="attention"] {
            color: var(--wf-signal-hold);
        }

        .wf-queue-site {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            color: var(--wf-muted);
            text-decoration: none;
            white-space: nowrap;
        }

        .wf-queue-site:hover {
            color: var(--wf-ink);
        }

        .wf-queue-state {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            white-space: nowrap;
        }

        .wf-queue-state i {
            width: 7px;
            height: 7px;
            flex: none;
            border-radius: var(--wf-radius-full);
            background: var(--wf-signal-rest);
        }

        .wf-queue-state[data-tone="waiting"] {
            color: var(--wf-signal-stop);
            font-weight: 500;
        }

        .wf-queue-state[data-tone="waiting"] i {
            background: var(--wf-signal-stop);
        }

        /* Marks appear only when something is true. A quiet visitor and an
           unavailable cobrowse are the resting states of nearly every row, and
           printing them on all of them is how the old queue filled 130px with
           nothing. */
        .wf-queue-marks {
            display: inline-flex;
            align-items: center;
            gap: var(--wf-space-2);
            margin-left: var(--wf-space-2);
        }

        .wf-queue-mark {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            font-size: var(--wf-text-label);
            color: var(--wf-muted);
            white-space: nowrap;
        }

        .wf-queue-mark i {
            width: 6px;
            height: 6px;
            flex: none;
            border-radius: var(--wf-radius-full);
        }

        .wf-queue-mark[data-tone="live"] {
            color: var(--wf-signal-go);
        }

        .wf-queue-mark[data-tone="live"] i {
            background: var(--wf-signal-go);
        }

        .wf-queue-mark[data-tone="attention"] {
            color: var(--wf-signal-hold);
        }

        .wf-queue-mark[data-tone="attention"] i {
            background: var(--wf-signal-hold);
        }

        /* Unread is red TEXT with a dot, not a filled badge. On a queue where
           most rows are unread, a filled badge on every one of them is not a
           signal -- it is a wall. The dot matches the attention state beside
           it, so the two read as one language. */
        .wf-queue-unread {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            color: var(--wf-signal-stop);
            font-weight: 500;
            white-space: nowrap;
        }

        .wf-queue-unread::before {
            content: "";
            width: 7px;
            height: 7px;
            flex: none;
            border-radius: var(--wf-radius-full);
            background: var(--wf-signal-stop);
        }

        /* The copy control is useful but must not outweigh the subject above
           it. In a queue row it is a quiet mono chip, not a button. */
        .wf-queue-preview .support-reference code {
            font-size: var(--wf-text-label);
        }

        .wf-queue-preview .support-reference-copy {
            font-size: var(--wf-text-label);
            padding: 0 4px;
            min-height: 0;
        }

        .wf-queue-when {
            font-variant-numeric: tabular-nums;
            color: var(--wf-muted);
            white-space: nowrap;
            width: 138px;
        }

        /* The wait label is prose ("Waiting on reply for 2 minutes"), so it has
           to be clamped to its column or it widens the whole table and pushes
           the last cells off the edge. */
        .wf-queue-when .wf-queue-preview {
            max-width: 130px;
        }

        .wf-queue-code {
            font-family: var(--wf-font-mono);
            font-size: var(--wf-text-label);
            color: var(--wf-muted);
            text-decoration: none;
            white-space: nowrap;
        }

        .wf-queue-code:hover {
            color: var(--wf-ink);
        }

        .wf-queue-assignee {
            color: var(--wf-muted);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .wf-queue-assignee[data-unassigned="true"] {
            color: var(--wf-signal-hold);
        }

        /* ── Contextual rail (ADR 0014) ───────────────────────────────────
           One sidebar that changes with where you are. Inside a surface with
           sections of its own -- the account, the operator console, one site
           -- the rail shows THAT surface's sections in place of the product's,
           and the first thing in it is the way back up one level.

           This replaced a second 188px sidebar beside the 236px rail. Two
           columns of navigation left a page body of ~600px at 1100px wide, had
           to collapse into a row above the page before the rail itself did,
           and made the reader decide which of two lists said where they were. */
        .wf-context-head {
            display: flex;
            flex-direction: column;
            gap: var(--wf-space-2);
        }

        .wf-context-back {
            display: flex;
            align-items: center;
            gap: 6px;
            margin: 0 var(--wf-space-2);
            padding: 6px var(--wf-space-3);
            border-radius: var(--wf-radius);
            color: var(--wf-muted);
            font-size: var(--wf-text-label);
            font-weight: 500;
            text-decoration: none;
        }

        .wf-context-back:hover {
            background: var(--wf-surface-2);
            color: var(--wf-ink);
        }

        .wf-context-back:focus-visible {
            outline: 2px solid var(--wf-brand);
            outline-offset: -2px;
        }

        /* What you are inside. A site takes its wayfinding colour here, the
           same hue its queue rows carry, so the rail itself says which site. */
        .wf-context-title {
            display: flex;
            align-items: flex-start;
            gap: 10px;
            margin: 0;
            padding: 0 var(--wf-space-4);
            color: var(--wf-ink);
            font-size: var(--wf-text-ui);
            font-weight: 600;
            line-height: 1.3;
            overflow-wrap: anywhere;
        }

        .wf-context-title .wf-icon {
            margin-top: 1px;
            color: var(--rail-context-color, var(--wf-muted));
        }

        .wf-context-heading {
            margin: 0;
            padding: var(--wf-space-2) var(--wf-space-3) var(--wf-space-1);
            font-family: var(--wf-font-cond);
            font-size: var(--wf-text-micro);
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: var(--wf-muted);
        }

        /* A group's heading needs air above it to read as the start of the
           next run of links, not the end of the previous one. */
        .wf-context-link + .wf-context-heading {
            margin-top: var(--wf-space-3);
        }

        .wf-context-link {
            display: block;
            padding: 6px var(--wf-space-3);
            border-radius: var(--wf-radius);
            color: var(--wf-muted);
            font-size: var(--wf-text-ui);
            font-weight: 500;
            text-decoration: none;
        }

        .wf-context-link:hover {
            background: var(--wf-surface-2);
            color: var(--wf-ink);
        }

        .wf-context-link[aria-current="page"] {
            background: var(--wf-surface-2);
            color: var(--wf-ink);
            font-weight: 600;
            box-shadow: inset var(--wf-rail) 0 0 var(--wf-brand);
        }

        .wf-context-link:focus-visible {
            outline: 2px solid var(--wf-brand);
            outline-offset: -2px;
        }

        .wf-context-body {
            min-width: 0;
        }

        /* ── Queue switcher (ADR 0014) ────────────────────────────────────
           The reference platforms put this in the breadcrumb; here it sits with
           the page title, which is the same affordance without threading a slot
           through the shared layout for one screen. */
        .wf-switcher {
            display: inline-flex;
            align-items: stretch;
            border: var(--wf-border) solid var(--wf-rule);
            border-radius: var(--wf-radius);
            background: var(--wf-surface);
        }

        .wf-switcher-step {
            display: flex;
            align-items: center;
            padding: 0 var(--wf-space-3);
            color: var(--wf-muted);
            font-size: var(--wf-text-small);
            text-decoration: none;
        }

        .wf-switcher-step:hover {
            background: var(--wf-surface-2);
            color: var(--wf-ink);
        }

        .wf-switcher-step[data-disabled="true"] {
            opacity: 0.35;
        }

        .wf-switcher-list {
            position: relative;
            border-left: var(--wf-border) solid var(--wf-rule);
            border-right: var(--wf-border) solid var(--wf-rule);
        }

        .wf-switcher-list > summary {
            display: flex;
            align-items: center;
            gap: 6px;
            padding: 5px var(--wf-space-3);
            cursor: pointer;
            list-style: none;
            font-family: var(--wf-font-mono);
            font-size: var(--wf-text-label);
            font-variant-numeric: tabular-nums;
            color: var(--wf-muted);
            white-space: nowrap;
        }

        .wf-switcher-list > summary::-webkit-details-marker {
            display: none;
        }

        .wf-switcher-list[open] > summary {
            color: var(--wf-ink);
        }

        .wf-switcher-menu {
            position: absolute;
            right: 0;
            z-index: 10;
            width: 340px;
            max-height: 320px;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            margin-top: var(--wf-space-1);
            border: var(--wf-border) solid var(--wf-rule-firm);
            border-radius: var(--wf-radius);
            background: var(--wf-surface);
        }

        .wf-switcher-item {
            padding: 7px var(--wf-space-3);
            border-bottom: var(--wf-border) solid var(--wf-rule);
            color: var(--wf-muted);
            font-size: var(--wf-text-small);
            text-decoration: none;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        .wf-switcher-item:last-child {
            border-bottom: 0;
        }

        .wf-switcher-item:hover {
            background: var(--wf-surface-2);
            color: var(--wf-ink);
        }

        .wf-switcher-item[aria-current="true"] {
            color: var(--wf-ink);
            font-weight: 600;
            box-shadow: inset var(--wf-rail) 0 0 var(--wf-brand);
        }

        @media (max-width: 900px) {
            .wf-app {
                grid-template-columns: minmax(0, 1fr);
            }

            /* Relative, not static: the link labels below are visually
               hidden with position: absolute, and against a static rail they
               resolved to the page instead -- so this row's own overflow-x
               never clipped them, and the last label, at its static position
               past the edge of the phone, gave every page 478px of width at a
               375px viewport (522px with the Operator link). */
            .wf-rail {
                position: relative;
                height: auto;
                flex-direction: row;
                align-items: center;
                gap: var(--wf-space-3);
                overflow-x: auto;
                border-right: 0;
                border-bottom: var(--wf-border) solid var(--wf-rule);
                padding: var(--wf-space-2) var(--wf-space-3);
            }

            .wf-nav {
                flex-direction: row;
                padding: 0;
                gap: var(--wf-space-1);
            }

            .wf-nav-heading,
            .wf-identity-sub {
                display: none;
            }

            /* Hiding this outright left a phone with no way to change the
               theme, or to clear a stored choice by going back to Auto -- while
               the stored choice kept being applied. It shrinks instead. */
            .wf-theme {
                margin: 0;
                flex: none;
            }

            .wf-theme button {
                padding: 5px 7px;
                font-size: var(--wf-text-micro);
            }

            /* Visually hidden, NOT display:none. The icon beside it is
               aria-hidden, so removing the label outright leaves every nav
               link with no accessible name at all on a phone. */
            .wf-nav-link span {
                position: absolute;
                width: 1px;
                height: 1px;
                padding: 0;
                margin: -1px;
                overflow: hidden;
                clip: rect(0, 0, 0, 0);
                white-space: nowrap;
                border: 0;
            }

            /* The rail already says where you are, and the account name wrapped
               to three lines in a 52px bar. Keep the page, drop the ancestry. */
            .wf-crumbs a,
            .wf-crumbs .wf-icon {
                display: none;
            }

            .wf-nav-link[aria-current="page"],
            .wf-context-link[aria-current="page"] {
                box-shadow: inset 0 calc(var(--wf-rail) * -1) 0 var(--wf-brand);
            }

            /* In a context the strip reads: way back, then the sections. The
               title and group headings drop out -- the breadcrumb names the
               page, and a heading in a single scrolling row is noise. The back
               link keeps its words for assistive technology, the same way the
               rail's own labels do. */
            .wf-context-head {
                flex: none;
            }

            .wf-context-title,
            .wf-context-heading {
                display: none;
            }

            .wf-context-back {
                margin: 0;
                padding: 7px;
            }

            .wf-context-back span {
                position: absolute;
                width: 1px;
                height: 1px;
                padding: 0;
                margin: -1px;
                overflow: hidden;
                clip: rect(0, 0, 0, 0);
                white-space: nowrap;
                border: 0;
            }

            .wf-context-link {
                white-space: nowrap;
            }

            .wf-rail-foot {
                margin-top: 0;
                flex-direction: row;
                align-items: center;
                gap: var(--wf-space-2);
            }

            .wf-signout,
            .wf-identity {
                margin: 0;
            }

            .page {
                padding: var(--wf-space-4) var(--wf-space-4) var(--wf-space-6);
            }

            .wf-topbar-search input {
                width: 140px;
            }

            .wf-topbar {
                gap: var(--wf-space-2);
                padding-inline: var(--wf-space-3);
            }

            .wf-command-trigger {
                padding-inline: 7px;
            }

            .wf-command-trigger-label {
                position: absolute;
                width: 1px;
                height: 1px;
                padding: 0;
                margin: -1px;
                overflow: hidden;
                clip: rect(0, 0, 0, 0);
                white-space: nowrap;
                border: 0;
            }

            .wf-command-dialog {
                width: calc(100vw - 24px);
                max-height: calc(100vh - 24px);
            }

            .wf-command-header,
            .wf-command-search {
                padding-inline: var(--wf-space-4);
            }

            .wf-command-groups,
            .wf-shortcut-content {
                padding-inline: var(--wf-space-4);
            }
        }

        .auth-page {
            min-height: 100vh;
            display: grid;
            place-items: center;
            padding: 24px;
        }

        .panel {
            width: min(100%, 420px);
            background: var(--surface);
            border: var(--wf-border) solid var(--wf-rule-firm);
            border-radius: var(--wf-radius);
            padding: var(--wf-space-6);
        }

        /* A bare h2 inside .panel matched NO authored rule, so login's "Single
           sign-on" rendered at the UA default -- 23.28px against a 28px h1, a
           1.20 ratio where the renovated pages run 1.75 (28/16). The card read
           as two stacked pages. Not solved by wrapping the block in
           `.section`, which would bring that component's borders and padding
           into a panel that already has its own. */
        .panel h2 {
            margin: 24px 0 0;
            font-size: var(--wf-text-title);
            line-height: 1.3;
        }

        .auth-form {
            margin-top: var(--wf-space-5);
        }

        .auth-form > .field {
            margin-top: 0;
        }

        .auth-form > :not(input[type="hidden"], [hidden]) ~ .field {
            margin-top: var(--wf-space-4);
        }

        .auth-form .button.full {
            margin-top: var(--wf-space-5);
        }

        .auth-footer {
            margin: var(--wf-space-5) 0 0;
        }

        /* The product's only <hr> sits on login, and nothing styled it: a 2px
           inset groove at #808080, a colour no token defines and which is wrong
           in both themes. Through the tokens it matches the card's own edge. */
        hr {
            border: 0;
            border-top: var(--wf-border) solid var(--wf-rule);
            margin: 24px 0;
        }

        .panel h1,
        .page h1 {
            margin: 0;
            font-size: var(--wf-text-display);
            line-height: 1.2;
        }

        .lede {
            margin: 8px 0 0;
            color: var(--muted);
        }

        .page-header__back {
            display: inline-block;
            margin-bottom: 10px;
            color: var(--muted);
            font-size: var(--wf-text-ui);
            font-weight: 600;
            text-decoration: none;
        }

        .page-header__back::before {
            content: "\2190\00a0";
        }

        .page-header__back:hover {
            color: var(--accent-strong);
        }

        .page-header__bar {
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 16px;
            flex-wrap: wrap;
        }

        .page-header__heading {
            min-width: 0;
        }

        .page-header__actions {
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
        }

        .field {
            margin-top: var(--wf-space-4);
        }

        /* A fieldset groups the radios for assistive technology, but its UA
           border, padding and 2px side margin are a browser default rather
           than a choice -- the margin sat every legend 2px right of the labels
           above it -- and its intrinsic min-width breaks flex and grid
           parents. */
        fieldset.field {
            border: 0;
            padding: 0;
            margin-inline: 0;
            min-width: 0;
        }

        .field legend {
            padding: 0;
            margin-bottom: 6px;
            font-size: var(--wf-text-ui);
            font-weight: 600;
        }

        .field label {
            display: block;
            margin-bottom: 6px;
            font-size: var(--wf-text-ui);
            font-weight: 600;
        }

        .field input,
        .field select,
        .field textarea {
            width: 100%;
            min-height: var(--wf-control-form);
            border: var(--wf-border) solid var(--wf-rule-control);
            border-radius: var(--wf-radius);
            padding: calc((var(--wf-control-form) - 1.5em - 2 * var(--wf-border)) / 2) var(--wf-space-3);
            line-height: 1.5;
            background: var(--wf-surface);
            color: var(--text);
            /* Below 16px, iOS zooms the page into a focused field. */
            font-size: 1rem;
        }

        .field textarea {
            min-height: 132px;
            resize: vertical;
        }

        /* Text controls set their height twice on purpose: the padding
           centres a 1.5 line and min-height holds a <select>, which draws its
           own. A checkbox or radio would be stretched, so those opt out. */
        .field input[type="checkbox"],
        .field input[type="radio"],
        .meta-item input[type="checkbox"],
        .meta-item input[type="radio"],
        .compact-form input[type="checkbox"],
        .compact-form input[type="radio"] {
            min-height: 0;
        }

        .field input:focus,
        .field select:focus,
        .field textarea:focus {
            outline: 3px solid color-mix(in srgb, var(--accent) 22%, transparent);
            border-color: var(--accent);
        }

        /* Feedback is a tinted block with a signal rail on its leading edge
           (D04). The rail and tint carry the signal; the words stay ink. */
        .field-error {
            margin: var(--wf-space-2) 0 0;
            padding: var(--wf-space-2) var(--wf-space-3);
            border-inline-start: var(--wf-rail) solid var(--wf-signal-stop);
            background: color-mix(in srgb, var(--wf-signal-stop) 8%, var(--wf-surface));
            color: var(--wf-ink);
            font-size: var(--wf-text-ui);
        }

        /* A 2px stop edge: the border plus an inset shadow, so the box does
           not grow. Focus keeps the stop colour. */
        .field :is(input, select, textarea)[aria-invalid="true"],
        .meta-item :is(input, select, textarea)[aria-invalid="true"],
        .compact-form :is(input, select)[aria-invalid="true"] {
            border-color: var(--wf-signal-stop);
            box-shadow: inset 0 0 0 var(--wf-border) var(--wf-signal-stop);
        }

        .field :is(input, select, textarea)[aria-invalid="true"]:focus,
        .meta-item :is(input, select, textarea)[aria-invalid="true"]:focus,
        .compact-form :is(input, select)[aria-invalid="true"]:focus {
            border-color: var(--wf-signal-stop);
            outline-color: color-mix(in srgb, var(--wf-signal-stop) 22%, transparent);
        }

        .sr-only {
            position: absolute;
            width: 1px;
            height: 1px;
            padding: 0;
            margin: -1px;
            overflow: hidden;
            clip: rect(0, 0, 0, 0);
            white-space: nowrap;
            border: 0;
        }

        .field-help {
            margin: var(--wf-space-2) 0 0;
            color: var(--muted);
            font-size: var(--wf-text-ui);
        }

        .check-row {
            display: flex;
            align-items: center;
            gap: var(--wf-space-2);
            margin-top: var(--wf-space-4);
            color: var(--muted);
        }

        .check-row input {
            width: 16px;
            height: 16px;
        }

        /* An option that explains itself: its name, then the explanation on a
           line of its own. Inline, the two ran together into one sentence
           ("Manage agentsAdd teammates…"). */
        .check-row .lede {
            display: block;
            margin-top: 2px;
        }

        /* In a group of options the legend is the label, and each check row
           is one option. `.field label` (0,1,1) outranks `.check-row` (0,1,0),
           so every option rendered as a bold block caption styled like the
           legend above it. A lone check row in a div.field IS that field's
           label, and keeps the label styling. */
        fieldset.field .check-row {
            display: flex;
            margin-bottom: 0;
            font-size: inherit;
            font-weight: inherit;
        }

        .button {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            min-height: var(--wf-control-form);
            border: var(--wf-border) solid transparent;
            border-radius: var(--wf-radius);
            padding: 0 16px;
            background: var(--wf-ink);
            color: var(--wf-ink-invert);
            font-weight: 600;
            text-decoration: none;
            cursor: pointer;
        }

        .button:hover {
            background: color-mix(in srgb, var(--wf-ink) 82%, var(--wf-paper));
        }

        .button.secondary {
            background: transparent;
            color: var(--text);
            border-color: var(--wf-rule-control);
        }

        .button.secondary:hover {
            background: var(--surface-muted);
        }

        .button:disabled,
        .button:disabled:hover {
            background: var(--surface-muted);
            border-color: var(--border);
            color: var(--muted);
            cursor: not-allowed;
        }

        .button.danger {
            background: transparent;
            border-color: color-mix(in srgb, var(--danger) 45%, var(--border));
            color: var(--danger);
        }

        .button.danger:hover {
            background: color-mix(in srgb, var(--danger) 8%, var(--surface));
        }

        .button.full {
            width: 100%;
            margin-top: var(--wf-space-5);
        }

        /* The pager (resources/views/vendor/pagination/tailwind.blade.php)
           closes the card it sits in, under the table or list it pages. */
        .wf-pager {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 12px 16px;
            padding: 16px var(--wf-space-5);
            border-top: 1px solid var(--border);
        }

        .wf-pager__summary {
            margin: 0;
            color: var(--muted);
            font-size: var(--wf-text-ui);
        }

        .wf-pager__summary strong {
            color: var(--text);
            font-weight: 600;
        }

        .wf-pager__controls,
        .wf-pager__pages {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 6px;
        }

        .wf-pager__step,
        .wf-pager__page {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 4px;
            min-width: var(--wf-control-compact);
            min-height: var(--wf-control-compact);
            padding: 0 10px;
            border: var(--wf-border) solid var(--wf-rule-control);
            border-radius: var(--wf-radius);
            color: var(--text);
            font-size: var(--wf-text-ui);
            font-weight: 600;
            text-decoration: none;
        }

        a.wf-pager__step:hover,
        a.wf-pager__page:hover {
            background: var(--surface-muted);
        }

        a.wf-pager__step:focus-visible,
        a.wf-pager__page:focus-visible {
            outline: 2px solid var(--accent);
            outline-offset: 2px;
        }

        .wf-pager__page[aria-current="page"] {
            background: var(--wf-ink);
            border-color: var(--wf-ink);
            color: var(--wf-ink-invert);
        }

        .wf-pager__step[aria-disabled="true"] {
            color: var(--muted);
            cursor: not-allowed;
        }

        .wf-pager__gap {
            padding: 0 4px;
            color: var(--muted);
        }

        .wf-pager__chevron {
            flex: none;
            width: 16px;
            height: 16px;
        }

        /* A phone pages one step at a time; the summary says where it is. */
        @media (max-width: 640px) {
            .wf-pager__pages {
                display: none;
            }
        }

        /* An action is .text-link; a title that opens its own record is ink,
           as in .wf-queue-subject (D33). Links in running text keep the
           underline: brand is 2.96:1 against ink. */
        .text-link {
            color: var(--wf-brand);
            font-weight: 600;
            text-decoration: none;
        }

        td > a:not([class]) {
            color: var(--wf-ink);
            font-weight: 600;
            text-decoration: none;
        }

        .text-link:hover,
        td > a:not([class]):hover {
            text-decoration: underline;
        }

        .section {
            margin-top: var(--wf-space-5);
            background: var(--surface);
            border: var(--wf-border) solid var(--wf-rule-firm);
            border-radius: var(--wf-radius);
        }

        .section[id] {
            scroll-margin-top: 96px;
        }

        /* Card content shares one inset, whether it is copy, a legend, or
           actions. Forms and tables retain their own established padding. */
        .section-body {
            padding: var(--wf-space-5);
        }

        .section > .section-body {
            margin: 0;
        }

        .section-body > :first-child {
            margin-top: 0;
        }

        .section-body > :last-child {
            margin-bottom: 0;
        }

        .section-body .empty {
            margin: 0;
            padding: 0;
        }

        .site-settings-nav {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr));
            gap: var(--wf-space-5);
            padding: var(--wf-space-5);
        }

        .site-settings-nav__group {
            min-width: 0;
        }

        .site-settings-nav__group > .meta-label {
            margin: 0 0 var(--wf-space-2);
        }

        .site-settings-nav .filter-chips {
            justify-content: flex-start;
            margin: 0;
        }

        /* Every site-map chip targets an `#...-heading` on an <h2>, and only
           `.section[id]` carried a scroll margin -- three sections on that page
           have an id, the rest are labelled by `aria-labelledby`. So six of the
           nine chips landed the heading under the 52px sticky topbar. Pairing
           sharpens it rather than causing it: in a two-column row both cards
           share a y, so a chip that lands you under the bar also stops telling
           you which of the two you jumped to. */
        .section h2[id] {
            scroll-margin-top: 96px;
        }

        /* ── Paired panels (#985) ──────────────────────────────────────────
           Two cards that answer one question, side by side. The page stacked
           twenty cards at the full measure when the competitor it was measured
           against pairs its narrow ones.

           auto-fit, not `1fr 1fr`: when a track has no item it collapses, gutter
           and all, so a card whose partner is not rendered takes the whole width
           instead of sitting at half width beside dead space. The house's other
           two-column primitive, .reply-workspace, names its tracks outright and
           unwinds them in a media query, which cannot do that.

           min(var(--wf-pair-min), 100%) does two jobs. It keeps a phone at one
           column -- a bare minmax(440px, 1fr) is wider than a 375px viewport and
           scrolls the page sideways. And it keeps the track minimum a DEFINITE
           length, which is what stops a grid item's automatic minimum size from
           widening the track; .readiness-list documents the same trap above.

           440px is chosen against the shell, not against the content. A 900px
           viewport collapses the rail to a strip and drops .page padding to
           16px, so its content measure is 868px -- the SAME as a 1152px viewport
           with the rail. No floor can pair at 1152 without also pairing at 900,
           which would mean a narrower window growing a column. 440 declines
           both, and the pairing engages from a 1192px viewport up.

           align-items: start, not the default stretch: stretch inflates the
           shorter card's own border box to the row height, so it ends with a
           band of empty card under its last control and reads as unfinished.
           The row is as tall as its taller card either way; this only decides
           whether the slack sits inside a border or beside it. */
        .wf-pair {
            /* Deliberately not `--wf-`: that prefix means a generated design
               token, and the drift check fails any hand-written definition
               carrying it -- correctly, since this is a layout threshold for
               one component rather than part of the visual language. Kept as a
               property all the same so the wide variant overrides the number
               and not the grid mechanics. */
            --pair-column-min: 440px;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(min(var(--pair-column-min), 100%), 1fr));
            gap: var(--wf-space-5);
            align-items: start;
            margin-top: var(--wf-space-5);
        }

        /* Visitor intake's radio table is 478px of nowrap content in Italian
           and 433px in German against 377px in English. A floor measured in one
           language is a table that scrolls sideways in the other two, so this
           pair asks for a wider column and stacks earlier rather than shipping
           that -- two-up from a 1352px viewport. */
        .wf-pair--wide {
            --pair-column-min: 520px;
        }

        /* The grid owns the rhythm inside a row and .section owns it between
           rows. Without this the two halves start at different heights. */
        .wf-pair > .section {
            margin-top: 0;
        }

        /* Four metadata columns in a half-width card is 139px a cell, which
           breaks a public key over three lines. Floored at 641px on purpose:
           at 640 and below .meta-grid is already one column and must stay
           there, and `.wf-pair .meta-grid` would outrank that rule on
           specificity alone. */
        @media (min-width: 641px) {
            .wf-pair .meta-grid {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
        }

        .tabs__list {
            display: flex;
            flex-wrap: wrap;
            gap: 4px;
            margin-top: var(--wf-space-5);
            border-bottom: 1px solid var(--border);
        }

        .tabs__tab {
            /* Matches .section[id]: clears the sticky 52px topbar with room to
               spare, so a deep-linked tab is visible rather than tucked under
               the header. */
            scroll-margin-top: 96px;
            appearance: none;
            background: none;
            border: 0;
            border-bottom: 2px solid transparent;
            margin-bottom: -1px;
            padding: 10px 14px;
            font: inherit;
            font-weight: 600;
            color: var(--muted);
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }

        .tabs__tab:hover {
            color: var(--text);
        }

        .tabs__tab[aria-selected="true"] {
            color: var(--accent-strong);
            border-bottom-color: var(--accent);
        }

        .tabs__tab:focus-visible {
            outline: 2px solid var(--accent);
            outline-offset: 2px;
            border-radius: var(--wf-radius);
        }

        .tabs__badge {
            font-size: var(--wf-text-label);
            font-weight: 600;
            line-height: 1;
            padding: 4px 8px;
            border-radius: var(--wf-radius);
            background: var(--surface-muted);
            border: 1px solid var(--border);
            color: var(--muted);
        }

        .tabs__tab[aria-selected="true"] .tabs__badge {
            color: var(--accent-strong);
        }

        .tab-panel[hidden] {
            display: none;
        }

        .section-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
            padding: var(--wf-space-4) var(--wf-space-5);
            border-bottom: 1px solid var(--border);
        }

        /* No global h3 rule exists, so an h3 heading a sub-part of a section
           (a create form inside a list section, one role card among many)
           would otherwise take the browser's margins and a larger size than
           the h2 it sits under. */
        .section-header h2,
        .section-header h3 {
            margin: 0;
            line-height: 1.3;
        }

        /* Two steps, not one. Both rendered 16px/600, so a section's heading
           and a sub-part inside it read as the same level -- the hierarchy was
           visually flat on every renovated page. */
        .section-header h2 {
            font-size: var(--wf-text-title);
        }

        .section-header h3 {
            font-size: var(--wf-text-body);
        }

        .section-actions {
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 12px;
            justify-content: flex-end;
        }

        .section-actions .lede {
            margin-top: 0;
        }

        /* One of several items listed inside a single .section card. Nesting a
           .section there drew a bordered card 28px down inside the card that
           lists it; items share their card's border and are ruled off from
           each other instead. */
        .section-item + .section-item {
            border-top: 1px solid var(--border);
        }

        .section-item > .section-header {
            border-bottom: 0;
            padding-bottom: 0;
        }

        .section-item-body {
            display: grid;
            gap: 14px;
            padding: 14px var(--wf-space-5) var(--wf-space-5);
        }

        /* Positioned so it is the containing block of what it scrolls. A
           visually hidden label in a cell (.sr-only is position: absolute)
           otherwise resolves against the page, so the wrapper never clips it:
           a role select's label in the account's 2,207px agents table sat at
           its static position, 1,263px from the left, and made the page that
           wide on a phone -- and 1,727px wide at 1280 -- although the table
           itself scrolled correctly inside this wrapper. */
        .table-wrap {
            overflow-x: auto;
            position: relative;
        }

        /*
         * The first chart in the product, and deliberately the plainest thing
         * that answers the question (ADR 0014). Bars are divs rather than SVG:
         * the shape is one rectangle per day, and CSS already knows how to lay
         * that out responsively without a viewBox to keep in sync.
         *
         * Opened is filled, closed is outlined -- the pair stays distinguishable
         * in monochrome, at a glance, and for a reader who does not separate the
         * two hues.
         */
        .chart-scroll {
            overflow-x: auto;
        }

        .chart {
            display: flex;
            align-items: flex-end;
            gap: var(--wf-space-1);
            min-height: 140px;
            padding-top: var(--wf-space-3);
            border-bottom: 1px solid var(--wf-rule-firm);
        }

        .chart__day {
            flex: 1 0 14px;
            display: flex;
            align-items: flex-end;
            justify-content: center;
            height: 140px;
        }

        .chart__bars {
            display: flex;
            align-items: flex-end;
            gap: 1px;
            width: 100%;
            height: 100%;
        }

        .chart__bar {
            flex: 1;
            /* A day with one conversation must not vanish into the axis. */
            min-height: 1px;
        }

        .chart__bar--opened {
            background: var(--wf-brand);
        }

        .chart__bar--closed {
            border: 1px solid var(--wf-brand);
            border-bottom: 0;
            background: transparent;
        }

        /* ...but a day with none must draw nothing. Without this the minimum
           above leaves a sliver on every empty day, so a quiet week reads as a
           busy one.

           Deliberately doubled up on the block class, and deliberately after
           the variant rules: at equal specificity `--closed` came later and put
           its 1px border back, so the sliver survived a fix that looked
           correct in the markup. */
        .chart__bar.chart__bar--none {
            min-height: 0;
            border: 0;
        }

        .chart-legend {
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: var(--wf-space-2);
            font-size: var(--wf-text-ui);
            color: var(--wf-muted);
        }

        .chart-key {
            display: inline-block;
            width: 12px;
            height: 12px;
        }

        .chart-key--opened {
            background: var(--wf-brand);
        }

        .chart-key--closed {
            border: 1px solid var(--wf-brand);
        }

        table {
            width: 100%;
            border-collapse: collapse;
        }

        th,
        td {
            padding: 14px var(--wf-space-5);
            border-bottom: 1px solid var(--border);
            text-align: left;
            white-space: nowrap;
        }

        tr:last-child td {
            border-bottom: 0;
        }

        th {
            color: var(--muted);
            font-size: var(--wf-text-micro);
            text-transform: uppercase;
        }

        .table-note {
            color: var(--muted);
            display: block;
            font-size: var(--wf-text-small);
            margin-top: 4px;
            white-space: nowrap;
        }

        /* A cell value the account chose and the product cannot bound -- a
           2,048-character webhook destination, a list of every site by name,
           a 120-character endpoint name beside its creator's -- wraps, and may break anywhere, so its longest run cannot set the
           column's minimum width and push every other column off the page.
           Every table cell is nowrap otherwise. */
        .cell-wrap,
        .cell-wrap .table-note {
            white-space: normal;
            overflow-wrap: anywhere;
        }

        .report-comment {
            min-width: 20ch;
            max-width: 48ch;
        }

        .proactive-rules-table th,
        .proactive-rules-table td,
        .proactive-rules-table .table-note {
            white-space: normal;
        }

        .proactive-rules-table td {
            vertical-align: top;
        }

        /* The live board's Page column holds a raw URL, and the global
           `th, td { white-space: nowrap }` above turns one long one into
           page-level horizontal overflow. Keyed on the attribute rather than a
           class on purpose: the realtime handler rebuilds this cell in JS and
           re-sets `data-live-page` (agent/sites/live.blade.php), so a class
           would style the server-rendered board and then silently lose the fix
           on the first heartbeat. Attribute (0,1,0) beats element (0,0,1), so
           no !important is needed. */
        [data-live-page] {
            white-space: normal;
            overflow-wrap: anywhere;
        }

        .queue-activity-preview,
        .ticket-activity-preview {
            max-width: 340px;
            min-width: 260px;
            white-space: normal;
        }

        .queue-activity-preview .lede,
        .ticket-activity-preview .lede {
            margin-top: 4px;
        }

        .empty {
            padding: var(--wf-space-5);
            color: var(--muted);
        }

        /* The same block for a flash. Go, unless role="alert" says it is a
           failure. */
        .status-message {
            margin: var(--wf-space-5) 0 0;
            padding: var(--wf-space-3) var(--wf-space-4);
            border-inline-start: var(--wf-rail) solid var(--wf-signal-go);
            background: color-mix(in srgb, var(--wf-signal-go) 8%, var(--wf-surface));
            color: var(--wf-ink);
        }

        .status-message[role="alert"] {
            border-inline-start-color: var(--wf-signal-stop);
            background: color-mix(in srgb, var(--wf-signal-stop) 8%, var(--wf-surface));
        }

        /* Closing the desk early is an operational act, not configuration, so
           it sits above the schedule form and is separated from it rather than
           reading as its first field. */
        .desk-closure {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 12px 16px;
            padding: 16px var(--wf-space-5);
            border-bottom: 1px solid var(--wf-border);
        }

        .desk-closure-state {
            flex: 1 1 16rem;
            margin: 0;
            color: var(--wf-muted);
            font-size: var(--wf-text-small);
            line-height: 1.5;
        }

        .desk-closure-actions {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
        }

        .section-form {
            padding: var(--wf-space-5);
        }

        /* Hidden CSRF, method and return inputs precede the first field in
           POST forms. They draw no content, so only visible siblings add the
           usual field gap. Nested field groups keep their existing reset. */
        .section-form .field:first-child,
        .section-form > .field {
            margin-top: 0;
        }

        .section-form > :not(input[type="hidden"], [hidden]) ~ .field {
            margin-top: var(--wf-space-4);
        }

        .section-form .button {
            margin-top: var(--wf-space-4);
        }

        .automation-rule-basics {
            display: grid;
            grid-template-columns: minmax(0, 2fr) minmax(220px, 1fr) minmax(120px, 0.5fr);
            gap: 16px;
        }

        .automation-rule-basics .field {
            margin-top: 0;
        }

        .automation-builder {
            min-width: 0;
            margin-top: 24px;
            border: 0;
            border-top: 1px solid var(--border);
            padding: var(--wf-space-5) 0 0;
        }

        .automation-builder > legend {
            padding: 0 8px 0 0;
            font-weight: 600;
        }

        .automation-builder-row {
            display: grid;
            grid-template-columns: minmax(180px, 1fr) minmax(160px, 0.8fr) minmax(220px, 1.4fr) auto;
            align-items: end;
            gap: 12px;
            padding: 16px;
            margin-top: 12px;
            border: 1px solid var(--border);
            border-radius: var(--wf-radius);
            background: var(--surface-muted);
        }

        .automation-builder-row .field,
        .automation-builder-row .button {
            margin-top: 0;
        }

        .automation-row-actions {
            display: grid;
            gap: 8px;
        }

        .automation-builder-row textarea {
            min-height: 76px;
        }

        .automation-enabled {
            margin-top: 24px;
        }

        .automation-preview-result {
            padding: var(--wf-space-5);
            border-top: 1px solid var(--border);
        }

        /* Stands between the page header and the tabs, outside any section,
           so it takes the section rhythm itself. */
        .automation-safety {
            margin-top: var(--wf-space-5);
        }

        .automation-safety p {
            margin: 0;
        }

        .automation-definition-list {
            margin: 8px 0 0;
            padding-left: var(--wf-space-5);
            white-space: normal;
        }

        .automation-definition-list li + li {
            margin-top: 6px;
        }

        .automation-log-details {
            min-width: 260px;
            white-space: normal;
        }

        /* The 1px gaps used to be filled by the grid's own background, which
           painted every empty cell of a partial last row as a solid grey void.
           Each item draws its own hairline ring instead: neighbours overlap
           harmlessly inside the gap, and an empty cell is simply empty. This
           works at any column count, which matters because the grid collapses
           to one column on narrow viewports. */
        .meta-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 1px;
            background: var(--surface);
            border-top: 1px solid var(--border);
        }

        .meta-item {
            background: var(--surface);
            padding: 16px var(--wf-space-5);
            box-shadow: 0 0 0 1px var(--border);
        }

        .ticket-work-context {
            grid-column: 1 / -1;
        }

        .ticket-work-context .meta-value {
            display: inline;
            margin-right: var(--wf-space-2);
        }

        /* Forms lay their fields out on the same grid, but its 1px gap and
           hairline belong to tiles that draw their own ring and padding:
           fields left on them touched, sat under a second rule, and the
           first one rode 18px above the rest, the only one without a
           field's top margin. Fields get real gaps and one shared top
           line, and the grid keeps a field's spacing from anything visible
           before it. A POST form's token and method inputs come first but
           draw nothing, so they do not count. */
        .meta-grid:has(> .field) {
            gap: var(--wf-space-4) 16px;
            border-top: 0;
            background: none;
        }

        :not(input[type="hidden"]) ~ .meta-grid:has(> .field) {
            margin-top: var(--wf-space-4);
        }

        .meta-grid > .field {
            margin-top: 0;
        }

        .meta-label {
            color: var(--muted);
            display: block;
            font-size: var(--wf-text-micro);
            text-transform: uppercase;
        }

        .meta-value {
            display: block;
            font-weight: 600;
            margin-top: 4px;
            overflow-wrap: anywhere;
        }

        .meta-item input,
        .meta-item select,
        .meta-item textarea {
            width: 100%;
            margin-top: 8px;
            min-height: var(--wf-control-form);
            border: var(--wf-border) solid var(--wf-rule-control);
            border-radius: var(--wf-radius);
            padding: calc((var(--wf-control-form) - 1.5em - 2 * var(--wf-border)) / 2) var(--wf-space-3);
            line-height: 1.5;
            background: var(--wf-surface);
            color: var(--text);
        }

            .meta-item .button {
                margin: 8px 8px 0 0;
            }

            .management-list {
                display: grid;
            }

            .management-link {
                align-items: center;
                border-bottom: 1px solid var(--border);
                color: var(--text);
                display: grid;
                gap: 16px;
                grid-template-columns: minmax(0, 1fr) auto;
                padding: var(--wf-space-4) var(--wf-space-5);
                text-decoration: none;
            }

            .management-link:last-child {
                border-bottom: 0;
            }

            /* A provider connection on the integrations page: the row, then its
               sync status and settings inset to the row's own padding. The
               divider belongs under the whole connection, so the row gives
               its border up to the group. */
            .connection-item {
                border-bottom: 1px solid var(--border);
                display: grid;
                gap: 10px;
                padding-bottom: var(--wf-space-4);
            }

            .connection-item:last-child {
                border-bottom: 0;
            }

            .connection-item > .management-link {
                border-bottom: 0;
                padding-bottom: 0;
            }

            .connection-item > .connection-sync-status,
            .connection-item > .connection-settings {
                margin: 0 var(--wf-space-5);
            }

            /* Only a row that navigates answers the pointer. The same grid
               also lays out read-only rows (a provider connection, a grant, a
               transcript message) as <div>s, and a hover background on those
               promised a click that did nothing. */
            a.management-link:hover {
                background: var(--surface-muted);
            }

            /* The row's text lines -- its title and the ledes and notes under
               it -- and nothing inside them. Written as `.management-link
               span`, this also blocked every inline span WITHIN a line: the
               lang="" values in an integration's provider · URL · capabilities
               lede, and the scope and person names inside a grant summary,
               each broke onto a line of its own. */
            .management-link > span > strong,
            .management-link > span > span {
                display: block;
            }

            .management-link .lede {
                margin-top: 4px;
            }

            /* .table-note is nowrap for a table cell; a row here is not one.
               The home page's "next step" sentences kept their nowrap and the
               longest one set the row's minimum width -- 472px at a 375px
               viewport. */
            .management-link .table-note {
                white-space: normal;
            }

            /* A state chip in a read-only row keeps its own box. The display
               was needed while the row blocked every span inside it, which
               top-aligned the chip's label; a one-column phone row would still
               stretch it to the full width. */
            .management-link .readiness-status {
                display: inline-flex;
                justify-self: start;
            }

            .management-action {
                color: var(--accent-strong);
                font-weight: 600;
                white-space: nowrap;
            }

            .compact-form {
                display: flex;
                align-items: center;
                flex-wrap: wrap;
                gap: 8px;
        }

        .compact-form input,
        .compact-form select {
            width: auto;
            min-width: 120px;
            min-height: var(--wf-control-compact);
            border: var(--wf-border) solid var(--wf-rule-control);
            border-radius: var(--wf-radius);
            padding: calc((var(--wf-control-compact) - 1.5em - 2 * var(--wf-border)) / 2) var(--wf-space-2);
            line-height: 1.5;
            background: var(--wf-surface);
            color: var(--text);
        }

        .compact-form .button {
            min-height: var(--wf-control-compact);
        }

        .external-issue-retry-form {
            margin-top: 12px;
        }

        .support-lookup-form {
            flex: 0 1 220px;
            flex-wrap: nowrap;
            max-width: 220px;
            min-width: min(100%, 220px);
        }

        .support-lookup-form input {
            flex: 1 1 145px;
            min-width: 145px;
            width: 145px;
        }

        .realtime-grid {
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
        }

        .realtime-note {
            border-top: 1px solid var(--border);
            margin: 0;
        }

        .readiness-summary-grid {
            grid-template-columns: repeat(3, minmax(0, 1fr));
        }

        .system-identity-grid {
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        }

        .readiness-list {
            display: grid;
            /* An implicit auto track sizes to max-content, and grid items
               default to min-width:auto, so one long command stretched the
               whole list past its card. minmax(0, 1fr) lets the track stay at
               the container width and the code block scroll inside it. */
            grid-template-columns: minmax(0, 1fr);
        }

        .readiness-group-heading {
            /* The list carries two audiences now -- account configuration and
               instance operations -- and the boundary has to be visible or the
               second group reads as more work the account owner is failing to
               do. Borrows the system's existing label treatment (condensed,
               uppercase, muted) rather than adding an eighth type step. */
            margin: 0;
            padding: var(--wf-space-4) var(--wf-space-5) 0;
            font-family: var(--wf-font-cond);
            font-size: var(--wf-text-micro);
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: var(--muted);
        }

        .readiness-check {
            border-bottom: 1px solid var(--border);
            padding: var(--wf-space-4) var(--wf-space-5);
        }

        .readiness-check:last-child {
            border-bottom: 0;
        }

        .readiness-check-main {
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 16px;
        }

        /* The text column, not the row: the status chip beside it is nowrap,
           so the text has to give, and a flex item cannot shrink below its
           longest word. In German that word is "Wiederherstellbarkeit", and
           beside "Bestätigung erforderlich" it pushed a phone page 11px
           sideways. Only a word that cannot fit its line breaks. Not set on
           the row: inherited by the button that takes the chip's slot on
           onboarding, it let that button shrink from 160px to 135px at
           1024px. */
        .readiness-check-main > :first-child {
            overflow-wrap: anywhere;
        }

        .readiness-check h3,
        .readiness-check h4 {
            margin: 0;
            font-size: var(--wf-text-body);
        }

        .readiness-check p {
            margin: 6px 0 0;
        }

        /* State is a dot and a word (D11), the mark .wf-queue-state already
           uses. Brand never means a state; no data-status rests. */
        .readiness-status {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            color: var(--wf-ink);
            font-size: var(--wf-text-small);
            font-weight: 500;
            white-space: nowrap;
        }

        .readiness-status::before {
            content: "";
            width: 7px;
            height: 7px;
            flex: none;
            border-radius: var(--wf-radius-full);
            background: var(--wf-signal-rest);
        }

        .readiness-status[data-status="ready"]::before {
            background: var(--wf-signal-go);
        }

        .readiness-status[data-status="attention"]::before {
            background: var(--wf-signal-stop);
        }

        .break-glass-banner,
        .automation-validation {
            background: color-mix(in srgb, var(--danger) 5%, var(--surface));
            border-color: color-mix(in srgb, var(--danger) 32%, var(--border));
        }

        .break-glass-banner h2,
        .automation-validation h2 {
            color: var(--danger);
        }

        .readiness-status[data-status="manual"]::before {
            background: var(--wf-signal-hold);
        }

        .readiness-action {
            color: var(--text);
            font-weight: 600;
        }

        /* An action with no link is one this reader cannot take -- the instance
           group, where the answer is always "ask your operator". At full text
           colour it was louder than the teal links above it, so the panel
           emphasised what the reader could not do over what they could. */
        .readiness-instance-checks .readiness-action:not(:has(a)) {
            /* Muted, but still heavier than the `.lede` detail line above it --
               at the same weight the two grey lines merged into one paragraph
               and the instruction stopped reading as an instruction. */
            color: var(--muted);
            font-weight: 600;
        }

        .readiness-commands {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 12px;
        }

        .readiness-command {
            min-width: 0;
            align-items: center;
            display: inline-flex;
            gap: 6px;
            max-width: 100%;
        }

        .readiness-command code {
            overflow-x: auto;
            white-space: nowrap;
            /* Without this the code element cannot shrink below its content
               and a long command overflows the card instead of scrolling. */
            min-width: 0;
        }

        .notice-copy {
            padding: var(--wf-space-5);
            color: var(--muted);
        }

        .notice-copy p {
            margin: 0;
        }

        .notice-copy p + p {
            margin-top: 8px;
        }

        .notice-copy-bordered {
            border-bottom: 1px solid var(--border);
        }

        /* An article preview is the article, not a note about the page, so it
           keeps the body's full-contrast text rather than .notice-copy's muted
           prose, and the widget's block rhythm: headings at body size, a gap
           after every block. */
        .article-preview {
            padding: var(--wf-space-5);
        }

        .article-preview h3 {
            margin: 12px 0 4px;
            font-size: var(--wf-text-body);
        }

        .article-preview p,
        .article-preview ul {
            margin: 0 0 8px;
        }

        .article-preview > :first-child {
            margin-top: 0;
        }

        .article-preview > :last-child {
            margin-bottom: 0;
        }

        /* A credential shown exactly once. Every other notice on a page is
           explanation and stays muted; this one is the reader's only chance to
           copy a secret, so it takes the hold signal and full-strength text.
           The same rail block as the other feedback (D04), inset to the card's
           own padding. */
        .notice-copy[data-state="warning"] {
            margin: var(--wf-space-5);
            padding: var(--wf-space-3) var(--wf-space-4);
            border-inline-start: var(--wf-rail) solid var(--wf-signal-hold);
            background: color-mix(in srgb, var(--wf-signal-hold) 14%, var(--wf-surface));
            color: var(--text);
        }

        .notice-actions {
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
            margin-top: 14px;
        }

        .health-action {
            display: block;
            margin-top: 6px;
            width: fit-content;
        }

        .notice-list {
            display: grid;
            gap: 8px;
            margin-top: 16px;
            color: var(--muted);
        }

        .notice-list p {
            margin: 0;
        }

        /* A notice's own lines carry values the product generates and the
           reader copies -- a webhook URL, a shown-once token or secret, an
           environment setting. None has a space to break at, so each set the
           minimum width of its block and, through the grids these sit in, of
           the page: 462px for a webhook URL, 521px for a site identity secret,
           567px for a new webhook signing secret, all at a 375px viewport.
           `anywhere` rather than `break-word` because only `anywhere` lowers
           the min-content width those grids size against; prose is untouched,
           since it applies only to a run that cannot fit its line. Direct
           lines only: a component nested in a notice (the alert centre's
           meta-grid) keeps its own wrapping. */
        .notice-copy > p,
        .notice-copy li,
        .notice-list > p {
            overflow-wrap: anywhere;
        }

        .filter-summary {
            align-items: flex-start;
            border-top: 1px solid var(--border);
            display: flex;
            gap: 16px;
            justify-content: space-between;
            padding: 16px var(--wf-space-5);
        }

        .filter-summary strong {
            display: block;
        }

        .filter-chips {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            justify-content: flex-end;
        }

        .filter-chip {
            align-items: center;
            background: var(--surface-muted);
            border: 1px solid var(--border);
            border-radius: var(--wf-radius);
            color: var(--text);
            display: inline-flex;
            font-size: var(--wf-text-ui);
            font-weight: 600;
            gap: 8px;
            min-height: var(--wf-control-compact);
            padding: 0 12px;
            text-decoration: none;
            white-space: nowrap;
        }

        .filter-chip:hover {
            border-color: color-mix(in srgb, var(--accent) 34%, var(--border));
            color: var(--accent-strong);
        }

        .filter-chip[aria-current="page"] {
            background: color-mix(in srgb, var(--accent) 11%, var(--surface));
            border-color: color-mix(in srgb, var(--accent) 48%, var(--border));
            box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 12%, transparent);
            color: var(--accent-strong);
        }

        .filter-chip-clear {
            background: var(--surface);
            color: var(--muted);
        }

        .ticket-label-list {
            align-items: center;
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
        }

        .ticket-label-chip {
            min-height: 30px;
        }

        code {
            background: var(--surface-muted);
            border: 1px solid var(--border);
            border-radius: var(--wf-radius);
            color: var(--text);
            padding: 1px var(--wf-space-1);
            font-family: var(--wf-font-mono);
            font-weight: 400;
        }

        /* Mono ships regular and medium. Resetting code itself also prevents
           a bold link or label from asking it for an unvendored 600 face. */
        b code,
        strong code,
        code b,
        code strong,
        .text-link code,
        .code-block b,
        .code-block strong {
            font-weight: 500;
        }

        .support-reference {
            align-items: center;
            display: inline-flex;
            gap: 6px;
            white-space: nowrap;
        }

        .support-reference-copy {
            align-items: center;
            background: transparent;
            border: var(--wf-border) solid var(--wf-rule-control);
            border-radius: var(--wf-radius);
            color: var(--muted);
            cursor: pointer;
            display: inline-flex;
            font-size: var(--wf-text-label);
            font-weight: 600;
            min-height: 28px;
            padding: 0 8px;
        }

        .support-reference-copy:hover,
        .support-reference-copy:focus-visible {
            background: var(--surface-muted);
            color: var(--accent-strong);
            outline: none;
        }

        .support-reference-copy[data-copy-state="copied"] {
            border-color: color-mix(in srgb, var(--accent) 38%, var(--border));
            color: var(--accent-strong);
        }

        .code-block {
            margin: 0;
            overflow-x: auto;
            padding: var(--wf-space-4) var(--wf-space-5);
            border-top: 1px solid var(--border);
            background: var(--surface-muted);
            color: var(--text);
            font-family: var(--wf-font-mono);
            font-weight: 400;
            font-size: var(--wf-text-code);
            line-height: 1.55;
            white-space: pre;
        }

        .code-block code {
            display: block;
            padding: 0;
            border: 0;
            background: transparent;
        }

        /* The two backgrounds below stay literally white on purpose. This frame
           renders a replay of the VISITOR'S page, which is their design, not
           ours -- tinting it with our surface token would repaint a customer's
           site dark and misrepresent what the visitor is looking at. */
        .cobrowse-preview-frame {
            background: var(--surface-muted);
            border-top: 1px solid var(--border);
            padding: 16px;
        }

        .cobrowse-preview-scale {
            height: 360px;
            overflow: hidden;
            border: 1px solid var(--border);
            border-radius: var(--wf-radius);
            background: #ffffff;
        }

        .cobrowse-preview {
            display: block;
            width: 100%;
            height: 100%;
            border: 0;
            background: #ffffff;
            transform-origin: 0 0;
        }

        .live-update {
            border-top: 1px solid var(--border);
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
            padding: 14px var(--wf-space-5);
        }

        .live-update strong {
            display: block;
        }

        .live-update .lede {
            margin-top: 2px;
        }

        .live-update[data-state="available"] {
            background: var(--surface-muted);
        }

        .live-update[data-state="pending"] {
            background: color-mix(in srgb, var(--accent) 6%, var(--surface));
        }

        .live-update[data-state="fulfilled"] {
            background: color-mix(in srgb, var(--accent) 10%, var(--surface));
        }

        .live-update[data-state="delayed"] {
            background: color-mix(in srgb, var(--wf-signal-hold) 12%, var(--wf-surface));
        }

        .live-update[data-state="exhausted"] {
            background: color-mix(in srgb, var(--wf-signal-hold) 12%, var(--wf-surface));
        }

        .live-update[data-state="expired"] {
            background: color-mix(in srgb, var(--danger) 7%, var(--surface));
        }

        [hidden] {
            display: none !important;
        }

        /* ── The transcript (ADR 0014) ─────────────────────────────────────
           The widget has always rendered this as a conversation -- agent
           replies to one side, in their own bubble. The agent's own view
           stacked both sides full width under a header reading "Messages ·
           3 total", so the two halves of the same exchange used opposite
           metaphors and only the agent got the log table.

           .message-card is deliberately NOT included here: tickets use it for
           notes and updates, which are cards, not dialogue. */
        .message-list {
            display: flex;
            flex-direction: column;
            gap: var(--wf-space-3);
            padding: var(--wf-space-5);
        }

        .message-card {
            border: var(--wf-border) solid var(--border);
            border-radius: var(--wf-radius);
            padding: 14px;
        }

        .message-card.agent-message {
            background: var(--surface-muted);
        }

        .message {
            max-width: 74%;
            min-width: 0;
            border: var(--wf-border) solid var(--wf-rule);
            border-radius: var(--wf-radius);
            padding: 9px 12px;
            background: var(--wf-surface);
        }

        /* The visitor sits left and carries the site's colour: on a desk
           covering many sites, whose customer is speaking is the first thing
           an agent needs. */
        .message.visitor {
            align-self: flex-start;
            border-left: var(--wf-rail) solid var(--wf-conversation-site, var(--wf-rule-firm));
        }

        /* The agent sits right and recedes. An agent re-reading a thread is
           looking for what the visitor said; their own replies are context. */
        .message.agent {
            align-self: flex-end;
            background: var(--wf-surface-2);
        }

        .message.grouped {
            margin-top: calc(var(--wf-space-3) * -1 + 2px);
        }

        .message.agent .message-meta {
            justify-content: flex-end;
        }

        /* A message with neither text nor an attachment used to render as an
           empty bordered box with a timestamp, which reads as a rendering bug
           rather than as what it is. */
        .message-empty {
            margin: 0;
            color: var(--wf-muted);
            font-style: italic;
        }

        .empty-state {
            color: var(--muted);
        }

        .empty-state strong {
            color: var(--text);
            display: block;
        }

        .empty-state-actions {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin-top: 14px;
        }

        .empty-state-actions .button {
            margin-top: 0;
        }

        .message-meta {
            color: var(--muted);
            display: flex;
            flex-wrap: wrap;
            font-size: var(--wf-text-small);
            gap: 8px;
            justify-content: space-between;
        }

        .message-time {
            white-space: nowrap;
        }

        .message-status-line {
            display: inline-flex;
            flex-wrap: wrap;
            gap: 8px;
            justify-content: flex-end;
        }

        .message-seen {
            color: var(--accent-strong);
            font-weight: 600;
            white-space: nowrap;
        }

        .message-body {
            margin: 10px 0 0;
            white-space: pre-wrap;
        }

        .message.grouped .message-body {
            margin-top: 6px;
        }

        .message .button {
            margin-top: 12px;
        }

        .message-attachments {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 10px;
        }

        .message-attachment {
            text-decoration: none;
        }

        .message-attachment-image {
            border: 1px solid var(--border);
            border-radius: var(--wf-radius);
            display: block;
            max-height: 240px;
            max-width: 100%;
        }

        .message-attachment-file {
            align-items: center;
            background: var(--surface-muted);
            border: 1px solid var(--border);
            border-radius: var(--wf-radius);
            color: var(--text);
            display: inline-flex;
            font-size: var(--wf-text-ui);
            gap: 8px;
            padding: 8px 10px;
        }

        .message-attachment-file:hover {
            border-color: var(--accent-strong);
        }

        .message-attachment-name {
            font-weight: 600;
            max-width: 220px;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        .reply-attachments-field {
            display: grid;
            gap: 10px;
        }

        .reply-attach-button {
            justify-self: start;
        }

        .reply-attachments {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            list-style: none;
            margin: 0;
            padding: 0;
        }

        .reply-attachments[hidden] {
            display: none;
        }

        .reply-attach-chip {
            align-items: center;
            background: var(--surface-muted);
            border: 1px solid var(--border);
            border-radius: var(--wf-radius);
            color: var(--text);
            display: inline-flex;
            font-size: var(--wf-text-small);
            gap: 8px;
            max-width: 100%;
            padding: 4px 6px 4px 12px;
        }

        .reply-attach-chip--error {
            background: var(--surface);
            border-color: color-mix(in srgb, var(--wf-signal-stop) 55%, var(--wf-rule));
            color: var(--wf-signal-stop);
        }

        .reply-attach-chip-name {
            font-weight: 600;
            max-width: 180px;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        .reply-attach-chip-state {
            color: var(--muted);
            font-size: var(--wf-text-label);
        }

        .reply-attach-chip--error .reply-attach-chip-state {
            color: var(--wf-signal-stop);
        }

        .reply-attach-chip-remove {
            background: transparent;
            border: 0;
            color: var(--muted);
            cursor: pointer;
            /* A glyph, sized as an icon rather than as type. */
            font-size: 1.05rem;
            font-weight: 600;
            line-height: 1;
            padding: 0 2px;
        }

        .reply-attach-chip-remove:hover {
            color: var(--wf-signal-stop);
        }

        .details-disclosure {
            border: 1px solid var(--border);
            border-radius: var(--wf-radius);
            background: var(--surface-muted);
        }

        .details-disclosure__summary {
            color: var(--muted);
            cursor: pointer;
            font-size: var(--wf-text-small);
            font-weight: 600;
            padding: 10px 14px;
        }

        .details-disclosure__summary:hover {
            color: var(--text);
        }

        .details-disclosure[open] .details-disclosure__summary {
            border-bottom: 1px solid var(--border);
            color: var(--text);
        }

        .details-disclosure__body {
            display: grid;
            gap: 14px;
            padding: 14px;
        }

        .section-form-row {
            align-items: center;
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
        }

        .section-form-row .section-form {
            margin: 0;
        }

        .reply-workspace {
            display: grid;
            grid-template-columns: minmax(0, 1fr) minmax(260px, 340px);
            background: var(--surface);
            border-top: var(--wf-border) solid var(--border);
        }

        .reply-workspace > * + * {
            border-left: var(--wf-border) solid var(--border);
        }

        .reply-workspace .section-form {
            background: var(--surface);
        }

        /* The gap used to be painted by this element's own background, so the
           three cells the content did not fill rendered as one solid grey block
           beside it -- the same defect .meta-grid had. Items draw their own
           hairline instead, and the strip takes only the width it needs. */
        .reply-context-strip {
            display: flex;
            flex-wrap: wrap;
            gap: 1px;
            overflow: hidden;
            margin-bottom: var(--wf-space-4);
            border: var(--wf-border) solid var(--border);
            border-radius: var(--wf-radius);
            background: var(--surface);
        }

        .reply-context-item {
            min-width: 0;
            flex: 1 1 200px;
            padding: 12px;
            background: var(--surface-muted);
            box-shadow: 0 0 0 1px var(--border);
        }

        .reply-assist {
            background: var(--surface-muted);
            padding: var(--wf-space-5);
        }

        .reply-assist h3 {
            margin: 0;
            font-size: var(--wf-text-body);
        }

        .reply-template-preview {
            margin-top: 14px;
            padding: 14px;
            border: 1px solid var(--border);
            border-radius: var(--wf-radius);
            background: var(--surface);
        }

        .reply-template-preview p {
            margin: 8px 0 0;
            color: var(--muted);
            white-space: pre-wrap;
        }

        .reply-copilot-heading {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
        }

        .reply-template-preview .section-actions {
            justify-content: flex-start;
            margin-top: 14px;
        }

        .timeline-list {
            display: grid;
            gap: 0;
            padding: 0;
        }

        .timeline-item {
            border-bottom: 1px solid var(--border);
            padding: var(--wf-space-4) var(--wf-space-5);
        }

        .timeline-item:last-child {
            border-bottom: 0;
        }

        .timeline-content {
            border-left: 4px solid var(--border);
            padding-left: 14px;
        }

        .timeline-item.visitor-message .timeline-content {
            border-color: var(--accent);
        }

        .timeline-item.agent-message .timeline-content {
            border-color: var(--accent-strong);
            background: color-mix(in srgb, var(--surface-muted) 65%, transparent);
            border-radius: 0 var(--wf-radius) var(--wf-radius) 0;
            padding-bottom: 12px;
            padding-top: 12px;
        }

        .timeline-item.internal-note .timeline-content {
            border-color: var(--wf-signal-hold);
        }

        .operator-activity-details {
            margin-top: 14px;
        }

        .operator-activity-details > .meta-label {
            margin-bottom: 8px;
        }

        .timeline-meta {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 4px;
            color: var(--muted);
            font-size: var(--wf-text-small);
        }

        @media (max-width: 1100px) {
            .topbar-inner {
                grid-template-columns: 1fr;
                grid-template-areas:
                    "main"
                    "nav"
                    "actions";
                padding: 16px 0;
            }

            .app-nav {
                border-top: 0;
                margin-top: 0;
                padding-top: 0;
            }

            .app-nav,
            .topbar-actions {
                justify-content: flex-start;
            }
        }

        @media (max-width: 640px) {
            /* Phones get thumb-scrollable single rows for the primary nav and
               workspace tabs instead of multi-row wrapping that pushes the
               work below the fold. */
            .app-nav {
                flex-wrap: nowrap;
                overflow-x: auto;
                -webkit-overflow-scrolling: touch;
                scrollbar-width: none;
                padding-bottom: 8px;
            }

            .app-nav::-webkit-scrollbar {
                display: none;
            }

            .app-nav-link {
                white-space: nowrap;
            }

            .tabs__list {
                flex-wrap: nowrap;
                overflow-x: auto;
                -webkit-overflow-scrolling: touch;
                scrollbar-width: none;
            }

            .tabs__list::-webkit-scrollbar {
                display: none;
            }

            .tabs__tab {
                white-space: nowrap;
                padding: 10px 10px;
            }

            .topbar-actions {
                flex-wrap: wrap;
            }

            .topbar-actions input {
                flex: 1 1 160px;
                min-width: 0;
                max-width: 100%;
            }

            .section-header {
                align-items: flex-start;
                flex-direction: column;
            }

            .section-actions {
                justify-content: flex-start;
            }

            .meta-grid {
                grid-template-columns: 1fr;
            }

            .automation-rule-basics,
            .automation-builder-row {
                grid-template-columns: 1fr;
            }

            .management-link {
                grid-template-columns: 1fr;
            }

            .filter-summary {
                flex-direction: column;
            }

            .filter-chips {
                justify-content: flex-start;
            }

            .reply-workspace,
            .reply-context-strip {
                grid-template-columns: 1fr;
            }
        }
        /* Tickets keep one checkbox and one shortcut link per row at every
           width. Secondary columns share their renderer with a mobile-only
           native disclosure; the desktop table keeps its original columns. */
        .wf-ticket-queue .wf-ticket-mobile-label,
        .wf-ticket-queue .wf-ticket-mobile-details {
            display: none;
        }

        .wf-ticket-select-all,
        .wf-ticket-select {
            display: inline-flex;
            align-items: center;
        }

        @media (max-width: 700px) {
            #tickets [data-ticket-bulk-form] .wf-bulk-toolbar select {
                min-width: 0;
                max-width: 100%;
            }

            .wf-ticket-queue-wrap {
                overflow: visible;
            }

            .wf-ticket-queue,
            .wf-ticket-queue thead,
            .wf-ticket-queue tbody {
                display: block;
                width: 100%;
            }

            .wf-ticket-queue thead tr {
                display: block;
            }

            /* Keep column headings available to assistive technology while
               leaving the original select-all control in reach on phones. */
            .wf-ticket-queue thead th:not(.wf-queue-select) {
                position: absolute;
                width: 1px;
                height: 1px;
                padding: 0;
                margin: -1px;
                overflow: hidden;
                clip: rect(0, 0, 0, 0);
                clip-path: inset(50%);
                white-space: nowrap;
                border: 0;
            }

            .wf-ticket-queue thead .wf-ticket-mobile-details {
                display: block;
            }

            .wf-ticket-queue thead .wf-queue-select {
                display: block;
                width: 100%;
                padding: var(--wf-space-2) var(--wf-space-3);
                text-align: left;
            }

            .wf-ticket-select-all {
                gap: var(--wf-space-2);
                min-height: 44px;
                cursor: pointer;
            }

            .wf-ticket-select {
                justify-content: center;
                width: 44px;
                min-height: 44px;
                cursor: pointer;
            }

            .wf-ticket-queue tbody tr {
                display: grid;
                grid-template-columns: 44px minmax(0, 1fr);
                gap: var(--wf-space-2) var(--wf-space-2);
                margin-top: var(--wf-space-3);
                padding: var(--wf-space-3);
                border: var(--wf-border) solid var(--wf-rule);
                border-left: var(--wf-rail) solid var(--wf-row-site, var(--wf-rule-firm));
                background: var(--wf-surface);
            }

            .wf-ticket-queue tbody td {
                grid-column: 2;
                min-width: 0;
                width: auto;
                padding: 0;
                border: 0;
                font-size: var(--wf-text-small);
                white-space: normal;
                overflow-wrap: anywhere;
            }

            .wf-ticket-queue tbody .wf-ticket-secondary {
                display: none;
            }

            .wf-ticket-queue tbody tr:hover td,
            .wf-ticket-queue [data-queue-bulk-row][data-selected] td {
                background: transparent;
            }

            .wf-ticket-queue tbody .wf-queue-select {
                grid-column: 1;
                grid-row: 1;
                display: flex;
                align-items: flex-start;
                justify-content: center;
                width: 44px;
                padding: 0;
            }

            .wf-ticket-queue input[data-queue-select],
            .wf-ticket-queue input[data-queue-select-all] {
                width: 24px;
                height: 24px;
                margin: var(--wf-space-2);
                flex: none;
            }

            .wf-ticket-queue tbody .wf-queue-subject {
                grid-row: 1;
                min-width: 0;
                border-left: 0;
                font-size: var(--wf-text-body);
            }

            .wf-ticket-queue .wf-queue-subject > a {
                display: block;
                padding-block: var(--wf-space-2);
            }

            .wf-ticket-queue .wf-ticket-status {
                grid-row: 2;
            }

            .wf-ticket-queue .wf-ticket-next-step {
                grid-row: 3;
            }

            .wf-ticket-queue .wf-ticket-owner {
                grid-row: 4;
            }

            .wf-ticket-queue .wf-ticket-timing {
                grid-row: 5;
            }

            .wf-ticket-queue tbody .wf-ticket-mobile-details {
                display: block;
                grid-row: 6;
            }

            .wf-ticket-queue .wf-ticket-mobile-label {
                display: block;
                color: var(--wf-muted);
                font-family: var(--wf-font-cond);
                font-size: var(--wf-text-label);
                font-weight: 600;
            }

            .wf-ticket-queue .wf-queue-preview,
            .wf-ticket-queue .wf-queue-assignee,
            .wf-ticket-queue .wf-queue-cobrowse,
            .wf-ticket-queue .wf-queue-state,
            .wf-ticket-queue .wf-queue-site,
            .wf-ticket-queue .wf-queue-mark {
                max-width: 100%;
                white-space: normal;
                overflow: visible;
                text-overflow: clip;
                overflow-wrap: anywhere;
            }

            .wf-ticket-queue .wf-queue-preview {
                font-size: var(--wf-text-small);
            }

            .wf-ticket-queue .wf-queue-state,
            .wf-ticket-queue .wf-queue-site,
            .wf-ticket-queue .wf-queue-mark {
                align-items: baseline;
            }

            .wf-ticket-queue .wf-ticket-detail-list {
                display: grid;
                gap: var(--wf-space-3);
                margin: 0;
            }

            .wf-ticket-detail-list dt {
                color: var(--wf-muted);
                font-size: var(--wf-text-label);
                font-weight: 600;
            }

            .wf-ticket-detail-list dd {
                margin: var(--wf-space-1) 0 0;
            }

            .wf-ticket-queue .ticket-label-chip {
                max-width: 100%;
                white-space: normal;
                overflow-wrap: anywhere;
            }

            .wf-ticket-queue .details-disclosure__summary {
                min-height: 44px;
                padding: var(--wf-space-3);
            }

            .wf-ticket-queue [data-queue-bulk-row][data-selected] {
                background: color-mix(in srgb, var(--wf-brand) 9%, var(--wf-surface));
            }

            .wf-ticket-queue [data-agent-shortcut-row][data-shortcut-active] {
                outline: 2px solid var(--wf-brand);
                outline-offset: 2px;
            }

            .wf-ticket-queue [data-agent-shortcut-row][data-shortcut-active] td:first-child {
                box-shadow: none;
            }
        }

    </style>
</head>
<body>
    @if ($agent && $account)
        @php
            $workItems = [];

            if ($agent->hasAnyAccountPermission(\App\Enums\AccountPermission::ViewConversations, \App\Enums\AccountPermission::ManageTickets)) {
                $workItems[] = ['label' => __('nav.items.dashboard'), 'icon' => 'dashboard', 'href' => route('dashboard'), 'active' => request()->routeIs('dashboard')];
            }

            if ($agent->hasAnyAccountPermission(\App\Enums\AccountPermission::ViewConversations, \App\Enums\AccountPermission::ManageTickets, \App\Enums\AccountPermission::ManageContacts)) {
                $workItems[] = ['label' => __('nav.items.visitors'), 'icon' => 'visitors', 'href' => route('dashboard.visitors.index'), 'active' => request()->routeIs('dashboard.visitors.*')];
            }

            if ($agent->hasAccountPermission(\App\Enums\AccountPermission::ViewConversations)) {
                $workItems[] = ['label' => __('nav.items.conversations'), 'icon' => 'conversations', 'href' => route('dashboard.conversations.index'), 'active' => request()->routeIs('dashboard.conversations.*')];
            }

            if ($agent->hasAccountPermission(\App\Enums\AccountPermission::ManageTickets)) {
                $workItems[] = ['label' => __('nav.items.tickets'), 'icon' => 'tickets', 'href' => route('dashboard.tickets.index'), 'active' => request()->routeIs('dashboard.tickets.*')];
            }

            if ($agent->hasAccountPermission(\App\Enums\AccountPermission::ViewAlerts)) {
                $workItems[] = ['label' => __('nav.items.alerts'), 'icon' => 'alerts', 'href' => route('dashboard.alerts.index'), 'active' => request()->routeIs('dashboard.alerts.*')];
            }

            // Reporting is account-wide by nature -- it aggregates across every
            // site an agent can see -- so it requires the account-wide report
            // permission, separate from support queue access.
            if ($agent->hasAccountPermission(\App\Enums\AccountPermission::ViewReports)) {
                $workItems[] = ['label' => __('nav.items.reports'), 'icon' => 'reports', 'href' => route('dashboard.reports.index'), 'active' => request()->routeIs('dashboard.reports.*')];
            }

            $manageItems = [];

            if ($agent->hasAnyAccountPermission(
                \App\Enums\AccountPermission::ManageSites,
                \App\Enums\AccountPermission::ManageSiteAccess,
                \App\Enums\AccountPermission::ManagePrivacySettings,
                \App\Enums\AccountPermission::ManageIntegrations,
                \App\Enums\AccountPermission::ViewAudit,
                \App\Enums\AccountPermission::ViewConversations,
                \App\Enums\AccountPermission::ManageTickets,
            )) {
                $manageItems[] = ['label' => __('nav.items.sites'), 'icon' => 'sites', 'href' => route('dashboard.sites.index'), 'active' => request()->routeIs('dashboard.sites.*')];
            }

            $manageItems[] = ['label' => __('nav.items.account'), 'icon' => 'account', 'href' => route('dashboard.account.show'), 'active' => request()->routeIs('dashboard.account.*')];

            if ($agent->isPlatformOperator()) {
                $manageItems[] = ['label' => __('nav.items.operator'), 'icon' => 'operator', 'href' => route('operator.dashboard'), 'active' => request()->routeIs('operator.*')];
            }

            // The breadcrumb names where you are. The active navigation item is
            // the honest answer when there is one; the page title covers the
            // screens that sit outside the rail, like Profile.
            // A rail label or, for the screens outside the rail like Profile,
            // the page title. Both are now in the document's own language --
            // the rail was the reason this needed a `lang` of its own, and the
            // rail is extracted.
            $commandNavigationItems = collect($workItems)->concat($manageItems)->values();
            $currentLabel = $commandNavigationItems->firstWhere('active')['label'] ?? $title;
            // Where the middle crumb goes when a surface has sections of its
            // own. It was hard-coded to the operator console while that was
            // the only such surface, which would have sent the account's
            // "Account" crumb -- for agents who are not operators -- to a 403.
            $currentHref = $commandNavigationItems->firstWhere('active')['href'] ?? route('dashboard');
        @endphp

        <div class="wf-app">
            <aside class="wf-rail">
                <a class="wf-mark" href="{{ route('dashboard') }}">
                    <span class="wf-mark-planes" aria-hidden="true"><i></i><i></i><i></i></span>
                    <span class="wf-mark-name">Wayfindr</span>
                </a>

                @if ($context)
                    {{-- The rail in a context: its sections replace the
                         product's, and the way out is the first thing in it.
                         The command palette still reaches every destination. --}}
                    <div class="wf-context-head">
                        <a class="wf-context-back" href="{{ $context['back']['href'] }}">
                            <x-icon name="chevron-left" :size="14" />
                            <span>{{ $context['back']['label'] }}</span>
                        </a>

                        <p class="wf-context-title"{!! ! empty($context['color']) ? ' style="--rail-context-color: var('.e($context['color']).')"' : '' !!}>
                            <x-icon :name="$context['icon']" />
                            <span{!! ($context['titleLang'] ?? null) !== null ? ' lang="'.e($context['titleLang']).'"' : '' !!}>{{ $context['title'] }}</span>
                        </p>
                    </div>

                    <nav class="wf-nav wf-context-nav" aria-label="{{ $context['label'] }}">
                        @foreach ($context['groups'] as $group)
                            @if (filled($group['label'] ?? null))
                                <p class="wf-context-heading">{{ $group['label'] }}</p>
                            @endif

                            @foreach ($group['sections'] as $section)
                                <a
                                    class="wf-context-link"
                                    href="{{ $section['href'] }}"
                                    @if ($section['active']) aria-current="page" @endif
                                >{{ $section['label'] }}</a>
                            @endforeach
                        @endforeach
                    </nav>
                @else
                    <nav class="wf-nav" aria-label="{{ __('nav.regions.primary') }}">
                        <p class="wf-nav-heading">{{ __('nav.groups.work') }}</p>
                        @foreach ($workItems as $item)
                            <a class="wf-nav-link" href="{{ $item['href'] }}" @if ($item['active']) aria-current="page" @endif>
                                <x-icon :name="$item['icon']" />
                                <span>{{ $item['label'] }}</span>
                            </a>
                        @endforeach

                        <p class="wf-nav-heading">{{ __('nav.groups.manage') }}</p>
                        @foreach ($manageItems as $item)
                            <a class="wf-nav-link" href="{{ $item['href'] }}" @if ($item['active']) aria-current="page" @endif>
                                <x-icon :name="$item['icon']" />
                                <span>{{ $item['label'] }}</span>
                            </a>
                        @endforeach
                    </nav>
                @endif

                <div class="wf-rail-foot">
                    <div class="wf-theme" role="group" aria-label="{{ __('nav.regions.theme') }}" data-wf-theme-group>
                        <button type="button" data-wf-theme-set="system" aria-pressed="true">{{ __('nav.theme.system') }}</button>
                        <button type="button" data-wf-theme-set="light" aria-pressed="false">{{ __('nav.theme.light') }}</button>
                        <button type="button" data-wf-theme-set="dark" aria-pressed="false">{{ __('nav.theme.dark') }}</button>
                    </div>

                    <a class="wf-identity" href="{{ route('dashboard.profile.show') }}">
                        <span class="wf-identity-name" lang="">{{ $agent->name }}</span>
                        <span class="wf-identity-sub" lang="">{{ $account->name }}</span>
                    </a>

                    <form class="wf-signout" method="POST" action="{{ route('logout') }}">
                        @csrf
                        <button type="submit">{{ __('nav.sign_out') }}</button>
                    </form>
                </div>
            </aside>

            <div class="wf-main">
                <header class="wf-topbar">
                    <nav class="wf-crumbs" aria-label="{{ __('nav.regions.breadcrumb') }}">
                        <a href="{{ route('dashboard') }}" lang="">{{ $account->name }}</a>
                        <x-icon name="chevron-right" :size="13" />
                        @if ($crumb)
                            <a href="{{ $currentHref }}">{{ $currentLabel }}</a>
                            <x-icon name="chevron-right" :size="13" />
                            <span class="wf-crumb-current">{{ $crumb }}</span>
                        @else
                            <span class="wf-crumb-current">{{ $currentLabel }}</span>
                        @endif
                    </nav>

                    <form class="wf-topbar-search" method="GET" action="{{ route('dashboard.support-code.lookup') }}" aria-label="{{ __('nav.regions.search') }}">
                        <label class="sr-only" for="shell_support_code">{{ __('nav.search.label') }}</label>
                        <input id="shell_support_code" name="support_code" type="search" placeholder="{{ __('nav.search.placeholder') }}" autocomplete="off" data-agent-shortcut-search>
                        <button type="submit">{{ __('nav.search.submit') }}</button>
                    </form>

                    <x-agent-command-palette :navigation-items="$commandNavigationItems" />
                    <x-agent-shortcut-reference />
                </header>

                <main class="page">
                    <x-active-break-glass-banner :agent="$agent" :account="$account" />

                    @if (session('support_code_lookup_result'))
                        <p class="status-message">{{ session('support_code_lookup_result') }}</p>
                    @endif

                    @if (session('support_code_lookup_status'))
                        <div class="empty empty-state" role="status">
                            <strong>{{ session('support_code_lookup_status') }}</strong>
                            <p>{{ __('nav.search.help') }}</p>
                            <p>{{ __('nav.search.scope') }}</p>
                        </div>
                    @endif

                    {{ $slot }}
                </main>
            </div>
        </div>
    @else
        {{ $slot }}
    @endif
    <script>
        (function () {
            function fallbackCopy(value) {
                var textarea = document.createElement('textarea');
                textarea.value = value;
                textarea.setAttribute('readonly', 'readonly');
                textarea.style.position = 'fixed';
                textarea.style.top = '-9999px';
                document.body.appendChild(textarea);
                textarea.select();

                try {
                    document.execCommand('copy');
                } finally {
                    document.body.removeChild(textarea);
                }
            }

            function markCopied(button) {
                var defaultLabel = button.getAttribute('data-copy-default-label') || 'Copy';
                var successLabel = button.getAttribute('data-copy-success-label') || 'Copied';

                button.textContent = successLabel;
                button.setAttribute('data-copy-state', 'copied');

                window.setTimeout(function () {
                    button.textContent = defaultLabel;
                    button.removeAttribute('data-copy-state');
                }, 1800);
            }

            function copyValue(value) {
                if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
                    return Promise.race([
                        navigator.clipboard.writeText(value),
                        new Promise(function (_resolve, reject) {
                            window.setTimeout(function () {
                                reject(new Error('Clipboard write timed out.'));
                            }, 250);
                        }),
                    ]).catch(function () {
                        fallbackCopy(value);
                    });
                }

                fallbackCopy(value);

                return Promise.resolve();
            }

            document.addEventListener('click', function (event) {
                var button = event.target.closest('[data-copy-value]');

                if (! button) {
                    return;
                }

                var value = button.getAttribute('data-copy-value') || '';

                if (! value) {
                    return;
                }

                copyValue(value).then(function () {
                    markCopied(button);
                });
            });
        })();
    </script>
    <script>
        (function () {
            var group = document.querySelector('[data-wf-theme-group]');

            if (! group) {
                return;
            }

            var buttons = group.querySelectorAll('[data-wf-theme-set]');

            function stored() {
                try {
                    return localStorage.getItem('wayfindr:theme') || 'system';
                } catch (error) {
                    return 'system';
                }
            }

            function apply(value) {
                if (value === 'dark' || value === 'light') {
                    document.documentElement.setAttribute('data-wf-theme', value);
                } else {
                    // Removing the attribute is what hands control back to the
                    // OS preference. Setting it to "system" would match neither
                    // selector and strand the page on the light palette.
                    document.documentElement.removeAttribute('data-wf-theme');
                }

                buttons.forEach(function (button) {
                    button.setAttribute(
                        'aria-pressed',
                        button.getAttribute('data-wf-theme-set') === value ? 'true' : 'false'
                    );
                });
            }

            apply(stored());

            group.addEventListener('click', function (event) {
                var button = event.target.closest('[data-wf-theme-set]');

                if (! button) {
                    return;
                }

                var value = button.getAttribute('data-wf-theme-set');

                try {
                    localStorage.setItem('wayfindr:theme', value);
                } catch (error) {
                    // Unremembered but still applied for this page.
                }

                apply(value);
            });
        })();
    </script>
    @if ($agent)
        <x-agent-push-logout-cleanup />
        <x-agent-push-ownership-guard :status-endpoint="route('dashboard.profile.push-subscription.status')" />
        @if ($account)
            @if ($agentAlertRealtimeConfig = \App\Support\AgentAlertRealtimeConfig::forAgent($agent))
                <x-agent-alert-stream :config="$agentAlertRealtimeConfig" />
            @endif
            <x-agent-shortcut-script />
        @endif
    @else
        <x-agent-push-guest-cleanup />
    @endif
</body>
</html>
