#!/usr/bin/env bash
#
# Wayfindr one-line installer.
#
#   curl -fsSL https://raw.githubusercontent.com/adamgreenwell/wayfindr/main/scripts/self-host/install.sh \
#     | bash -s -- --app-url https://support.example.com
#
# -- substituting the hostname operators will visit. The example is refused:
# RFC 2606 reserves it, no authority will certify it, and installing it would
# report success over a stack that can answer nothing.
#
# Sets up the official Docker Compose stack in a directory, mints secrets,
# starts the services, waits for health, and prints the /setup URL. With an
# https:// URL, FrankenPHP obtains TLS certificates automatically — DNS for
# the hostname must already point at this machine and ports 80/443 must be
# free. Re-running converges; `--upgrade` pulls the newer image and restarts.

# The whole script is one compound command, closed on the last line, so bash
# reads every byte before it runs any of it. Piped from curl, bash otherwise
# executes as it reads: an early `die` -- no Docker yet, a mistyped flag --
# exits with most of the file unread, and curl prints "(23) Failure writing
# output" under the real error, on exactly the machine that has never run this
# before. It also means a download cut off midway runs nothing rather than a
# prefix. A brace group, not a function, so $@, $0 and exit keep their meaning.
{
set -euo pipefail

RAW_BASE_DEFAULT="https://raw.githubusercontent.com/adamgreenwell/wayfindr"
RELEASES_API="https://api.github.com/repos/adamgreenwell/wayfindr/releases/latest"
TAGS_API="https://api.github.com/repos/adamgreenwell/wayfindr/tags?per_page=100"
# The first release that publishes a release-manifest.json asset (ADR 0013).
# Below this a missing manifest is the truth; at or above it, it is a fault.
MANIFEST_CONTRACT_FROM="0.1.0"
# Staged updater protocol; older release installers must not take control.
WAYFINDR_UPGRADE_PROTOCOL=1
ACTIVE_IMAGE_ID=""
UPGRADE_IDENTITY_PROBE=""
REF=""
IMAGE_TAG=""
PRERELEASE=0
APP_URL=""
MAIL_FROM="support@example.com"
BEHIND_PROXY=0
TARGET_DIR="$PWD/wayfindr"
SOURCE_DIR=""
INSTALLED_IMAGE=""
UPGRADE=0
NO_START=0

usage() {
    cat <<'USAGE'
Usage:
  install.sh --app-url <url> [options]
  install.sh --upgrade [--dir <path>]

Options:
  --app-url <url>   Public URL, or a bare host. A real domain gets a public
                    certificate on 443. Hosts no public CA can issue for
                    (localhost, IP literals, .local/.localhost/.internal/
                    .home.arpa/.test, single-label names) get a locally-issued
                    one, on whatever port the URL names -- so
                    https://localhost:2345 works. Without a scheme, loopback
                    assumes http:// and everything else https://.
  --dir <path>      Install directory. Defaults to ./wayfindr.
  --mail-from <a>   Mail from address placeholder. Defaults to support@example.com.
  --behind-proxy    Your own reverse proxy terminates TLS; every bind stays on
                    loopback and you point the proxy at 127.0.0.1:8000.
  --ref <git-ref>   Git ref to fetch stack files from. Defaults to the latest
                    release tag (main before the first release), keeping the
                    stack files aligned with the image the install pulls.
  --upgrade         Pull the newer image and restart an existing install.
  --no-start        Prepare files and env but do not start the stack.
  --source-dir <p>  Internal: copy stack files from a local checkout instead
                    of downloading (used by the repo smoke tests).
  -h, --help        Show this help.
USAGE
}

# Read a key from the environment file the way everything that consumes it does.
#
# dotenv quoting is valid and common - `WAYFINDR_IMAGE="ghcr.io/.../wayfindr:latest"`
# - and Compose, Laravel and this script must all agree on the value. Keeping the
# quotes made an official image classify as custom, so the preflight skipped; an
# acknowledgement never matched the key it was written for; and a declared origin
# failed to parse. Every one of those fails quietly.
env_value() {
    local raw

    # The LAST assignment, not the first. A duplicate key is what an operator
    # produces by appending a line rather than editing the one already there -
    # and Compose and the artifact's Dotenv both take the later value. Reading
    # the earlier one made the installer act on a stale origin or a stale
    # acknowledgement, permit the pull, and hand over to an artifact that reads
    # the newer value and refuses: a working image replaced over a disagreement
    # about which line counts.
    raw="$(grep -E "^[[:space:]]*(export[[:space:]]+)?$1=" "$ENV_FILE" 2>/dev/null \
        | tail -1 \
        | sed -E "s/^[[:space:]]*(export[[:space:]]+)?$1=//" || true)"

    # Trailing CR, for a file written on Windows.
    raw="${raw%$'\r'}"

    case "$raw" in
        \"*)
            # Quoted: the value is what is between the quotes, and anything after
            # the closing one is an inline comment - documented Compose syntax,
            # and left in it made an official image read as a fork.
            raw="${raw#\"}"
            raw="${raw%%\"*}"
            ;;
        \'*)
            raw="${raw#\'}"
            raw="${raw%%\'*}"
            ;;
        *)
            # Unquoted: a `#` preceded by whitespace starts a comment, and
            # trailing whitespace is not part of the value.
            case "$raw" in
                *[[:space:]]\#*) raw="${raw%%[[:space:]]\#*}" ;;
            esac

            # Written as a loop rather than the nested-expansion idiom, which
            # is one layer of quoting away from silently doing nothing.
            while :; do
                case "$raw" in
                    *[[:space:]]) raw="${raw%?}" ;;
                    *) break ;;
                esac
            done
            ;;
    esac

    printf '%s' "$raw"
}

# Whether a value depends on Compose's variable interpolation, which this cannot
# resolve - it has no access to the environment Compose will assemble.
#
# Treated as unknown rather than guessed at, and said out loud. Left to fall
# through, an interpolated image classified as a fork: the preflight skipped
# silently and pin_image() declined to retag, so the upgrade restarted the old
# image with nothing said. Rewriting the line would be worse still, since it
# would destroy the interpolation the operator wrote.
env_interpolated() {
    case "$1" in
        *'$'*) return 0 ;;
        *) return 1 ;;
    esac
}

# Whether the configured image is the official one, which is what makes its tag a
# release this can look up.
is_official_image() {
    case "$1" in
        ghcr.io/adamgreenwell/wayfindr:*|ghcr.io/adamgreenwell/wayfindr@sha256:*) return 0 ;;
        *) return 1 ;;
    esac
}

# GNU coreutils spells this `--decode` and BSD spells it `-D`, and an installer
# runs on whichever the operator has. Chosen once, by asking.
if printf 'eA==' | base64 --decode >/dev/null 2>&1; then
    B64_DECODE="base64 --decode"
else
    B64_DECODE="base64 -D"
fi

unprose() { printf '%s' "$1" | $B64_DECODE 2>/dev/null || printf '%s' "$1"; }

# Advisory notices from the releases this upgrade traverses (ADR 0013).
#
# Printed and never acted on. It takes no exit path and returns nothing, so no
# caller can accidentally make advice block a pull - the separation is in the
# shape of the function, not in a flag every caller has to respect.
report_notices() {
    [ -n "$1" ] || return 0

    printf '\n  \033[1;36mThis release advises:\033[0m\n'
    printf '%s\n' "$1" | while IFS='|' read -r _ key summary detail; do
        [ -n "$key" ] || continue
        printf '    %s - %s\n' "$key" "$(unprose "$summary")"
        [ -n "$detail" ] && printf '      %s\n' "$(unprose "$detail")"
    done
    printf '\n  Nothing here blocks the upgrade. Once it is running,\n'
    printf '  `wayfindr:upgrade-guard` reports which of these still apply.\n\n'
}

say() { printf '\033[1;32m==>\033[0m %s\n' "$*"; }
die() { printf '\033[1;31merror:\033[0m %s\n' "$*" >&2; exit 1; }

# The value for an option that takes one, or a clear failure.
#
# `--app-url --upgrade` would otherwise consume the flag as the URL and
# silently discard it, and a value-taking option in LAST position made the
# bare `shift 2` abort under `set -e` with no message at all. generate-env.sh
# carries the same guard: both are documented entry points.
option_value() {
    case "${2:-}" in
        ''|-*) die "$1 needs a value." ;;
    esac

    printf '%s\n' "$2"
}

# The parse loop below consumes $@ with `shift`, so the hand-off would have
# nothing left to replay. Capture the operator's arguments first — losing --dir
# would silently upgrade a different install than the one they asked for.
WAYFINDR_ORIGINAL_ARGS=("$@")

while [ "$#" -gt 0 ]; do
    case "$1" in
        --app-url) APP_URL="$(option_value "--app-url" "${2:-}")"; shift 2 ;;
        --dir) TARGET_DIR="$(option_value "--dir" "${2:-}")"; shift 2 ;;
        --mail-from) MAIL_FROM="$(option_value "--mail-from" "${2:-}")"; shift 2 ;;
        --behind-proxy) BEHIND_PROXY=1; shift ;;
        --ref) REF="$(option_value "--ref" "${2:-}")"; shift 2 ;;
        --source-dir) SOURCE_DIR="$(option_value "--source-dir" "${2:-}")"; shift 2 ;;
        --upgrade) UPGRADE=1; shift ;;
        --no-start) NO_START=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; die "Unknown option: $1" ;;
    esac
done

# Enrolled installs have a host-owned operation journal and fixed config hashes.
# The terminal controller cannot participate in that ownership protocol. Refuse
# any marker node, including a dangling symlink, before downloads, staging, or
# Docker access; use the managed flow or explicit host recovery instead.
if [ "$UPGRADE" = 1 ] &&
    { [ -e "$TARGET_DIR/.updater-enrolled" ] || [ -L "$TARGET_DIR/.updater-enrolled" ]; }; then
    die "This installation is enrolled with the host updater. Terminal upgrades cannot bypass its operation ownership. Use Operator → Updates for a managed update, or inspect the host updater status and recovery guidance."
fi

command -v docker >/dev/null 2>&1 || die "Docker is required. Install it from https://docs.docker.com/engine/install/ first."
docker compose version >/dev/null 2>&1 || die "The Docker Compose plugin is required (docker compose)."
docker info >/dev/null 2>&1 || die "The Docker daemon is not reachable. Is it running, and can your user access it?"

COMPOSE_FILE="$TARGET_DIR/compose.yml"
ENV_FILE="$TARGET_DIR/.env"

# Stack files and image must describe the same release: without an explicit
# --ref, pin both to the latest release tag. Before the first release the
# API has none and everything follows main/latest.
github_json_tags() {
    # The installer cannot assume jq, Python, PHP, or Node exists on a fresh
    # host. Parse GitHub's response with POSIX awk, validate the whole document,
    # and emit only the schema-correct top-level tag field. A regex over valid
    # JSON could otherwise mistake a nested lookalike for the release to run.
    LC_ALL=C awk -v mode="$1" '
        function is_unescaped_control(character) {
            # JSON rejects U+0000 through U+001F inside strings. Spell the
            # bytes out so DEL (U+007F), which JSON permits, is not rejected by
            # the broader locale-dependent [[:cntrl:]] character class.
            return index("\001\002\003\004\005\006\007\010\011\012\013\014\015\016\017\020\021\022\023\024\025\026\027\030\031\032\033\034\035\036\037", character) > 0
        }

        function skip_whitespace(    character) {
            while (position <= json_length) {
                character = substr(json, position, 1)
                if (character != " " && character != "\t" && character != "\n" && character != "\r") {
                    break
                }
                position++
            }
        }

        function parse_literal(literal) {
            if (substr(json, position, length(literal)) != literal) {
                return 0
            }
            position += length(literal)
            return 1
        }

        function parse_string(    character, escaped, digit) {
            if (substr(json, position, 1) != "\"") {
                return 0
            }
            position++
            parsed_string = ""
            parsed_string_escaped = 0

            while (position <= json_length) {
                character = substr(json, position, 1)
                if (character == "\"") {
                    position++
                    return 1
                }
                if (is_unescaped_control(character)) {
                    return 0
                }
                if (character != "\\") {
                    parsed_string = parsed_string character
                    position++
                    continue
                }

                position++
                escaped = substr(json, position, 1)
                parsed_string_escaped = 1
                if (escaped == "u") {
                    for (digit = 1; digit <= 4; digit++) {
                        if (substr(json, position + digit, 1) !~ /^[0-9a-fA-F]$/) {
                            return 0
                        }
                    }
                    position += 5
                } else if (escaped ~ /^[\"\\\/bfnrt]$/) {
                    position++
                } else {
                    return 0
                }
            }

            return 0
        }

        function parse_number(    character) {
            if (substr(json, position, 1) == "-") {
                position++
            }

            character = substr(json, position, 1)
            if (character == "0") {
                position++
            } else if (character ~ /^[1-9]$/) {
                do {
                    position++
                    character = substr(json, position, 1)
                } while (character ~ /^[0-9]$/)
            } else {
                return 0
            }

            if (substr(json, position, 1) == ".") {
                position++
                if (substr(json, position, 1) !~ /^[0-9]$/) {
                    return 0
                }
                while (substr(json, position, 1) ~ /^[0-9]$/) {
                    position++
                }
            }

            character = substr(json, position, 1)
            if (character == "e" || character == "E") {
                position++
                character = substr(json, position, 1)
                if (character == "+" || character == "-") {
                    position++
                }
                if (substr(json, position, 1) !~ /^[0-9]$/) {
                    return 0
                }
                while (substr(json, position, 1) ~ /^[0-9]$/) {
                    position++
                }
            }

            return 1
        }

        function parse_array(depth, role,    character, previous_tag_count) {
            if (depth > 64) {
                return 0
            }
            position++
            skip_whitespace()
            if (substr(json, position, 1) == "]") {
                position++
                return 1
            }

            while (position <= json_length) {
                if (role == "tags") {
                    if (substr(json, position, 1) != "{") {
                        return 0
                    }
                    previous_tag_count = tag_count
                    if (!parse_object(depth + 1, "tag") || tag_count != previous_tag_count + 1) {
                        return 0
                    }
                } else if (!parse_value(depth + 1)) {
                    return 0
                }
                skip_whitespace()
                character = substr(json, position, 1)
                if (character == "]") {
                    position++
                    return 1
                }
                if (character != ",") {
                    return 0
                }
                position++
                skip_whitespace()
            }

            return 0
        }

        function finish_object(role, target_count, item_tag) {
            if (role == "release") {
                if (target_count != 1) return 0
                release_tag = item_tag
            } else if (role == "tag") {
                if (target_count != 1) return 0
                tag_values[++tag_count] = item_tag
            }
            return 1
        }

        function parse_object(depth, role,    character, key, key_escaped, target_count, item_tag) {
            if (depth > 64) {
                return 0
            }
            position++
            skip_whitespace()
            if (substr(json, position, 1) == "}") {
                position++
                return finish_object(role, target_count, item_tag)
            }

            while (position <= json_length) {
                if (!parse_string()) {
                    return 0
                }
                key = parsed_string
                key_escaped = parsed_string_escaped
                skip_whitespace()
                if (substr(json, position, 1) != ":") {
                    return 0
                }
                position++
                skip_whitespace()

                if (!key_escaped && ((role == "release" && key == "tag_name") || (role == "tag" && key == "name"))) {
                    target_count++
                    if (target_count != 1 || !parse_string() || parsed_string_escaped) {
                        return 0
                    }
                    item_tag = parsed_string
                } else if (!parse_value(depth + 1)) {
                    return 0
                }
                skip_whitespace()
                character = substr(json, position, 1)
                if (character == "}") {
                    position++
                    return finish_object(role, target_count, item_tag)
                }
                if (character != ",") {
                    return 0
                }
                position++
                skip_whitespace()
            }

            return 0
        }

        function parse_value(depth,    character) {
            if (depth > 64) {
                return 0
            }
            skip_whitespace()
            character = substr(json, position, 1)
            if (character == "{") return parse_object(depth, "")
            if (character == "[") return parse_array(depth, "")
            if (character == "\"") return parse_string()
            if (character == "-" || character ~ /^[0-9]$/) return parse_number()
            if (character == "t") return parse_literal("true")
            if (character == "f") return parse_literal("false")
            if (character == "n") return parse_literal("null")
            return 0
        }

        {
            if (NR > 1) json = json "\n"
            json = json $0
        }

        END {
            position = 1
            json_length = length(json)
            skip_whitespace()
            if (mode == "release" && substr(json, position, 1) == "{") {
                valid = parse_object(1, "release")
            } else if (mode == "tags" && substr(json, position, 1) == "[") {
                valid = parse_array(1, "tags")
            } else {
                valid = 0
            }
            skip_whitespace()
            if (!valid || position <= json_length) {
                exit 1
            }

            if (mode == "release") {
                print release_tag
            } else {
                print "COUNT:" (tag_count + 0)
                for (tag = 1; tag <= tag_count; tag++) {
                    print tag_values[tag]
                }
            }
        }
    '
}

is_release_tag() {
    # Published images use Docker-compatible ASCII tags. Do not let an
    # otherwise valid JSON string introduce a slash, control byte, or another
    # character that changes the ref/image boundary.
    local LC_ALL=C

    case "$1" in
        v[0-9]*[!0-9A-Za-z._-]*|'') return 1 ;;
        v[0-9]*) return 0 ;;
        *) return 1 ;;
    esac
}

github_api_get() {
    local response curl_exit=0

    GITHUB_API_BODY=""
    GITHUB_API_STATUS=""
    GITHUB_API_ERROR=""

    # Do not use -f: the response status is part of the answer. A 404 from the
    # latest-release endpoint means "try tags", while 403/429/5xx mean GitHub
    # could not answer and must never be restated as "there is no release".
    response="$(curl -sSL -w $'\n%{http_code}' "$1")" || curl_exit=$?

    if [ "$curl_exit" -ne 0 ]; then
        GITHUB_API_ERROR="curl exit $curl_exit"
        return 1
    fi

    GITHUB_API_STATUS="${response##*$'\n'}"
    GITHUB_API_BODY="${response%$'\n'*}"
}

release_discovery_failed() {
    if [ "$UPGRADE" = "1" ]; then
        die "Could not determine the latest published release from GitHub ($1). The failed lookup did not pull or start an image. Retry when GitHub's release API is reachable. An explicit --ref pins the target, but the upgrade preflight still needs the published release history. See https://github.com/adamgreenwell/wayfindr/blob/main/docs/self-hosting/install.md."
    fi

    die "Could not determine the latest published release from GitHub ($1). The failed lookup did not pull or start an image. Choose a tag at https://github.com/adamgreenwell/wayfindr/releases and rerun with --ref vX.Y.Z. See https://github.com/adamgreenwell/wayfindr/blob/main/docs/self-hosting/install.md."
}

resolve_release() {
    local latest tag_names page page_result page_count page_tags

    if [ -n "$REF" ]; then
        # An explicit release tag pins the image too; branches and SHAs have
        # no matching published image, so they run :latest deliberately.
        if is_release_tag "$REF"; then
            IMAGE_TAG="${REF#v}"
            say "Pinned to $REF (stack files and image)."
        else
            say "Using ref $REF with the :latest image (no matching published image for non-tag refs)."
        fi

        return
    fi

    if ! github_api_get "$RELEASES_API"; then
        release_discovery_failed "release API request failed with $GITHUB_API_ERROR"
    fi

    case "$GITHUB_API_STATUS" in
        200)
            if ! latest="$(printf '%s' "$GITHUB_API_BODY" | github_json_tags release)"; then
                release_discovery_failed "release API returned malformed or unexpected JSON with HTTP 200"
            fi

            is_release_tag "$latest" \
                || release_discovery_failed "release API returned HTTP 200 without a usable v* release tag"

            REF="$latest"
            IMAGE_TAG="${latest#v}"
            say "Pinned to release $latest."
            return
            ;;
        404)
            # A repository can publish a v* tag (and therefore an image) without
            # creating a GitHub Release. Only this authoritative "no release"
            # response is allowed to fall back to the tags endpoint.
            ;;
        *)
            release_discovery_failed "release API returned HTTP $GITHUB_API_STATUS"
            ;;
    esac

    # A bare v* git tag publishes an image without creating a GitHub Release —
    # resolve through every tags page before ever considering main. A full
    # first page of newer non-release tags is not evidence that no release tag
    # exists; only a short page closes the list authoritatively.
    page=1
    tag_names=""

    while :; do
        if ! github_api_get "${TAGS_API}&page=${page}"; then
            release_discovery_failed "tags API page $page request failed with $GITHUB_API_ERROR"
        fi

        if [ "$GITHUB_API_STATUS" != "200" ]; then
            release_discovery_failed "tags API page $page returned HTTP $GITHUB_API_STATUS"
        fi

        if ! page_result="$(printf '%s' "$GITHUB_API_BODY" | github_json_tags tags)"; then
            release_discovery_failed "tags API page $page returned malformed or unexpected JSON with HTTP 200"
        fi

        page_count="${page_result%%$'\n'*}"
        page_count="${page_count#COUNT:}"
        page_tags="$(printf '%s\n' "$page_result" | sed '1d')"

        [ -n "$page_tags" ] && tag_names="${tag_names}${page_tags}
"

        [ "$page_count" -lt 100 ] && break

        page=$((page + 1))
        if [ "$page" -gt 20 ]; then
            release_discovery_failed "tags API remained full after 20 pages"
        fi
    done

    latest="$(printf '%s\n' "$tag_names" \
        | LC_ALL=C grep -E '^v[0-9][0-9A-Za-z._-]*$' \
        | sort -V \
        | tail -n 1 || true)"

    if [ -n "$latest" ]; then
        REF="$latest"
        IMAGE_TAG="${latest#v}"
        say "Pinned to release $latest."
    else
        REF="main"
        PRERELEASE=1
        say "No published release found; using main (pre-release mode)."
    fi
}

# Rewrite WAYFINDR_IMAGE, matching every spelling env_value() accepts.
#
# The reader takes leading whitespace, an `export` prefix and quoting; a
# substitution anchored on a bare column-zero assignment does not. A file using
# any other spelling therefore classified as official, was evaluated against the
# newly resolved release, and was never retagged - so Compose went on pulling the
# old tag and the upgrade silently restarted the previous image.
#
# The prefix is captured and put back rather than normalised away, because an
# `export` there may be load-bearing for whatever else sources this file.
set_image() {
    # Do not interpolate an operator's image reference into a sed program.
    # Replace all assignments (the last one wins) and append if it was absent.
    awk -v image="$1" '
        /^[[:space:]]*(export[[:space:]]+)?WAYFINDR_IMAGE=/ {
            prefix = $0
            sub(/WAYFINDR_IMAGE=.*/, "", prefix)
            print prefix "WAYFINDR_IMAGE=" image
            found = 1
            next
        }
        { print }
        END { if (!found) print "WAYFINDR_IMAGE=" image }
    ' "$ENV_FILE" > "$ENV_FILE.new"
    cat "$ENV_FILE.new" > "$ENV_FILE"
    rm -f "$ENV_FILE.new"
}

pin_image() {
    # An operator-supplied WAYFINDR_IMAGE wins; otherwise a resolved release
    # tag pins the published image.
    local configured
    configured="$(env_value WAYFINDR_IMAGE)"

    if [ -n "${WAYFINDR_IMAGE:-}" ]; then
        set_image "$WAYFINDR_IMAGE"
    elif [ -n "$IMAGE_TAG" ] && env_interpolated "$configured"; then
        say "Leaving WAYFINDR_IMAGE alone: it uses variable interpolation."
        printf '    %s\n' "$configured"
        printf '    Rewriting it would replace the expression with a literal tag.\n'
        printf '    Update it yourself to pin %s.\n' "$IMAGE_TAG"
    elif is_official_image "$configured"; then
        set_image "ghcr.io/adamgreenwell/wayfindr:${IMAGE_TAG:-latest}"
    fi
}

# Wait for the new release to actually be serving, and surface it if it refuses.
#
# `compose up -d` returns once the containers are STARTED, not once they are up -
# so a container whose entrypoint refuses to migrate and exits is invisible to
# it. The installer printed "Upgrade complete" over a service that had already
# stopped, with the actionable refusal buried in logs nobody had been told to
# read. An after-pull requirement reaches exactly this path: the preflight
# deliberately lets it through, because the pull is what delivers what the action
# needs, and the artifact is then the thing that refuses.
await_web_start() {
    local tries=0 cid running code this_code local_bind local_url serving

    local_bind="$(env_value WAYFINDR_LOCAL_BIND)"
    local_url="http://${local_bind:-127.0.0.1:8000}"

    while [ "$tries" -lt 60 ]; do
        # `--all`, or a container that has EXITED is not listed - which is
        # precisely the container this is looking for. Without it the refusal
        # went unseen, the loop ran its full two minutes, and the operator got a
        # generic "did not come up" instead of the release's own message.
        #
        # Every id is inspected rather than the first, because a replaced
        # container can still be listed alongside its replacement and nothing
        # promises an order. Running anywhere means still starting; otherwise the
        # first non-zero exit is the one to report.
        running=""
        code=""

        for cid in $(compose ps --all -q web 2>/dev/null || true); do
            if [ "$(docker inspect -f '{{.State.Running}}' "$cid" 2>/dev/null || true)" = "true" ]; then
                running="true"
                break
            fi

            running="false"
            this_code="$(docker inspect -f '{{.State.ExitCode}}' "$cid" 2>/dev/null || true)"

            if [ -n "$this_code" ] && [ "$this_code" != "0" ]; then
                code="$this_code"
                break
            fi

            code="${this_code:-0}"
        done

        if [ -n "$running" ]; then
            if [ "$running" = "false" ] && [ "$code" = "78" ]; then
                printf '\n\033[1;31mTHE NEW RELEASE REFUSED TO START\033[0m\n\n'
                printf '  It needs something done before its migrations may run, and stopped\n'
                printf '  rather than half-upgrading. Its own message:\n\n'
                compose logs --tail 40 web 2>/dev/null || true
                printf '\n  The database has NOT been changed. Do what it asks, then run this again.\n\n'

                return 1
            fi

            if [ "$running" = "false" ] && [ -n "$code" ] && [ "$code" != "0" ]; then
                printf '\n\033[1;31mTHE NEW RELEASE STOPPED\033[0m (exit %s)\n\n' "$code"
                compose logs --tail 40 web 2>/dev/null || true

                return 1
            fi
        fi

        if curl -fs --max-time 2 "$local_url/up" >/dev/null 2>&1; then
            # Alive, which is not the same as serving. `/up` is deliberately
            # exempt from the serving gate so an orchestrator does not restart a
            # release that is refusing on purpose - which means a healthy `/up`
            # with an outstanding after-start action sits in front of a service
            # returning 503 to every user, and reporting the upgrade complete
            # there is the same mistake as reporting it over a stopped container.
            serving="$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "$local_url/" 2>/dev/null || true)"

            # Only a real answer counts. `/up` is database-independent by design,
            # so a broken database or a failed boot shows up as a healthy `/up` in
            # front of 500s - and treating anything-that-is-not-503 as success
            # reported an upgrade complete over exactly that. 4xx is an answer
            # (a login redirect, a 404 on `/`); 5xx and a failed request are not.
            case "$serving" in
                5*|000|'') : ;;
                *) return 0 ;;
            esac
        fi

        tries=$((tries + 1))
        sleep 2
    done

    # Out of patience. A 503 that has persisted this long is the serving gate
    # rather than a slow boot, and it carries the operator's instructions - so it
    # is worth reading back rather than reporting as a generic failure.
    serving="$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "$local_url/" 2>/dev/null || true)"

    if [ "$serving" = "503" ]; then
        printf '\n\033[1;31mTHE RELEASE IS UP BUT WILL NOT SERVE\033[0m\n\n'
        printf '  Migrations ran. Something the release declared must be done before it\n'
        printf '  will answer requests, and it is refusing rather than serving half a\n'
        printf '  service. What it asks for:\n\n'
        curl -s --max-time 5 "$local_url/" 2>/dev/null | sed 's/^/    /' || true
        printf '\n  Do that, then restart the stack. Nothing needs re-running here.\n\n'

        return 1
    fi

    printf '\n\033[1;31mTHE NEW RELEASE DID NOT COME UP\033[0m\n\n'
    printf '  The container is running, but the application answered %s rather than\n' "${serving:-nothing}"
    printf '  serving. Inspect: docker compose -f %s --env-file %s logs web\n\n' "$COMPOSE_FILE" "$ENV_FILE"

    return 1
}

# Collects the declarations for every release this upgrade traverses and refuses
# to pull when one of them needs the operator first (ADR 0013).
#
# This is the good experience, NOT the guarantee. An install whose installer
# predates this has no preflight at all, which is exactly why the artifact
# refuses to migrate on its own. Anything reported here the image reports again
# on start; the difference is that here nothing has been pulled yet.
#
# JSON and version ordering are handled by the CURRENT image's php via
# `compose run`, because Docker is already a hard requirement of this script
# while jq, python and a host php are not. It runs against the image already on
# disk, needs no network, and does not depend on the release being gated.
# php_in_current_image <php-code> [NAME=VALUE]...
#
# Named rather than positional. This grew from three fixed slots to five as the
# checks needed more context, and each addition meant every caller passing empty
# strings for arguments it did not use - which is how a value ends up in the
# wrong slot without anything complaining.
php_in_current_image() {
    local code="$1"
    shift

    local env_args=()

    while [ "$#" -gt 0 ]; do
        env_args+=(-e "$1")
        shift
    done

    # WAYFINDR_IMAGE is pinned for the duration of the probe.
    #
    # compose.yml names the service image `${WAYFINDR_IMAGE:-...}`, and Compose
    # interpolates from the shell environment ahead of --env-file - so an
    # exported override made every one of these probes run, and therefore PULL,
    # the target image. The preflight would have fetched the very release it
    # exists to check before pulling, which defeats before-pull entirely.
    #
    # INSTALLED_IMAGE is the value persisted in the environment file: what is
    # running now, which is what "in the current image" was always supposed to
    # mean.
    #
    # `--pull never` because a probe must never fetch anything. Pinning the name
    # stops it running the target, but a pinned tag that is no longer in the local
    # store - pruned while the old container kept running - would otherwise be
    # PULLED to run the probe. For a moving tag that means downloading the target
    # before a single before-pull requirement has been read.
    #
    # A missing image makes the probe fail, which reads as "this image cannot
    # evaluate the preflight" and skips. That is the right answer: it cannot.
    WAYFINDR_IMAGE="${ACTIVE_IMAGE_ID:-${INSTALLED_IMAGE:-${WAYFINDR_IMAGE:-}}}" \
        compose run --rm --no-deps --pull never -T ${env_args[@]+"${env_args[@]}"} \
        --entrypoint php web -r "$code" 2>/dev/null
}

# The release the ARTIFACT will consider this install to be at, which is not what
# the image tag says. It reads its own state file, and that is the value its floor
# check uses - so a preflight that predicts a different one predicts the wrong
# outcome.
# Whether a tag names one specific release, rather than a moving alias.
#
# The image workflow publishes `{{major}}.{{minor}}` and `latest` alongside the
# full version, so `0.3` is a real published tag - and it parses as no version at
# all. Left through, the span comparisons go undecidable and the target
# manifest's canonical `0.3.0` never equals it, so its floor is never checked and
# the pull proceeds against a release the preflight has not read.
names_one_release() {
    local answer
    answer="$(php_in_current_image '
        require "/app/apps/server/app/Support/Version/SemanticVersion.php";
        $raw = trim((string) getenv("WF_TO"));
        echo App\Support\Version\SemanticVersion::parse($raw) === null ? "NO" : "YES";
    ' "WF_TO=$1")"

    [ "$answer" = "YES" ]
}

# An operator-declared origin, held to the ARTIFACT's rule rather than the
# looser one a recorded version gets.
#
# `declaredOrigin()` rejects a development identity: it parses but does not
# order, so it can never be ranked against a floor, and accepting one would clear
# the unknown-origin refusal without satisfying anything. Accepting it here while
# the artifact rejects it is the worst split of the two - the installer pulls,
# and the artifact then refuses on a release that is already installed.
declared_origin() {
    php_in_current_image '
        require "/app/apps/server/app/Support/Version/SemanticVersion.php";

        $raw = trim((string) getenv("WF_FROM"));

        if ($raw === "") { exit(0); }

        $parsed = App\Support\Version\SemanticVersion::parse($raw);

        if ($parsed === null || $parsed->isDevelopment()) { exit(0); }

        echo $parsed->canonical();
    ' "WF_FROM=$1"
}

# Emits `<version>|<span-origin>|<span-known>`.
#
# TWO origins, because they answer different questions and the artifact keeps
# them apart. `version` is where the install IS, used for the floor and for
# deciding whether an action was newly traversed. `satisfied_through` is the last
# release that owed nothing, and is where the SPAN starts - it can sit further
# back when a previous upgrade left work outstanding.
#
# Reading the span from `version` skips the releases whose debt is still unpaid,
# so an intermediate action that cannot be performed on a direct jump is not
# recognised as stranded until after the release carrying it has been replaced.
#
# The tri-state on `satisfied_through` matches the artifact exactly: an ABSENT
# key falls back to the recorded version, a written null means the origin is
# unknown and the whole history is in span. The marker is trusted only when it
# was assessed for an image; a host or pre-profile marker did not prove future
# image-only work and therefore reopens the whole span.
release_state() {
    php_in_current_image '
        require "/app/apps/server/app/Support/Version/SemanticVersion.php";

        // The path the APP resolves, not the default alone. An operator who set
        // WAYFINDR_RELEASE_STATE_PATH has a state file the artifact reads and
        // this would not see - reporting no record for an install that has one,
        // which is the same disagreement from the other side.
        $path = getenv("WAYFINDR_RELEASE_STATE_PATH")
            ?: "/app/apps/server/storage/app/release-state.json";

        if (! is_file($path)) { exit(0); }

        $state = json_decode((string) file_get_contents($path), true);

        if (! is_array($state)) { exit(0); }

        $version = is_string($state["version"] ?? null) ? $state["version"] : "";

        // Parsed and canonicalised, exactly as recordedVersion() does. A
        // malformed value is no origin at all to the artifact, which then falls
        // through to the declared one - so keeping it raw here meant the
        // preflight held a version the artifact discards AND never read the
        // declaration that would have replaced it.
        if ($version !== "") {
            $version = App\Support\Version\SemanticVersion::parse($version)?->canonical() ?? "";
        }

        $profile = $state["installation_profile"] ?? null;

        if ($profile !== "image") {
            $span = "";
            $spanKnown = "0";
        } elseif (! array_key_exists("satisfied_through", $state)) {
            $span = $version;
            $spanKnown = "1";
        } elseif (is_string($state["satisfied_through"])) {
            $span = $state["satisfied_through"];
            $spanKnown = "1";
        } else {
            $span = "";
            $spanKnown = "0";
        }

        echo $version, "|", $span, "|", $spanKnown;
    '
}

# Whether the CURRENTLY INSTALLED image can evaluate any of this.
#
# The preflight deliberately runs inside that image - the release being upgraded
# FROM - which is older than this installer by definition. Anything cut before
# ADR 0013 carries none of these classes, so every `require` below fatals,
# php_in_current_image suppresses stderr, and each check silently reads as
# "nothing to report": the span collapses to the target alone and no action is
# ever seen.
#
# Say so and skip instead. A skipped preflight is the DOCUMENTED position for an
# install predating the mechanism: the artifact refuses to migrate on its own,
# which is exactly why this is the good experience and not the guarantee.
preflight_supported() {
    local answer
    answer="$(php_in_current_image '
        $needed = [
            "/app/apps/server/app/Support/Version/SemanticVersion.php",
            "/app/apps/server/app/Support/Version/VersionComparator.php",
            "/app/apps/server/app/Support/Release/ReleaseManifest.php",
        ];
        foreach ($needed as $path) {
            if (! is_file($path)) { echo "NO"; exit(0); }
        }
        echo "YES";
    ')"

    [ "$answer" = "YES" ]
}

# Whether a release is one that publishes a manifest, so a missing asset can be
# told apart from one that never existed.
manifest_expected() {
    local answer
    answer="$(php_in_current_image '
        require "/app/apps/server/app/Support/Version/SemanticVersion.php";
        require "/app/apps/server/app/Support/Version/VersionComparator.php";
        $rank = App\Support\Version\VersionComparator::compare(getenv("WF_FROM"), getenv("WF_TO"));
        // An undecidable rank counts as expected. The exemption is for releases
        // we can SHOW predate the contract; one we cannot place must not inherit
        // it, or an unparseable tag becomes a way to skip the check entirely.
        echo ($rank === null || $rank >= 0) ? "YES" : "NO";
    ' "WF_FROM=$1" "WF_TO=$MANIFEST_CONTRACT_FROM")"

    [ "$answer" = "YES" ]
}


upgrade_preflight() {
    local from to ack tags span manifest all_actions actions tag floor

    # Pinned FIRST, because every probe below runs through compose and would
    # otherwise resolve the service image through an exported override - pulling
    # the target before a single check has run.
    INSTALLED_IMAGE="$(env_value WAYFINDR_IMAGE)"

    if [ -z "${ACTIVE_IMAGE_ID:-}" ] &&
        { [ -z "$INSTALLED_IMAGE" ] || env_interpolated "$INSTALLED_IMAGE"; }; then
        # The concrete running image takes precedence in php_in_current_image().
        # Skip only when neither it nor a usable persisted selector can pin a
        # probe to the installed release; the artifact still guards migration.
        say "Preflight skipped: cannot tell which image is currently installed."
        printf '    %s\n' "${INSTALLED_IMAGE:-(unset)}"
        printf '    The release enforces its own requirements when it starts.\n'

        return 0
    fi

    to="${IMAGE_TAG:-}"

    # Whatever compose will ACTUALLY pull, mirroring pin_image()'s own precedence
    # rather than guessing at it:
    #
    #   1. an exported WAYFINDR_IMAGE wins outright - pin_image() writes it
    #   2. otherwise an OFFICIAL image already in .env is retagged to the resolved
    #      release, so the resolved tag is the target
    #   3. otherwise .env holds a custom image that pin_image() leaves alone, and
    #      that is what gets pulled
    #
    # Case 3 is the one this missed: an override persisted into .env by an earlier
    # install survives the process variable that put it there, so a later upgrade
    # with nothing exported pulled the custom image while the preflight evaluated
    # the resolved release. Reading .env unconditionally would be wrong in the
    # other direction - case 2's .env still names the version being upgraded FROM.
    local effective_image persisted
    effective_image="${WAYFINDR_IMAGE:-}"

    if [ -z "$effective_image" ]; then
        persisted="$(env_value WAYFINDR_IMAGE)"

        if [ -n "$persisted" ] && ! is_official_image "$persisted"; then
            effective_image="$persisted"
        fi
    fi

    if [ -n "$effective_image" ]; then
        # A tag only names a RELEASE when the image is ours. `fork:0.3.0` is
        # version 0.3.0 of somebody else's build, and fetching Wayfindr's official
        # 0.3.0 manifest for it checks a declaration the running code never made -
        # so a before-pull action the fork declares goes unseen while an official
        # one it does not declare is demanded.
        #
        # There is nowhere to fetch a fork's manifest from, so this skips. The
        # fork's own artifact still refuses to migrate, which is the guarantee.
        if env_interpolated "$effective_image"; then
            say "Preflight skipped: the image name uses variable interpolation."
            printf '    %s\n' "$effective_image"
            printf '    Which release that resolves to is Compose to decide, not this script.\n'
            printf '    The release enforces its own requirements when it starts.\n'

            return 0
        fi

        if ! is_official_image "$effective_image"; then
            say "Preflight skipped: the image is not an official Wayfindr build."
            printf '    %s\n' "$effective_image"
            printf '    Its release declarations are not published where this can read them.\n'
            printf '    The image enforces its own requirements when it starts.\n'

            return 0
        fi

        # Split on the last colon AFTER the last slash, so a registry port
        # (registry:5000/wayfindr) is not mistaken for a tag.
        local image_name
        image_name="${effective_image##*/}"
        image_name="${image_name%%@*}"

        case "$image_name" in
            *:*) to="${image_name##*:}" ;;
            *)
                case "$effective_image" in
                    ghcr.io/adamgreenwell/wayfindr@*) to="${IMAGE_TAG:-}" ;;
                    *) to="" ;;
                esac
                ;;
        esac

        to="${to#v}"

        case "$to" in
            ''|latest)
                say "Preflight skipped: the image override names no specific release."
                printf '    %s\n' "$effective_image"
                printf '    The release it will install enforces its own requirements when it\n'
                printf '    starts, and refuses to migrate rather than proceeding silently.\n'

                return 0
                ;;
        esac
    fi

    if [ -z "$to" ]; then
        say "Preflight skipped: no resolved release to check against."
        return 0
    fi

    # Checked wherever the tag came from, override or resolved release, because
    # `--ref v0.3` reaches the same place by a different road.
    if ! names_one_release "$to"; then
        say "Preflight skipped: \"$to\" names no one release."
        printf '    Floating tags move, so there is no single declaration to read.\n'
        printf '    Pin a full version to have this checked before pulling.\n'
        printf '    The release enforces its own requirements when it starts.\n'

        return 0
    fi

    if ! preflight_supported; then
        say "Preflight skipped: the installed release predates this check."
        printf '    The new release enforces its own requirements when it starts, and\n'
        printf '    refuses to migrate rather than proceeding silently.\n'

        return 0
    fi

    # Resolved in the artifact's own order, because the floor decision has to
    # predict what the artifact will do rather than what the installer can see:
    #
    #   1. the recorded state file - what the artifact reads
    #   2. WAYFINDR_UPGRADE_FROM - the operator's declared origin, which the
    #      refusal below tells them to set, so it has to be read or the refusal
    #      cannot be cleared
    #   3. the image tag or its baked version - useful to the preflight for
    #      working out which actions apply, and INVISIBLE to the artifact
    #
    # Only the first two make the artifact's origin known. An install sitting on
    # case 3 is one the artifact will refuse the moment it starts, whatever the
    # image tag says, so the preflight must refuse first - while the release that
    # is running is still the one running.
    local origin_known state span_origin span_known
    origin_known=0
    span_known=1

    state="$(release_state)"
    from="${state%%|*}"

    if [ -n "$state" ]; then
        span_origin="$(printf '%s' "$state" | cut -d'|' -f2)"
        span_known="$(printf '%s' "$state" | cut -d'|' -f3)"
    fi

    [ -n "$from" ] && origin_known=1

    if [ -z "$from" ]; then
        local declared
        declared="$(env_value WAYFINDR_UPGRADE_FROM)"

        if [ -n "$declared" ]; then
            from="$(declared_origin "$declared")"
            [ -n "$from" ] && origin_known=1
            span_origin="$from"
        fi
    fi

    # Nothing recorded and nothing declared means the artifact will read this as a
    # legacy install and evaluate the WHOLE published history. The preflight has
    # to do the same.
    #
    # A version derived from the running image was used here, and it narrowed the
    # span: everything at or below it dropped out, so an older before-pull
    # requirement - or an after-start debt now stranded - went unseen and the
    # working image was replaced before the artifact refused. The image is
    # something only the installer can see, and every use of it so far has turned
    # into a disagreement, so it is gone rather than narrowed again.
    [ -n "$from" ] || span_origin=""

    # An unknown span origin means the whole published history is in scope, which
    # is what an empty WF_FROM already means to the span filter.
    [ "$span_known" = "1" ] || span_origin=""
    : "${span_origin:=}"
    ack="$(env_value WAYFINDR_ACKNOWLEDGED_ACTIONS)"

    # A declaration describes its own release, so an upgrade must read EVERY
    # release it passes through, not just the one it lands on. Skipping the
    # middle is the several-releases-behind case this exists to catch.
    #
    # Fail CLOSED, and read EVERY page.
    #
    # Discarding the error made a transient fault or a 403 look identical to
    # "there are no other releases": the span fell back to the target alone,
    # every intermediate manifest went unread, and a before-pull action in one of
    # them was skipped without a word. That is the one outcome this preflight
    # exists to prevent, arrived at by not being able to look.
    #
    # Pagination is the same failure with a slower fuse. `per_page=100` caps a
    # single response, so past a hundred tags the older half of the span simply
    # is not in the answer - and an upgrade from far enough back would compute an
    # empty span and call it clear. Walk the pages until one comes back short.
    # `page` is the loop index and nothing else. Landing the parsed response on
    # it made `page=$((page + 1))` evaluate a multiline string as arithmetic,
    # which under `set -u` aborts the installer outright - so the preflight broke
    # the moment the tag history needed a second page.
    local tags_body tags_status tags_curl_exit page page_body page_count tag_count
    tags_body="$(mktemp)"
    tags=""
    page=1

    while :; do
        # curl's own exit status as well as the HTTP code, for the same reason
        # the manifest fetch checks both: a transfer that dies partway still
        # reports the 200 it saw in the headers, and a truncated page is short -
        # which this loop would read as "the last page" and stop, dropping every
        # release after it.
        tags_curl_exit=0
        tags_status="$(curl -sSL -o "$tags_body" -w '%{http_code}' "${TAGS_API}&page=${page}" 2>/dev/null)" || tags_curl_exit=$?
        [ -n "$tags_status" ] || tags_status="000"
        [ "$tags_curl_exit" -eq 0 ] || tags_status="000"

        if [ "$tags_status" != "200" ]; then
            rm -f "$tags_body"
            printf '\n\033[1;31mPREFLIGHT COULD NOT VERIFY THIS UPGRADE\033[0m\n\n'
            printf '  Could not list releases to work out what this upgrade passes through (HTTP %s).\n' "$tags_status"
            printf '  Refusing rather than checking only the target and calling that the whole span.\n\n'
            printf '  Nothing has been pulled or changed. Retry when the network settles.\n\n'
            exit 78
        fi

        # Parsed, not grepped. A 200 carrying HTML from a proxy, or a truncated
        # body, matches nothing - which reads as a short page, ends pagination,
        # and leaves the span with only the target. Counting occurrences fixed
        # the minified-response case but still never asked whether the response
        # was a tag list at all.
        #
        # The two numbers differ deliberately: the page count is EVERY entry,
        # because a full page of non-release tags still means there is another
        # page to read, while only release-shaped names are collected.
        page_body="$(printf '%s' "$(cat "$tags_body")" | php_in_current_image '
            $decoded = json_decode(stream_get_contents(STDIN), true);

            if (! is_array($decoded) || array_is_list($decoded) === false) {
                echo "INVALID";
                exit(0);
            }

            $names = [];

            foreach ($decoded as $entry) {
                if (! is_array($entry)) { echo "INVALID"; exit(0); }
                $name = $entry["name"] ?? null;
                if (is_string($name)) { $names[] = $name; }
            }

            echo "COUNT:", count($decoded), "\n", implode("\n", $names);
        ')"

        if [ "${page_body%%$'\n'*}" = "INVALID" ] || [ -z "$page_body" ]; then
            rm -f "$tags_body"
            printf '\n\033[1;31mPREFLIGHT COULD NOT VERIFY THIS UPGRADE\033[0m\n\n'
            printf '  The release list came back unreadable.\n'
            printf '  Refusing rather than treating an unparseable response as a short page.\n\n'
            printf '  Nothing has been pulled or changed. Retry when the network settles.\n\n'
            exit 78
        fi

        page_count="$(printf '%s' "$page_body" | sed -n 's/^COUNT://p' | head -1)"
        [ -n "$page_count" ] || page_count=0
        tag_count="$(printf '%s' "$page_body" | sed '1d' | grep -E '^v[0-9]' || true)"

        [ -n "$tag_count" ] && tags="${tags}${tag_count}
"

        [ "$page_count" -lt 100 ] && break

        page=$((page + 1))

        # A stop, not a limit to raise. Twenty full pages is two thousand tags,
        # which means the loop is not terminating - and looping forever against
        # someone's API is a worse failure than refusing.
        if [ "$page" -gt 20 ]; then
            rm -f "$tags_body"
            printf '\n\033[1;31mPREFLIGHT COULD NOT VERIFY THIS UPGRADE\033[0m\n\n'
            printf '  Gave up listing releases after %d pages.\n' "$((page - 1))"
            printf '  Refusing rather than checking an incomplete span.\n\n'
            printf '  Nothing has been pulled or changed.\n\n'
            exit 78
        fi
    done

    rm -f "$tags_body"
    tags="$(printf '%s' "$tags" | grep -v '^$' || true)"

    span="$(printf '%s\n' "$tags" | php_in_current_image '
        require "/app/apps/server/app/Support/Version/SemanticVersion.php";
        require "/app/apps/server/app/Support/Version/VersionComparator.php";
        $from = getenv("WF_FROM") ?: null;
        $to = getenv("WF_TO");
        foreach (explode("\n", trim(stream_get_contents(STDIN))) as $tag) {
            $tag = trim($tag);
            if ($tag === "") { continue; }
            $above = App\Support\Version\VersionComparator::compare($tag, $to);
            if ($above !== null && $above > 0) { continue; }
            if ($from !== null) {
                $after = App\Support\Version\VersionComparator::compare($tag, $from);
                if ($after !== null && $after <= 0) { continue; }
            }
            echo $tag, "\n";
        }' "WF_FROM=$span_origin" "WF_TO=$to")"

    # The target is ALWAYS in its own span, appended rather than substituted for
    # an empty one. A tag list that does not contain it - deleted after release,
    # or the releases endpoint updating ahead of the tags listing - produced a
    # nonempty span of OLDER releases, which suppressed this fallback entirely:
    # the target's own manifest was never fetched, so its floor and its
    # before-pull actions went unread before it was pulled and started.
    # The target is added when this upgrade actually TRAVERSES it - which is not
    # the same as always. An install already recorded clean at the target under
    # the same image profile has a legitimately empty span, `(target, target]`,
    # and evaluating the target anyway made a re-run of `--upgrade` refuse
    # forever: a fresh install holds no acknowledgement for the target's own
    # upgrade-only work, because the artifact exempted it rather than asking. A
    # missing or different profile deliberately makes the span unknown, so the
    # target must stay in play even when the recorded version has the same name.
    #
    # The missing-tags fallback is what this is for: when the tag list does not
    # contain the release being installed, and the install is somewhere else, the
    # target still has to be read.
    if [ "$from" != "$to" ] || [ -z "$span_origin" ]; then
        span="$(printf '%s\nv%s\n' "$span" "$to" | grep -v '^$' | sort -u || true)"
    fi

    all_actions=""

    for tag in $span; do
        local status body curl_exit
        body="$(mktemp)"

        # Deliberately no `-f`. With it, curl writes the `-w` format AND exits
        # non-zero on an HTTP error, so the `|| printf '\n000'` fallback appended
        # a SECOND status line: a real 404 arrived as "404\n000", `tail -1` read
        # 000, and the 404 exemption below never ran. Every release with no
        # manifest asset - which is every release cut before this contract, so
        # every release that exists today - was read as a failure to reach the
        # network and refused the upgrade outright.
        #
        # Without `-f`, curl exits 0 for any response it actually received and
        # `-w` writes the real code. The body is only read when that code is 200,
        # so an error page can never be parsed as a declaration. A genuine
        # transport failure still writes 000 and is still refused.
        # curl's OWN exit status matters as well as the HTTP code. A transfer
        # that dies partway still reports the 200 it received in the headers, so
        # the code alone would wave through a half-downloaded declaration.
        curl_exit=0
        status="$(curl -sSL -o "$body" -w '%{http_code}' "https://github.com/adamgreenwell/wayfindr/releases/download/${tag}/release-manifest.json" 2>/dev/null)" || curl_exit=$?
        [ -n "$status" ] || status="000"
        [ "$curl_exit" -eq 0 ] || status="000"

        if [ "$status" = "200" ]; then
            manifest="$(cat "$body")"
        else
            manifest=""
        fi

        rm -f "$body"

        # A 404 means the release published no manifest - true of anything cut
        # before the contract existed, and not an error: it declared nothing.
        #
        # Anything else is a FAILURE TO KNOW, and must not be read as "no
        # requirements". A transient network fault would otherwise let the pull
        # proceed past a before-pull action that was never seen.
        case "$status" in
            200) : ;;
            404)
                # A release that published no manifest. True of everything cut
                # before this contract existed - they declared nothing and had no
                # way to say so - and not an error.
                #
                # It is an error for anything from the contract onward: those
                # releases publish the asset, so a missing one means deleted or
                # never uploaded, and reading it as "declares nothing" would pull
                # straight past a before-pull requirement nobody saw.
                if manifest_expected "$tag"; then
                    printf '\n\033[1;31mPREFLIGHT COULD NOT VERIFY THIS UPGRADE\033[0m\n\n'
                    printf '  %s publishes a release manifest, but it is missing (HTTP 404).\n' "$tag"
                    printf '  Refusing rather than assuming it requires nothing.\n\n'
                    printf '  Nothing has been pulled or changed. Report this - the release is incomplete.\n\n'
                    exit 78
                fi

                continue
                ;;
            *)
                printf '\n\033[1;31mPREFLIGHT COULD NOT VERIFY THIS UPGRADE\033[0m\n\n'
                printf '  Could not fetch the declaration for %s (HTTP %s).\n' "$tag" "$status"
                printf '  Refusing rather than assuming it requires nothing.\n\n'
                printf '  Nothing has been pulled or changed. Retry when the network settles.\n\n'
                exit 78
                ;;
        esac

        [ -n "$manifest" ] || continue

        actions="$(printf '%s' "$manifest" | php_in_current_image '
            require "/app/apps/server/app/Support/Version/SemanticVersion.php";
            require "/app/apps/server/app/Support/Version/VersionComparator.php";
            require "/app/apps/server/app/Support/Release/ReleaseManifest.php";
            // Validated with the artifact own validator rather than a minimal
            // shape check. An action missing `phase` passes any looser test and
            // then classifies as neither before-pull nor anything else - so the
            // pull proceeds, and the artifact rejects the manifest afterwards,
            // once the only phase that could have prevented anything is past.
            //
            // decode(), NOT assertPublished(): this runs in the image being
            // upgraded FROM, and that image only has the API its own release
            // shipped. A method added by the release being installed does not
            // exist there, and the undefined-method Error would be caught below
            // as "malformed manifest" - refusing every upgrade, including the
            // valid ones.
            try {
                $m = App\Support\Release\ReleaseManifest::decode(stream_get_contents(STDIN));
            } catch (Throwable $e) {
                echo "INVALID\n";
                exit(0);
            }

            // And it must be the manifest for THIS release. decode() only asks
            // whether the document is internally consistent, so an asset
            // generated for another release attaches and validates perfectly -
            // and then the floor check, which fires only when the manifest names
            // the target, silently does not run. The pull replaces a working
            // container with one whose own baked manifest refuses the origin.
            $expected = App\Support\Version\SemanticVersion::parse((string) getenv("WF_TAG"));

            if ($expected === null || $m["version"] !== $expected->canonical()) {
                echo "MISMATCH\n";
                exit(0);
            }

            $ack = array_map("trim", explode(",", (string) getenv("WF_ACK")));
            $target = getenv("WF_TO");
            $from = getenv("WF_FROM") ?: null;

            // Where the install IS, which is not where the span starts. The
            // floor is measured from this, and so is the applicability of any
            // action belonging to a release ABOVE it - those are newly traversed.
            // Anything at or below it is debt retained from an earlier upgrade,
            // whose applicability was settled by where THAT upgrade began.
            $recorded = getenv("WF_RECORDED") ?: null;

            // An origin that does not parse is not an origin. A typo would
            // otherwise compare as null against the floor, and "no definite
            // answer" does not refuse - so the typo would clear the check it was
            // supposed to be measured by. A DEVELOPMENT identity is kept: it
            // parses, it simply does not order, and the artifact treats a
            // recorded development version the same way.
            if ($from !== null && App\Support\Version\SemanticVersion::parse($from) === null) {
                $from = null;
            }

            if ($recorded !== null && App\Support\Version\SemanticVersion::parse($recorded) === null) {
                $recorded = null;
            }

            // The floor stops the pull, not the container afterwards. An install
            // below `minimum_upgrade_from` is refused by the new release the
            // moment it starts - so without this the preflight reports clear
            // (a floor-bearing release often declares no actions at all), the
            // pull replaces a WORKING deployment with one that refuses to
            // migrate, and the operator is told to step through a release while
            // the version that could have done it is no longer running.
            $floor = $m["minimum_upgrade_from"] ?? null;

            if (is_string($floor) && ($m["version"] ?? null) === $target) {
                // The artifact refuses a floor it cannot verify, and it can only
                // verify one against an origin IT has - its state file, or a
                // declared one. A version derived from the image tag is invisible
                // to it, so an install resting on that is refused the moment the
                // new release starts however orderable that version looks here.
                //
                // This is also where a development identity lands: it parses but
                // does not order, so it can neither clear the floor nor be ranked
                // against it.
                $originKnown = getenv("WF_ORIGIN_KNOWN") === "1";

                if ($recorded === null || ! $originKnown) {
                    // A floor in force and no way to tell where this install
                    // started. The artifact refuses this same case - so pulling
                    // anyway replaces a WORKING service with a container that
                    // cannot start, which is the outcome the preflight exists to
                    // prevent. Refuse here, while the old release is still up.
                    printf("FLOORUNKNOWN|%s\n", $floor);
                } else {
                    $rank = App\Support\Version\VersionComparator::compare($recorded, $floor);

                    // Only a definite "below" refuses. An undecidable comparison
                    // is a development identity on one side, which is not
                    // evidence of an unsupported jump.
                    if ($rank !== null && $rank < 0) {
                        printf("FLOOR|%s\n", $floor);
                    }
                }
            }

            foreach ($m["actions"] ?? [] as $a) {
                // install.sh manages the official image. A release may also name
                // work that belongs only to a host-managed PHP checkout (for
                // example, installing an extension an image already bakes).
                //
                // This field is optional and additive: the 0.7.0 manifest reader
                // ignores unknown action keys, which matters because this refreshed
                // installer deliberately parses through the image being upgraded
                // FROM. A malformed scope stays in play rather than silently
                // exempting this install; the target artifact will reject it too.
                $profiles = $a["installation_profiles"] ?? null;
                $usableProfiles = is_array($profiles)
                    && $profiles !== []
                    && array_is_list($profiles)
                    && count(array_filter($profiles, "is_string")) === count($profiles)
                    && count(array_unique($profiles)) === count($profiles)
                    && array_diff($profiles, ["image", "host"]) === [];

                if ($usableProfiles && !in_array("image", $profiles, true)) {
                    continue;
                }

                $release = $a["release"] ?? "";
                $key = $release . "/" . ($a["id"] ?? "");

                // Strandedness is decided BEFORE the acknowledgement is honoured,
                // matching the artifact. An acknowledged stranded action dropped
                // out here, the preflight reported clear, the image was pulled -
                // and the artifact then rejected that same acknowledgement and
                // exited 78, leaving a working install replaced by one that will
                // not start. The two must agree about what an acknowledgement can
                // settle, and neither lets it reach a release being skipped.
                // Three answers, not two.
                //
                // An action needing its own release code, where that release is
                // not the target, cannot be performed once the pull replaces the
                // code. What differs is whether the install can still do it NOW:
                //
                //   STEP - it never ran that release, so the only route is to
                //          stop at the release itself
                //   NOW  - it ran that release and the code is still here, so
                //          the work is possible until the moment we pull
                //   DO   - nothing special: performable after the upgrade
                //
                // NOW must stop the pull. Reclassifying it as an ordinary DO put
                // it in the "later" list, the preflight reported success, and the
                // pull then removed the only code that could have done it.
                $ownRelease = $release !== $target
                    && in_array($a["depends_on_release"] ?? "none", ["code", "schema"], true);

                $stranded = $ownRelease;
                $onlyNow = false;

                // Equality only. Ordering does not prove the install ever RAN a
                // release - direct jumps are supported - so a restored install
                // recorded at 0.4 that originally went 0.1 to 0.4 must not be
                // credited with having run 0.2.
                if ($ownRelease && $recorded !== null && $release === $recorded) {
                    $stranded = false;
                    $onlyNow = true;
                }

                if (! $stranded && in_array($key, $ack, true)) { continue; }

                // Applicability decides whether the action is for THIS upgrade
                // at all, and skipping it made every action outstanding for
                // everyone. A retirement is the case that shows it: an action
                // undoing what an earlier release set up carries
                // `upgrade-from.min`, and without this a direct jump from below
                // that min is blocked on undoing something it never did - with
                // no way to proceed but to acknowledge work that does not exist.
                //
                // `upgrade-from` is pure version comparison, so it is decided
                // here. `state` needs a check only the running application
                // implements, and this runs before that application exists, so
                // it is left in scope: "cannot tell" must stay conservative, and
                // the artifact evaluates it properly once it is up.
                $applicability = $a["applicability"] ?? ["type" => "always"];

                // Retained debt keeps the origin its own upgrade started from;
                // anything above the recorded release is newly traversed and is
                // measured from where the install is now. Sharing one origin
                // fails open: an install running v3 that still owes v2 work would
                // judge a v4 retirement of v3 state against the older origin,
                // decide it never had that state, and drop the retirement.
                $origin = $from;

                if ($recorded !== null && $release !== "") {
                    $above = App\Support\Version\VersionComparator::compare($release, $recorded);
                    if ($above !== null && $above > 0) { $origin = $recorded; }
                }

                if (($applicability["type"] ?? "always") === "upgrade-from" && $origin !== null) {
                    $min = $applicability["min"] ?? null;

                    if (is_string($min)) {
                        $rank = App\Support\Version\VersionComparator::compare($origin, $min);

                        // Only a decided comparison may drop it. A null means one
                        // side is a development identity and does not order.
                        if ($rank !== null && $rank < 0) { continue; }
                    }
                }

                // A `check` names a condition only the RELEASE implements, and
                // this runs before that release is here - so the preflight
                // cannot evaluate it and reports it as unverified rather than as
                // unmet. Refusing on one it cannot read is the safe direction (a
                // missed before-pull action is the failure this exists to
                // prevent), but the wording has to say which it is, or an
                // operator reads a check they have already satisfied as an
                // accusation they have not.
                $unverifiable = ($a["verification"]["type"] ?? "attest") === "check";

                // Prose is base64d, because it is prose. A summary or detail may
                // legitimately contain a newline or a `|` - a shell pipeline in
                // an instruction is the obvious case - and this is a
                // pipe-delimited, newline-separated protocol. Raw, an
                // instruction could truncate itself at the first pipe or forge
                // an entire extra action at the first newline.
                printf("%s|%s|%s|%s|%s|%s\n", $stranded ? "STEP" : ($onlyNow ? "NOW" : "DO"),
                    $key, $a["phase"] ?? "",
                    base64_encode((string) ($a["summary"] ?? "")),
                    base64_encode((string) ($a["detail"] ?? "")),
                    $unverifiable ? "CHECK" : "ATTEST");
            }

            // Advisory notices (ADR 0013). Emitted on their own prefix and
            // stripped out of the action list before the partition ever sees
            // them, so nothing here can turn advice into a refusal.
            //
            // Deliberately unevaluated: a notice is usually verified by a `check`
            // that only the release being installed implements, and this runs
            // before that release is here. So these are printed as what the
            // release ADVISES rather than as what this install is missing, and
            // the artifact reports the live answer once it is up.
            //
            // A release that declares none omits the key entirely, and every
            // release published before notices existed has no key at all - so
            // the null coalesce is the normal path, not an edge case.
            foreach ($m["notices"] ?? [] as $n) {
                $key = ($n["release"] ?? "") . "/" . ($n["id"] ?? "");

                // An acknowledgement silences a notice HERE too. The documented
                // way to stop being told about one is to add its key to
                // WAYFINDR_ACKNOWLEDGED_ACTIONS, and an operator who did that
                // was still told during preflight - so the promise the docs make
                // was false on one of the three surfaces. The list is already
                // parsed for actions; it just was not consulted.
                if (in_array($key, $ack, true)) { continue; }

                // Only the TARGET release advises. The artifact evaluates
                // notices against the running release alone - a notice is about
                // how this release wants to be operated, not work owed by the
                // hop - so reporting notices from an intermediate release here would
                // promise advice the install will never repeat.
                if (($m["version"] ?? null) !== $target) { continue; }

                printf("NOTICE|%s|%s|%s\n", $key,
                    base64_encode((string) ($n["summary"] ?? "")),
                    base64_encode((string) ($n["detail"] ?? "")));
            }' "WF_FROM=$span_origin" "WF_TO=$to" "WF_ACK=$ack" \
                "WF_ORIGIN_KNOWN=$origin_known" "WF_RECORDED=$from" "WF_TAG=$tag")"

        # Refused before anything is pulled, which is the whole point: the old
        # release is still running and is the one that can still upgrade.
        if printf '%s' "$actions" | grep -q '^FLOORUNKNOWN|'; then
            floor="$(printf '%s' "$actions" | sed -n 's/^FLOORUNKNOWN|//p' | head -1)"
            printf '\n\033[1;31mTHIS UPGRADE CANNOT BE VERIFIED\033[0m\n\n'
            printf '  %s only supports upgrading from %s or later, and nothing here\n' "$to" "$floor"
            printf '  records which version this install is running.\n\n'
            # NEVER PRINT THE FLOOR AS THE VALUE HERE. This used to read
            # `WAYFINDR_UPGRADE_FROM=$floor`, which handed the operator the one
            # value that defeats the check: env_value() reads it back as a known
            # origin so the next preflight permits the pull, and the artifact
            # trusts the same declaration, so an install genuinely below the
            # floor migrates on a path whose migrations no longer ship - through
            # the primary installer flow, having done exactly as it was told.
            #
            # The artifact's copy of this refusal (App\Support\Release\FloorAdvice)
            # had the same defect and was fixed with it. Two independently
            # rendered halves of one message, which is the drift this area keeps
            # producing - when either changes, grep the WHOLE repo for the other.
            printf '  State the release you are upgrading FROM in %s:\n' "$ENV_FILE"
            printf '    WAYFINDR_UPGRADE_FROM=<the release you are upgrading from>\n\n'
            printf '  Or upgrade to %s first, which records it.\n\n' "$floor"
            printf '  Stating a version below %s is still refused - this establishes\n' "$floor"
            printf '  where you started, it does not grant permission.\n\n'
            printf '  Nothing has been pulled or changed - the release you are running is intact.\n\n'
            exit 78
        fi

        if printf '%s' "$actions" | grep -q '^FLOOR|'; then
            floor="$(printf '%s' "$actions" | sed -n 's/^FLOOR|//p' | head -1)"
            printf '\n\033[1;31mTHIS UPGRADE IS NOT SUPPORTED DIRECTLY\033[0m\n\n'
            printf '  This install (%s) is older than %s allows to upgrade from.\n' "${from:-unknown}" "$to"
            printf '  The oldest supported starting point is %s.\n\n' "$floor"
            printf '  Upgrade to %s first, let it start, then run this again.\n' "$floor"
            printf '  Acknowledgement cannot help: the migrations for this jump no longer ship.\n\n'
            printf '  Nothing has been pulled or changed - the release you are running is intact.\n\n'
            exit 78
        fi

        if [ "$actions" = "MISMATCH" ]; then
            printf '\n\033[1;31mPREFLIGHT COULD NOT VERIFY THIS UPGRADE\033[0m\n\n'
            printf '  The declaration published for %s is a declaration for a different\n' "$tag"
            printf '  release. Refusing rather than checking one release against another.\n\n'
            printf '  Nothing has been pulled or changed. Report this - the release is\n'
            printf '  mispublished.\n\n'
            exit 78
        fi

        if [ "$actions" = "INVALID" ]; then
            printf '\n\033[1;31mPREFLIGHT COULD NOT VERIFY THIS UPGRADE\033[0m\n\n'
            printf '  The declaration for %s came back unreadable.\n' "$tag"
            printf '  Refusing rather than treating an unparseable response as "requires nothing".\n\n'
            printf '  Nothing has been pulled or changed. Retry when the network settles.\n\n'
            exit 78
        fi

        [ -n "$actions" ] && all_actions="${all_actions}${actions}
"
    done

    all_actions="$(printf '%s' "$all_actions" | grep -v '^$' || true)"

    # Advisory notices are separated out HERE, before anything partitions the
    # list, so no downstream grep can accidentally treat one as work that blocks.
    # Without this they would survive the `later` filter's three greps and be
    # reported as post-upgrade requirements, which is exactly the overstatement
    # the advisory channel exists to avoid.
    local all_notices
    all_notices="$(printf '%s\n' "$all_actions" | grep '^NOTICE|' || true)"
    all_actions="$(printf '%s\n' "$all_actions" | grep -v '^NOTICE|' || true)"

    if [ -z "$all_actions" ]; then
        say "Preflight: nothing outstanding between ${from:-unknown} and $to."
        report_notices "$all_notices"
        return 0
    fi

    local stranded blocking later onlynow
    stranded="$(printf '%s\n' "$all_actions" | grep '^STEP|' || true)"

    # Only `before-pull` may stop the pull. An `after-pull` action needs the new
    # code, and `after-start` needs the migrated schema - neither exists yet, so
    # refusing to pull because of them would make them permanently unsatisfiable.
    # The artifact enforces those itself once the code is there: after-pull blocks
    # the migration, after-start gates serving.
    blocking="$(printf '%s\n' "$all_actions" | grep -E '^(STEP|DO|NOW)\|[^|]*\|before-pull\|' || true)"

    # `NOW` is work the install can still do because the release it belongs to is
    # the one running - and cannot do afterwards, because the pull replaces that
    # code. Letting it through as "later" was the same silent progression a
    # before-pull action is stopped for.
    onlynow="$(printf '%s\n' "$all_actions" | grep '^NOW|' || true)"

    blocking="$(printf '%s\n' "$blocking
$stranded
$onlynow" | grep -v '^$' | sort -u || true)"
    later="$(printf '%s\n' "$all_actions" | grep -vE '^(STEP|DO|NOW)\|[^|]*\|before-pull\|' | grep -v '^STEP|' | grep -v '^NOW|' || true)"

    if [ -z "$blocking" ]; then
        say "Preflight: nothing to do before pulling."

        if [ -n "$later" ]; then
            printf '\n  \033[1;33mAfter this upgrade you will need to:\033[0m\n'
            printf '%s\n' "$later" | while IFS='|' read -r _ key phase summary _; do
                [ -n "$key" ] || continue
                printf '    %s (%s) - %s\n' "$key" "$phase" "$(unprose "$summary")"
            done
            printf '\n  The release enforces these itself: it refuses to migrate or to serve\n'
            printf '  until they are done or acknowledged.\n\n'
        fi

        # After the enforced list, so the two are never confused: everything
        # above this line will stop the release; nothing below it will.
        report_notices "$all_notices"

        return 0
    fi

    all_actions="$blocking"

    printf '\n\033[1;31mUPGRADE NEEDS YOU FIRST\033[0m\n\n'
    printf '  Upgrading %s -> %s requires operator action.\n\n' "${from:-unknown}" "$to"

    if [ -n "$stranded" ]; then
        printf '  \033[1;31mThis jump cannot be made directly.\033[0m The steps below belong to a\n'
        printf '  release you would skip over, and need that release own code or schema -\n'
        printf '  so they can be run neither before the pull nor after it. Upgrade to that\n'
        printf '  release first with --ref, complete them there, then continue.\n\n'

        printf '%s\n' "$stranded" | while IFS='|' read -r _ key phase summary detail verification; do
            [ -n "$key" ] || continue
            printf '  \033[1;31m%s\033[0m (%s, must run on its own release)\n    %s\n' "$key" "$phase" "$(unprose "$summary")"
            [ -n "$detail" ] && printf '    %s\n' "$(unprose "$detail")"
            printf '\n'
        done
    fi

    if [ -n "$onlynow" ]; then
        printf '  \033[1;33mDo these before upgrading.\033[0m They belong to the release you are\n'
        printf '  running and need its code, which the pull replaces - so this is the last\n'
        printf '  moment they can be done. If you have already done them, acknowledge them\n'
        printf '  and run this again.\n\n'

        printf '%s\n' "$onlynow" | while IFS='|' read -r _ key phase summary detail verification; do
            [ -n "$key" ] || continue
            printf '  \033[1;33m%s\033[0m (%s, do it before pulling)\n    %s\n' "$key" "$phase" "$(unprose "$summary")"
            [ -n "$detail" ] && printf '    %s\n' "$(unprose "$detail")"
            printf '\n'
        done
    fi

    printf '%s\n' "$all_actions" | grep '^DO|' | while IFS='|' read -r _ key phase summary detail verification; do
        [ -n "$key" ] || continue
        printf '  \033[1;33m%s\033[0m (%s)\n    %s\n' "$key" "$phase" "$(unprose "$summary")"
        [ -n "$detail" ] && printf '    %s\n' "$(unprose "$detail")"

        # Said plainly, because the two are different situations for the reader.
        # A `check` is verified by the release itself, and this cannot run it -
        # so listing it without saying so reads as an accusation of something
        # undone, when the honest statement is that nothing here could tell.
        if [ "$verification" = "CHECK" ]; then
            printf '    (This release verifies this itself. The preflight cannot run that\n'
            printf '     check before pulling, so it is listed as unverified rather than\n'
            printf '     as undone - if it is already done, the release will say so.)\n'
        fi

        printf '\n'
    done

    printf '  Nothing has been pulled or changed.\n'

    # Both statements can be true at once, so neither may speak for "the steps
    # above" as a whole. A refusal carrying a skipped-release step AND work the
    # install can still do was telling the operator that acknowledging would not
    # help - while the section directly above it told them to acknowledge - which
    # sends someone holding a usable key through a rollback they do not need.
    #
    # Each is scoped by the label its own section printed.
    local acknowledgeable
    acknowledgeable="$(printf '%s\n' "$all_actions" | grep -E '^(DO|NOW)\|' || true)"

    if [ -n "$stranded" ]; then
        printf '  The steps marked "must run on its own release" cannot be acknowledged:\n'
        printf '  they are unreachable from this jump, not merely undone.\n'
    fi

    if [ -n "$acknowledgeable" ]; then
        [ -n "$stranded" ] && printf '\n  For the rest:\n'
        printf '  Do the work, then add its entry to WAYFINDR_ACKNOWLEDGED_ACTIONS in\n'
        printf '  %s and run this again.\n' "$ENV_FILE"
    fi

    printf '\n'

    exit 78
}

migrate_env() {
    # Installs generated before release identity was baked carry blank
    # WAYFINDR_VERSION= / WAYFINDR_COMMIT= lines, and env_file entries
    # override the image ENV — leaving them would keep /operator blank
    # forever. Drop ONLY the empty ones; a value the operator set is theirs.
    if grep -qE '^WAYFINDR_(VERSION|COMMIT)=$' "$ENV_FILE"; then
        sed -i.bak -E '/^WAYFINDR_(VERSION|COMMIT)=$/d' "$ENV_FILE"
        rm -f "$ENV_FILE.bak"
        say "Removed blank release-identity overrides so /operator reports the image version."
    fi

    # 0.4.0 shipped IP-address installs that obtained a certificate and then
    # refused every connection: a client connecting to an IP sends no SNI, so
    # Caddy had no name to select one by and aborted the handshake.
    #
    # The fix is a `default_sni` line, and an environment file generated by
    # 0.4.0 has no such key — the file is preserved across upgrades, by design,
    # because it holds the secrets. Without this, an upgrade would pull the
    # corrected image, restart, pass its loopback health check on :8000, and
    # still be broken at the public address, with nothing in the output saying
    # so. The whole point of the release would miss the installs that need it.
    local sni

    case "$(env_value CADDY_SERVER_EXTRA_DIRECTIVES)" in
        *"tls internal"*)
            if [ -z "$(env_value CADDY_GLOBAL_OPTIONS_EXTRA)" ]; then
                # SERVER_NAME is the host for any locally-issued certificate,
                # and brackets belong in a Caddy site address but not in an
                # SNI value.
                sni="$(env_value SERVER_NAME)"
                sni="${sni#"["}"
                sni="${sni%"]"}"

                if [ -n "$sni" ]; then
                    if grep -qE '^CADDY_GLOBAL_OPTIONS_EXTRA=' "$ENV_FILE"; then
                        sed -i.bak -E "s|^CADDY_GLOBAL_OPTIONS_EXTRA=.*|CADDY_GLOBAL_OPTIONS_EXTRA=default_sni $sni|" "$ENV_FILE"
                        rm -f "$ENV_FILE.bak"
                    else
                        printf 'CADDY_GLOBAL_OPTIONS_EXTRA=default_sni %s\n' "$sni" >> "$ENV_FILE"
                    fi

                    say "Set default_sni for the locally-issued certificate; clients that send no SNI (anything reaching an IP address) could not complete a handshake."
                fi
            fi
            ;;
    esac
}

require_runnable_image() {
    # Before the first release no ghcr image exists: a fresh install would
    # fail on the pull with a confusing error, so fail early with the way
    # forward instead.
    if [ "$PRERELEASE" = "1" ] && [ -z "${WAYFINDR_IMAGE:-}" ]; then
        die "No published Wayfindr release exists yet, so there is no image to pull. Either set WAYFINDR_IMAGE to an image you have built, or follow the source-build path in https://github.com/adamgreenwell/wayfindr/blob/main/docs/self-hosting/install.md."
    fi
}

compose() {
    # An explicit COMPOSE_PROJECT_NAME can override the stack's default.
    docker compose --project-directory "$TARGET_DIR" --env-file "$ENV_FILE" -f "$COMPOSE_FILE" "$@"
}

guard_install_project() {
    local directory project containers container owner current_directory
    local database_volume existing_volume owner_label project_volumes

    directory="$(cd -- "$TARGET_DIR" && pwd -P)"
    project="$(compose config | awk '/^name: [a-z0-9][a-z0-9_-]*$/ { print $2 }')" \
        || die "Could not resolve the Docker Compose project."
    [[ "$project" =~ ^[a-z0-9][a-z0-9_-]*$ ]] \
        || die "Could not resolve the Docker Compose project."

    local collision="Docker Compose project '$project' already has resources. Use its original install directory or choose a different COMPOSE_PROJECT_NAME and unused ports."
    containers="$(docker container ls --all --quiet --filter "label=com.docker.compose.project=$project")" \
        || die "Could not check the Docker Compose project '$project'."
    for container in $containers; do
        owner="$(docker container inspect --format '{{ index .Config.Labels "com.docker.compose.project.working_dir" }}' "$container")" \
            || die "Could not check ownership of Docker Compose project '$project'."
        [ -n "$owner" ] || die "$collision"
        current_directory="$(cd -- "$owner" 2>/dev/null && pwd -P)" || die "$collision"
        [ "$current_directory" = "$directory" ] || die "$collision"
    done

    database_volume="${project}_wayfindr-postgres"
    existing_volume="$(docker volume ls --quiet --filter "name=^${database_volume}$")" \
        || die "Could not check the database volume for Docker Compose project '$project'."
    owner_label='{{ with index .Labels "io.wayfindr.install-directory" }}{{ . }}{{ end }}'
    if [ -n "$existing_volume" ]; then
        owner="$(docker volume inspect --format "$owner_label" "$database_volume")" \
            || die "Could not check ownership of Docker Compose project '$project'."
        [ -z "$owner" ] || [ "$owner" = "$directory" ] || die "$collision"
        # Legacy volumes have no marker. Existing installs can resume them,
        # while a pending install needs a matching marker or same-directory containers.
        if [ -f "$INSTALL_PENDING" ] && [ -z "$containers" ]; then
            [ "$owner" = "$directory" ] || die "$collision"
        fi
    elif [ -f "$INSTALL_PENDING" ]; then
        project_volumes="$(docker volume ls --quiet --filter "label=com.docker.compose.project=$project")" \
            || die "Could not check the retained volumes for Docker Compose project '$project'."
        [ -z "$project_volumes" ] || die "$collision"
        # The daemon creates a named volume once. Reading the label back also
        # detects another fresh installer that claimed the project concurrently.
        docker volume create \
            --label "com.docker.compose.project=$project" \
            --label com.docker.compose.volume=wayfindr-postgres \
            --label "io.wayfindr.install-directory=$directory" "$database_volume" >/dev/null \
            || die "Could not reserve Docker Compose project '$project'."
        owner="$(docker volume inspect --format "$owner_label" "$database_volume")" \
            || die "Could not check ownership of Docker Compose project '$project'."
        [ "$owner" = "$directory" ] || die "$collision"
    fi
}

fetch() {
    local path="$1" dest="$2"

    if [ -n "$SOURCE_DIR" ]; then
        cp "$SOURCE_DIR/$path" "$dest"
    else
        curl -fsSL "$RAW_BASE_DEFAULT/$REF/$path" -o "$dest"
    fi
}

# The candidate must be identified before active files or services change.
# Root owns the scratch directory and the Compose file/env selection.
upgrade_identity_failed() {
    printf 'Upgrade identity: %s\n' "$*" >&2
    return 1
}

upgrade_manifest_identity() {
    # Published assets are canonical JSON. Validate the complete document and
    # read only its top-level identity. Escaped top-level keys/identity values
    # are refused rather than allowing a JSON decoder to see a different key.
    LC_ALL=C awk '
        function ws(    c) {
            while (p <= n) {
                c = substr(j, p, 1)
                if (c != " " && c != "\t" && c != "\r" && c != "\n") break
                p++
            }
        }
        function str(    c, e, i) {
            if (substr(j, p, 1) != "\"") return 0
            p++; value = ""; escaped = 0
            while (p <= n) {
                c = substr(j, p++, 1)
                if (c == "\"") return 1
                if (index(controls, c)) return 0
                if (c != "\\") { value = value c; continue }
                escaped = 1; e = substr(j, p++, 1)
                if (e == "u") {
                    for (i = 0; i < 4; i++) if (substr(j, p + i, 1) !~ /^[0-9a-fA-F]$/) return 0
                    p += 4
                } else if (e !~ /^[\"\\\/bfnrt]$/) return 0
            }
            return 0
        }
        function arr(depth,    c) {
            p++; ws()
            if (substr(j, p, 1) == "]") { p++; return 1 }
            while (p <= n) {
                if (!val(depth + 1)) return 0
                ws(); c = substr(j, p++, 1)
                if (c == "]") return 1
                if (c != ",") return 0
                ws()
            }
            return 0
        }
        function obj(depth,    c, key, key_escaped) {
            p++; ws()
            if (substr(j, p, 1) == "}") { p++; return 1 }
            while (p <= n) {
                if (!str()) return 0
                key = value; key_escaped = escaped
                if (depth == 1 && key_escaped) return 0
                ws(); if (substr(j, p++, 1) != ":") return 0
                ws()
                if (depth == 1 && (key == "version" || key == "commit")) {
                    if (++seen[key] != 1 || !str() || escaped) return 0
                    identity[key] = value
                } else if (!val(depth + 1)) return 0
                ws(); c = substr(j, p++, 1)
                if (c == "}") return 1
                if (c != ",") return 0
                ws()
            }
            return 0
        }
        function val(depth,    c, tail, literal) {
            if (depth > 64) return 0
            ws(); c = substr(j, p, 1)
            if (c == "{") return obj(depth)
            if (c == "[") return arr(depth)
            if (c == "\"") return str()
            tail = substr(j, p)
            if (match(tail, /^-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][-+]?[0-9]+)?/)) { p += RLENGTH; return 1 }
            if (substr(tail, 1, 4) == "true") literal = "true"
            else if (substr(tail, 1, 5) == "false") literal = "false"
            else if (substr(tail, 1, 4) == "null") literal = "null"
            else return 0
            p += length(literal); return 1
        }
        BEGIN { controls = "\001\002\003\004\005\006\007\010\011\012\013\014\015\016\017\020\021\022\023\024\025\026\027\030\031\032\033\034\035\036\037" }
        { if (NR > 1) j = j "\n"; j = j $0 }
        END {
            p = 1; n = length(j); ws()
            if (substr(j, p, 1) != "{" || !obj(1)) exit 1
            ws()
            if (p <= n || seen["version"] != 1 || seen["commit"] != 1) exit 1
            print identity["version"] "|" identity["commit"]
        }
    ' "$1"
}

upgrade_fetch_identity_asset() {
    local curl_status curl_exit=0
    curl_status="$(curl -sSL -o "$2" -w '%{http_code}' "$1")" || curl_exit=$?
    UPGRADE_ASSET_STATUS="$curl_status"
    if [ "$curl_exit" -ne 0 ]; then
        upgrade_identity_failed "Could not download $1 (curl exit $curl_exit)."
        return 1
    fi
    case "$curl_status" in
        200|404) return 0 ;;
        *) upgrade_identity_failed "Could not download $1 (HTTP ${curl_status:-unknown})."; return 1 ;;
    esac
}

upgrade_digest_expected() {
    # Digest recording began in v0.9.0. A malformed version cannot grant the
    # pre-contract exemption. No host version-comparison runtime is needed.
    local version="${1#v}"
    if [[ ! "$version" =~ ^([0-9]+)\.([0-9]+)\.([0-9]+)(-[0-9A-Za-z.-]+)?$ ]]; then
        return 0
    fi
    [ "${#BASH_REMATCH[1]}" -lt 9 ] && [ "${#BASH_REMATCH[2]}" -lt 9 ] || return 0
    [ "$((10#${BASH_REMATCH[1]}))" -gt 0 ] || [ "$((10#${BASH_REMATCH[2]}))" -ge 9 ]
}

prepare_upgrade_identity() {
    local ref="$1" image="$2" scratch="$3" manifest_identity digest asset_base selected_tag selected_digest=""
    EXPECTED_IMAGE="$image"
    EXPECTED_IMAGE_ID=""
    EXPECTED_IMAGE_DIGEST_REF=""
    EXPECTED_VERSION=""
    EXPECTED_COMMIT=""
    EXPECTED_MANIFEST_FILE=""
    UPGRADE_IDENTITY_DIR="$scratch"
    UPGRADE_IDENTITY_KIND="custom"
    UPGRADE_LOCAL_IMAGE=0
    UPGRADE_IDENTITY_PROBE=""

    [ -n "$image" ] || { upgrade_identity_failed 'The candidate image reference is empty.'; return 1; }
    [ -d "$scratch" ] || { upgrade_identity_failed 'The identity scratch directory does not exist.'; return 1; }

    # --source-dir is an explicit local-artifact rehearsal. A locally built
    # image has no public digest, and must never trigger an implicit pull.
    if [ -n "${SOURCE_DIR:-}" ]; then
        UPGRADE_LOCAL_IMAGE=1
        say "Using the explicitly selected local image; public release provenance is unavailable."
        return 0
    fi

    # An explicit official digest still has to prove the requested published
    # release; it must not silently inherit the custom-image exemption.
    case "$image" in
        ghcr.io/adamgreenwell/wayfindr@*)
            if is_release_tag "$ref"; then
                image="ghcr.io/adamgreenwell/wayfindr:${ref#v}@${image#*@}"
            fi
            ;;
    esac
    case "$image" in
        ghcr.io/adamgreenwell/wayfindr:*)
            selected_tag="${image#ghcr.io/adamgreenwell/wayfindr:}"
            if [[ "$selected_tag" = *@* ]]; then
                selected_digest="${selected_tag#*@}"
                selected_tag="${selected_tag%%@*}"
            fi
            # Floating official selectors provide the same reduced guarantees
            # as custom images: freeze the pulled local ID, verify its bake,
            # and do not claim that a Git ref names a published release.
            if [ "$selected_tag" = latest ] || [[ "$selected_tag" =~ ^[0-9]+(\.[0-9]+)?$ ]]; then
                [ -z "$selected_digest" ] || { upgrade_identity_failed 'Use an exact release tag with a published digest.'; return 1; }
                say "Floating official image: public release provenance is unavailable; its prepared local identity will be verified."
                return 0
            fi
            selected_tag="${selected_tag#v}"
            if ! is_release_tag "$ref" || [ "$selected_tag" != "${ref#v}" ]; then
                upgrade_identity_failed "The official image selection does not match stack ref $ref. Select the same exact release with --ref and WAYFINDR_IMAGE."
                return 1
            fi
            ;;
        *)
            say "Using the explicitly selected custom image; public release provenance is unavailable and its baked identity will be verified."
            return 0
            ;;
    esac

    EXPECTED_VERSION="$ref"
    UPGRADE_IDENTITY_KIND="legacy"
    asset_base="https://github.com/adamgreenwell/wayfindr/releases/download/$ref"
    if ! upgrade_fetch_identity_asset "$asset_base/release-manifest.json" "$scratch/release-manifest.json"; then return 1; fi
    if [ "$UPGRADE_ASSET_STATUS" = "200" ]; then
        if ! manifest_identity="$(upgrade_manifest_identity "$scratch/release-manifest.json")"; then
            upgrade_identity_failed 'The published release manifest has malformed or ambiguous identity.'
            return 1
        fi
        if [ "${manifest_identity%%|*}" != "${ref#v}" ]; then
            upgrade_identity_failed "The published manifest does not identify requested release $ref."
            return 1
        fi
        EXPECTED_COMMIT="${manifest_identity#*|}"
        if [[ ! "$EXPECTED_COMMIT" =~ ^[0-9a-f]{40}$ && ! "$EXPECTED_COMMIT" =~ ^[0-9a-f]{64}$ ]]; then
            upgrade_identity_failed 'The published manifest has no valid full source commit.'
            return 1
        fi
        EXPECTED_MANIFEST_FILE="$scratch/release-manifest.json"
    elif upgrade_digest_expected "$ref" || [[ "$ref" != v0.1.0-alpha.* ]]; then
        upgrade_identity_failed "The published manifest for $ref is missing."
        return 1
    fi

    if ! upgrade_fetch_identity_asset "$asset_base/release-image-digest.txt" "$scratch/release-image-digest.txt"; then return 1; fi
    if [ "$UPGRADE_ASSET_STATUS" = "200" ]; then
        digest="$(cat "$scratch/release-image-digest.txt")" || return 1
        if [[ ! "$digest" =~ ^sha256:[0-9a-f]{64}$ ]]; then
            upgrade_identity_failed 'The published image digest is malformed.'
            return 1
        fi
        if [ -n "$selected_digest" ] && [ "$selected_digest" != "$digest" ]; then
            upgrade_identity_failed 'The selected image digest does not match the requested published release.'
            return 1
        fi
        EXPECTED_IMAGE_DIGEST_REF="ghcr.io/adamgreenwell/wayfindr@$digest"
        EXPECTED_IMAGE="ghcr.io/adamgreenwell/wayfindr:${ref#v}@$digest"
        UPGRADE_IDENTITY_KIND="published"
    elif upgrade_digest_expected "$ref" || [ -n "$selected_digest" ]; then
        upgrade_identity_failed "The published image digest for $ref is missing; refusing to use an unverified tag."
        return 1
    else
        say "Release $ref predates published image digests; verifying its baked identity and capturing the local image ID."
    fi
}

verify_prepared_image() {
    local image="${1:-$EXPECTED_IMAGE}" image_id repo_digests candidate_version candidate_commit probe_dir probe_failed=0
    if ! image_id="$(docker image inspect "$image" --format '{{.Id}}')"; then
        upgrade_identity_failed "The prepared image $image is not available locally."
        return 1
    fi
    if [[ ! "$image_id" =~ ^sha256:[0-9a-f]{64}$ ]]; then
        upgrade_identity_failed 'Docker did not return an unambiguous candidate image ID.'
        return 1
    fi
    if [ "$UPGRADE_IDENTITY_KIND" = "published" ]; then
        if ! repo_digests="$(docker image inspect "$image" --format '{{range .RepoDigests}}{{println .}}{{end}}')"; then
            upgrade_identity_failed 'Could not inspect the prepared image digest.'
            return 1
        fi
        if ! printf '%s\n' "$repo_digests" | grep -Fx "$EXPECTED_IMAGE_DIGEST_REF" >/dev/null; then
            upgrade_identity_failed 'The local image does not carry the requested published digest.'
            return 1
        fi
    fi

    EXPECTED_IMAGE_ID="$image_id"
    probe_dir="$UPGRADE_IDENTITY_DIR"
    if ! UPGRADE_IDENTITY_PROBE="$(docker create --pull never --entrypoint /bin/true "$image_id")"; then
        upgrade_identity_failed 'Could not create a stopped image-identity probe.'
        return 1
    fi
    if [[ ! "$UPGRADE_IDENTITY_PROBE" =~ ^[0-9a-f]{12,64}$ ]]; then
        upgrade_identity_failed 'Docker returned an invalid identity-probe container ID.'
        return 1
    fi
    docker cp "$UPGRADE_IDENTITY_PROBE:/etc/wayfindr/version" "$probe_dir/image-version" || probe_failed=1
    docker cp "$UPGRADE_IDENTITY_PROBE:/etc/wayfindr/commit" "$probe_dir/image-commit" || probe_failed=1
    if [ -n "$EXPECTED_MANIFEST_FILE" ]; then
        docker cp "$UPGRADE_IDENTITY_PROBE:/etc/wayfindr/release.json" "$probe_dir/image-release.json" || probe_failed=1
    fi
    if ! docker rm "$UPGRADE_IDENTITY_PROBE" >/dev/null; then
        upgrade_identity_failed 'Could not remove the stopped identity probe.'
        return 1
    fi
    UPGRADE_IDENTITY_PROBE=""
    [ "$probe_failed" -eq 0 ] || { upgrade_identity_failed 'The image has no readable baked release identity.'; return 1; }
    candidate_version="$(cat "$probe_dir/image-version")" || return 1
    candidate_commit="$(cat "$probe_dir/image-commit")" || return 1
    if [[ ! "$candidate_version" =~ ^v?[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?$ ]]; then
        upgrade_identity_failed 'The prepared image has no identifiable baked version.'
        return 1
    fi
    if [ -n "$candidate_commit" ] && [[ ! "$candidate_commit" =~ ^[0-9a-f]{40}$ && ! "$candidate_commit" =~ ^[0-9a-f]{64}$ ]]; then
        upgrade_identity_failed 'The prepared image has an invalid baked source commit.'
        return 1
    fi
    if [ -n "$EXPECTED_VERSION" ] && [ "$candidate_version" != "$EXPECTED_VERSION" ]; then
        upgrade_identity_failed "The prepared image reports $candidate_version; requested $EXPECTED_VERSION."
        return 1
    fi
    if [ -n "$EXPECTED_COMMIT" ] && [ "$candidate_commit" != "$EXPECTED_COMMIT" ]; then
        upgrade_identity_failed 'The prepared image source commit does not match the published release.'
        return 1
    fi
    if [ -n "$EXPECTED_MANIFEST_FILE" ] && ! cmp -s "$EXPECTED_MANIFEST_FILE" "$probe_dir/image-release.json"; then
        upgrade_identity_failed 'The prepared image manifest does not match the published release manifest.'
        return 1
    fi
    EXPECTED_VERSION="$candidate_version"
    EXPECTED_COMMIT="$candidate_commit"
    say "Verified prepared image $EXPECTED_VERSION (${EXPECTED_COMMIT:-source commit unavailable})."
}

verify_running_upgrade() {
    local service ids cid running actual_image count identity
    [ -n "$EXPECTED_IMAGE_ID" ] || { upgrade_identity_failed 'No verified image identity is available.'; return 1; }
    for service in web queue backup-queue scheduler reverb; do
        if ! ids="$(compose ps --all -q "$service")"; then
            upgrade_identity_failed "Could not find the $service service."
            return 1
        fi
        count=0
        for cid in $ids; do
            count=$((count + 1))
            running="$(docker inspect -f '{{.State.Running}}' "$cid")" || return 1
            actual_image="$(docker inspect -f '{{.Image}}' "$cid")" || return 1
            if [ "$running" != "true" ] || [ "$actual_image" != "$EXPECTED_IMAGE_ID" ]; then
                upgrade_identity_failed "The $service service is not running the verified requested image."
                return 1
            fi
        done
        [ "$count" -gt 0 ] || { upgrade_identity_failed "The $service service has no running container."; return 1; }
    done
    # Files describe the artifact; booted Laravel config describes what the
    # operator console and backup machinery actually report. Nonempty old env
    # overrides can still shadow the baked identity, and must not claim success.
    if ! identity="$(compose exec -T web php -r '
        require "vendor/autoload.php";
        $app = require "bootstrap/app.php";
        $app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
        echo (string) config("wayfindr.release.version"), "|", (string) config("wayfindr.release.commit");
    ')"; then
        upgrade_identity_failed 'Could not read the running application release identity.'
        return 1
    fi
    if [ "$identity" != "$EXPECTED_VERSION|$EXPECTED_COMMIT" ]; then
        upgrade_identity_failed 'The running application version or source commit differs from the verified image. Check WAYFINDR_VERSION and WAYFINDR_COMMIT overrides.'
        return 1
    fi
}

cleanup_upgrade() {
    local status=$?
    trap - EXIT
    # Preparation can be undone. Once startup begins, migrations may have run:
    # retain the recovery files and never claim an automatic database rollback.
    if [ "${UPGRADE_PROMOTING:-0}" = 1 ] && [ "${UPGRADE_RESTARTING:-0}" = 0 ]; then
        cp -p "$UPGRADE_RECOVERY/compose.yml" "$TARGET_DIR/compose.yml" || true
        cp -p "$UPGRADE_RECOVERY/.env" "$TARGET_DIR/.env" || true
        if [ -f "$UPGRADE_RECOVERY/install.sh" ]; then
            cp -p "$UPGRADE_RECOVERY/install.sh" "$TARGET_DIR/install.sh" || true
        else
            rm -f "$TARGET_DIR/install.sh"
        fi
    fi
    if [ -n "${UPGRADE_IDENTITY_PROBE:-}" ]; then
        docker rm "$UPGRADE_IDENTITY_PROBE" >/dev/null 2>&1 || true
    fi
    if [ "${UPGRADE_KEEP_STAGE:-0}" != 1 ]; then
        rm -rf "$UPGRADE_STAGE"
    fi
    # Internal handoff context can also arrive from the caller's environment.
    # Only clean a private staging directory created by this same process.
    if [ -n "${WAYFINDR_UPGRADE_PARENT_STAGE:-}" ] &&
        [ "${WAYFINDR_UPGRADE_PARENT_STAGE%/*}" = "$TARGET_DIR" ] &&
        [[ "${WAYFINDR_UPGRADE_PARENT_STAGE##*/}" =~ ^\.upgrade\.[[:alnum:]]{8}$ ]] &&
        [ "$(cat "$WAYFINDR_UPGRADE_PARENT_STAGE/controller-pid" 2>/dev/null || true)" = "$$" ]; then
        rm -rf "$WAYFINDR_UPGRADE_PARENT_STAGE"
    fi
    if [ -f "$TARGET_DIR/.upgrade.lock/pid" ] &&
        [ "$(cat "$TARGET_DIR/.upgrade.lock/pid")" = "$$" ]; then
        rm -f "$TARGET_DIR/.upgrade.lock/pid"
        rmdir "$TARGET_DIR/.upgrade.lock" || true
    fi
    if [ "$status" != 0 ] && [ "${UPGRADE_RESTARTING:-0}" = 1 ]; then
        printf '\nUpgrade did not complete. Previous files and image identity: %s\n' "$UPGRADE_RECOVERY" >&2
        printf 'Migrations may have run. Follow the recovery instructions before restoring an older image.\n' >&2
    fi
    exit "$status"
}

if [ "$UPGRADE" = "1" ]; then
    [ -f "$COMPOSE_FILE" ] && [ -f "$ENV_FILE" ] || die "No install found in $TARGET_DIR (use --dir to point at it)."
    TARGET_DIR="$(cd "$TARGET_DIR" && pwd)"
    COMPOSE_FILE="$TARGET_DIR/compose.yml"
    ENV_FILE="$TARGET_DIR/.env"
    export WAYFINDR_ENV_FILE="$ENV_FILE"
    UPGRADE_STAGE="$(mktemp -d "$TARGET_DIR/.upgrade.XXXXXXXX")"
    chmod 700 "$UPGRADE_STAGE"
    printf '%s\n' "$$" > "$UPGRADE_STAGE/controller-pid"
    UPGRADE_KEEP_STAGE=0
    UPGRADE_PROMOTING=0
    UPGRADE_RESTARTING=0
    trap cleanup_upgrade EXIT
    # Serialize terminal upgrades. A crashed process leaves an explicit lock
    # for the operator to inspect; never guess that another updater is idle.
    if mkdir -m 700 "$TARGET_DIR/.upgrade.lock" 2>/dev/null; then
        printf '%s\n' "$$" > "$TARGET_DIR/.upgrade.lock/pid"
    elif [ "${WAYFINDR_HANDED_OFF:-}" != 1 ] ||
        [ "$(cat "$TARGET_DIR/.upgrade.lock/pid" 2>/dev/null || true)" != "$$" ]; then
        die "Another upgrade owns $TARGET_DIR/.upgrade.lock. If an updater crashed, confirm it has stopped before removing that lock."
    fi
    resolve_release

    say "Preparing stack files at $REF; active files remain in place."
    fetch docker/self-hosting/compose.yml "$UPGRADE_STAGE/compose.yml"
    fetch scripts/self-host/install.sh "$UPGRADE_STAGE/release-install.sh"
    bash -n "$UPGRADE_STAGE/release-install.sh" || die "The downloaded installer is incomplete or invalid."
    local_protocol="$(sed -n 's/^WAYFINDR_UPGRADE_PROTOCOL=//p' "$UPGRADE_STAGE/release-install.sh")"
    case "$local_protocol" in
        1)
            if [ -z "${WAYFINDR_HANDED_OFF:-}" ]; then
                say "Handing off to the staged installer with target $REF frozen."
                WAYFINDR_HANDED_OFF=1 WAYFINDR_UPGRADE_PARENT_STAGE="$UPGRADE_STAGE" \
                    exec bash "$UPGRADE_STAGE/release-install.sh" "${WAYFINDR_ORIGINAL_ARGS[@]}" --ref "$REF"
            fi
            cp "$UPGRADE_STAGE/release-install.sh" "$UPGRADE_STAGE/install.sh"
            ;;
        '')
            # Application releases predating this protocol shipped an unsafe
            # updater. Keep the hardened controller while their own artifact
            # remains authoritative for migration requirements.
            say "Keeping the hardened updater for this older release."
            if [ -f "$0" ] && grep -q '^WAYFINDR_UPGRADE_PROTOCOL=1$' "$0"; then
                cp "$0" "$UPGRADE_STAGE/install.sh"
            else
                curl -fsSL "$RAW_BASE_DEFAULT/main/scripts/self-host/install.sh" -o "$UPGRADE_STAGE/install.sh"
            fi
            ;;
        *) die "This release needs a newer updater protocol. Use the current installer bootstrap before retrying." ;;
    esac
    bash -n "$UPGRADE_STAGE/install.sh" || die "The updater could not be prepared."
    grep -q '^WAYFINDR_UPGRADE_PROTOCOL=1$' "$UPGRADE_STAGE/install.sh" \
        || die "The updater does not support safe staged upgrades. Use the current bootstrap."
    chmod 755 "$UPGRADE_STAGE/install.sh"

    # Probe the concrete running image, even if its original tag has moved.
    active_cid="$(compose ps -q web)"
    if [ -n "$active_cid" ]; then
        ACTIVE_IMAGE_ID="$(docker inspect --format '{{.Image}}' "$active_cid")"
        [ -n "$ACTIVE_IMAGE_ID" ] || die "Cannot identify the currently running image."
    fi
    upgrade_preflight

    cp -p "$ENV_FILE" "$UPGRADE_STAGE/.env"
    COMPOSE_FILE="$UPGRADE_STAGE/compose.yml"
    ENV_FILE="$UPGRADE_STAGE/.env"
    export WAYFINDR_ENV_FILE="$ENV_FILE"
    migrate_env
    pin_image
    effective_image="${WAYFINDR_IMAGE:-$(env_value WAYFINDR_IMAGE)}"
    [ -n "$effective_image" ] || effective_image="ghcr.io/adamgreenwell/wayfindr:${IMAGE_TAG:-latest}"
    env_interpolated "$effective_image" \
        && die "Resolve the interpolated image explicitly with WAYFINDR_IMAGE before upgrading. Active files are unchanged."
    prepare_upgrade_identity "$REF" "$effective_image" "$UPGRADE_STAGE" \
        || die "Could not verify the selected release metadata. Active files are unchanged."
    export WAYFINDR_IMAGE="$EXPECTED_IMAGE"
    set_image "$EXPECTED_IMAGE"
    compose config --quiet || die "The candidate Compose configuration is invalid. Active files are unchanged."
    if [ "$UPGRADE_LOCAL_IMAGE" = 1 ]; then
        say "Using the explicitly selected local source image; no registry pull."
    else
        say "Pulling the selected image."
        compose pull web || die "The selected image could not be pulled. Active files are unchanged; the running stack was not restarted."
    fi
    verify_prepared_image "$EXPECTED_IMAGE" \
        || die "The downloaded image does not match the selected release. Active files are unchanged."
    # Freeze execution even for mutable custom refs, while retaining their
    # selector in .env for the next upgrade. Record the concrete ID in recovery.
    # Official releases retain tag@digest and remain classifiable as official.
    if [ "$UPGRADE_IDENTITY_KIND" != published ]; then
        export WAYFINDR_IMAGE="$EXPECTED_IMAGE_ID"
        say "Custom or legacy image: verifying the prepared local identity; published digest guarantees are unavailable."
    else
        export WAYFINDR_IMAGE="$EXPECTED_IMAGE"
    fi
    compose config --quiet || die "The pinned Compose configuration is invalid."

    if [ "$NO_START" = 1 ]; then
        UPGRADE_KEEP_STAGE=1
        say "Upgrade prepared at $UPGRADE_STAGE. Active files and services are unchanged. Rerun without --no-start to upgrade."
        exit 0
    fi

    UPGRADE_RECOVERY="$(mktemp -d "$TARGET_DIR/.upgrade-recovery.XXXXXXXX")"
    chmod 700 "$UPGRADE_RECOVERY"
    cp -p "$TARGET_DIR/compose.yml" "$UPGRADE_RECOVERY/compose.yml"
    cp -p "$TARGET_DIR/.env" "$UPGRADE_RECOVERY/.env"
    if [ -f "$TARGET_DIR/install.sh" ]; then
        cp -p "$TARGET_DIR/install.sh" "$UPGRADE_RECOVERY/install.sh"
    fi
    cp "$UPGRADE_STAGE/release-install.sh" "$UPGRADE_RECOVERY/target-release-install.sh"
    printf 'Previous running image: %s\nTarget ref: %s\nPrepared image: %s\nPrepared Docker identity: %s\n' \
        "${ACTIVE_IMAGE_ID:-unknown}" "$REF" "$EXPECTED_IMAGE" "$EXPECTED_IMAGE_ID" > "$UPGRADE_RECOVERY/images.txt"
    say "Previous configuration saved at $UPGRADE_RECOVERY."
    UPGRADE_PROMOTING=1
    mv "$UPGRADE_STAGE/compose.yml" "$TARGET_DIR/compose.yml"
    mv "$UPGRADE_STAGE/.env" "$TARGET_DIR/.env"
    mv "$UPGRADE_STAGE/install.sh" "$TARGET_DIR/install.sh"
    COMPOSE_FILE="$TARGET_DIR/compose.yml"
    ENV_FILE="$TARGET_DIR/.env"
    export WAYFINDR_ENV_FILE="$ENV_FILE"
    say "Restarting the stack (migrations run automatically)."
    UPGRADE_RESTARTING=1
    compose up -d --pull never
    if ! await_web_start; then
        exit 78
    fi
    verify_running_upgrade || die "The serving stack does not match the prepared release."
    UPGRADE_PROMOTING=0
    say "Upgrade complete."
    exit 0
fi

[ -n "$APP_URL" ] || die "--app-url is required: the hostname your operators will visit -- or --app-url https://localhost to try Wayfindr on this machine first."

# Which hosts get which certificate, and what a bare host infers, live in
# generate-env.sh and ONLY there -- that script has to agree with the binds,
# SERVER_NAME, and Reverb values it writes from the same URL, and a second
# copy of those rules here is exactly how the installer ends up printing a URL
# the stack does not serve.
#
# What is worth catching early is only what cannot become valid either way: a
# scheme this stack will never speak, and whitespace that would have split the
# argument before either script saw it. A bare host falls through on purpose.
# Failing here saves downloading the whole stack first.
#
# A reserved example domain also cannot become valid either way, and is
# refused just below. It is checked HERE rather than in generate-env.sh on
# purpose: this is the entry point a stranger reaches by pasting the README's
# one-liner, while generate-env.sh is what someone assembling the stack
# themselves calls directly -- and RFC 2606 exists so that example.com can be
# used deliberately, which this repository's own env-generator tests do.
case "$APP_URL" in
    *[[:space:]]*) die "--app-url must not contain whitespace: $APP_URL" ;;
    http://*|https://*) ;;
    *://*) die "--app-url supports http:// and https:// only: $APP_URL" ;;
esac

# RFC 2606 reserves these names for documentation, and no public CA will issue
# for one: Let's Encrypt answers `rejectedIdentifier ... forbidden by policy`.
# That refusal arrives long after this script has printed "Wayfindr is
# running", inside a retry loop Caddy keeps up for thirty days -- so the
# operator is told it worked and is left with a host that serves nothing. It
# was the README's own example, so this is what a copy-paste produced.
#
# A refusal rather than the locally-issued certificate generate-env.sh gives
# localhost and .test: those are somewhere an operator MEANT to run, while a
# reserved example domain is a placeholder they did not replace. Issuing a
# local certificate for it would hide that until their operators could not
# reach the site.
#
# Deliberately a cheap match on the URL rather than the host: extracting the
# host is generate-env.sh's job for the reasons above, and a spelling this
# misses simply behaves as it did before. It cannot make the installer print a
# URL the stack does not serve, which is what that division exists to prevent.
reserved_host="${APP_URL#*://}"
reserved_host="${reserved_host%%/*}"
reserved_host="${reserved_host##*@}"
reserved_host="${reserved_host%%\?*}"
reserved_host="${reserved_host%%:*}"
reserved_host="${reserved_host%.}"
reserved_host="$(printf '%s' "$reserved_host" | tr 'A-Z' 'a-z')"

case "$reserved_host" in
    example.com|*.example.com|example.org|*.example.org|example.net|*.example.net|*.example|*.invalid)
        die "--app-url: $reserved_host is a documentation placeholder that RFC 2606 reserves for examples, not a hostname your operators can reach. Use the hostname they will actually visit, or --app-url https://localhost to try Wayfindr on this machine first."
        ;;
esac

mkdir -p "$TARGET_DIR"

resolve_release
say "Fetching the Wayfindr stack files (${SOURCE_DIR:+local checkout}${SOURCE_DIR:-ref $REF})."
fetch docker/self-hosting/compose.yml "$COMPOSE_FILE"
fetch scripts/self-host/generate-env.sh "$TARGET_DIR/generate-env.sh"
fetch scripts/self-host/install.sh "$TARGET_DIR/install.sh"
chmod +x "$TARGET_DIR/generate-env.sh" "$TARGET_DIR/install.sh"

INSTALL_PENDING="$TARGET_DIR/.wayfindr-install-pending"
if [ -f "$ENV_FILE" ]; then
    say "Keeping the existing $ENV_FILE (secrets preserved)."
else
    touch "$INSTALL_PENDING"
    say "Generating $ENV_FILE with fresh secrets."
    generate_args=(--app-url "$APP_URL" --mail-from "$MAIL_FROM" --output "$ENV_FILE")
    [ "$BEHIND_PROXY" = "1" ] && generate_args+=(--behind-proxy)
    # stdout is the generator's own "next steps" summary, which this script
    # replaces with a tailored one below. Its stderr (the inferred-scheme
    # notice) is deliberately left to pass through.
    "$TARGET_DIR/generate-env.sh" "${generate_args[@]}" >/dev/null
    pin_image
fi

# Read back what was WRITTEN rather than trusting the flag that was passed.
#
# Two ways they differ, both of which end with an operator at a dead URL. The
# generator infers a scheme for a bare host, so `--app-url localhost` becomes
# http://localhost on disk. And a re-run over an existing env keeps the
# ORIGINAL URL by design (secrets are preserved, so the whole file is) while
# --app-url is silently ignored -- printing the flag would send them to a URL
# this stack has never served.
APP_URL="$(env_value APP_URL)"
[ -n "$APP_URL" ] || die "The environment file at $ENV_FILE has no APP_URL."

if [ "$NO_START" = "1" ]; then
    say "Stack prepared in $TARGET_DIR (not started, per --no-start)."
    exit 0
fi

require_runnable_image
guard_install_project

say "Starting the stack (first run downloads the application image)."
compose up -d

LOCAL_BIND="$(compose port web 8000)" || die "Could not find the web service's published local port."
if [ -z "$LOCAL_BIND" ] || [[ "$LOCAL_BIND" == *$'\n'* ]]; then
    die "Expected a single published local port for the web service."
fi
LOCAL_URL="http://$LOCAL_BIND"

say "Waiting for the application to come up."
tries=0
until curl -fs --max-time 2 "$LOCAL_URL/up" >/dev/null 2>&1; do
    tries=$((tries + 1))
    [ "$tries" -lt 60 ] || {
        compose ps || true
        die "The web service did not become healthy. Inspect: docker compose -f $COMPOSE_FILE --env-file $ENV_FILE logs web"
    }
    sleep 2
done
rm -f "$INSTALL_PENDING"

cat <<DONE

  Wayfindr is running.

  Create the first account:  $APP_URL/setup
  Environment file:          $ENV_FILE  (mail is set to 'log' — configure SMTP before real traffic)
  Logs:                      docker compose -f $COMPOSE_FILE --env-file $ENV_FILE logs -f
  Upgrade later:             $TARGET_DIR/install.sh --upgrade --dir $TARGET_DIR

  Readiness checks live at $APP_URL/operator after you sign in. The account you
  create at /setup is this install's first platform operator, so it is yours.

DONE

# The proxy upstream is PRINTED rather than left to the documentation, because
# it is no longer always 127.0.0.1:8000. When the operator's own port collides
# with the ops site -- `--behind-proxy` with https://host:8000 -- the ops site
# moves, and a proxy pointed at the documented 8000 would be aimed at its own
# public listener, which loops or 502s. Use the port Compose published for
# this project, including environment overrides.
if [ "$(env_value TRUSTED_PROXIES)" = "*" ]; then
    cat <<PROXY
  Point your reverse proxy at:  $LOCAL_URL

  That is WAYFINDR_LOCAL_BIND in the environment file, and it is NOT always
  127.0.0.1:8000 -- it moves when your own public port would collide with it.
  Websockets are routed internally, so this single upstream covers the
  application and realtime together.

PROXY
fi

# A locally-issued certificate is a certificate, not a warning to click past —
# but only once its root is trusted, and nothing else in this output would
# explain why the first visit to a working install looks broken.
case "$(env_value CADDY_SERVER_EXTRA_DIRECTIVES)" in
    *"tls internal"*)
        cat <<CERT
  No public certificate authority can issue for this host, so Caddy signed
  with its own. Until that root is trusted, browsers will warn. Export it:

    cd $TARGET_DIR && docker compose -f compose.yml --env-file .env cp web:/data/caddy/pki/authorities/local/root.crt ./wayfindr-local-ca.crt

  Then add wayfindr-local-ca.crt to the trust store of every machine that
  browses here (macOS: Keychain Access > System > drag in > Always Trust.
  Debian/Ubuntu: copy to /usr/local/share/ca-certificates/ and run
  update-ca-certificates).

CERT
        ;;
esac
}
