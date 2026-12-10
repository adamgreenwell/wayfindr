#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK_DIR="$(mktemp -d)"
WORK_DIR="$(cd "$WORK_DIR" && pwd -P)"
trap 'rm -rf "$WORK_DIR"' EXIT
mkdir "$WORK_DIR/bin" "$WORK_DIR/original"
export PATH="$WORK_DIR/bin:$PATH"
export WF_TEST_LOG="$WORK_DIR/commands" WF_TEST_RESERVATION="$WORK_DIR/reservation"
export WF_TEST_ORIGINAL="$WORK_DIR/original"

cat > "$WORK_DIR/bin/docker" <<'DOCKER'
#!/usr/bin/env bash
set -eu
printf '%s\n' "$*" >> "$WF_TEST_LOG"
project="${COMPOSE_PROJECT_NAME:-wayfindr-self-hosting}"
case "$*" in
    info|'compose version') ;;
    'compose '*' config') printf 'name: %s\n' "$project" ;;
    'compose '*' up -d') ;;
    'compose '*' port web 8000') printf '%s\n' '127.0.0.1:18090' ;;
    'container ls '*)
        case "$WF_TEST_MODE" in
            foreign-container|same-directory) printf '%s\n' existing-container ;;
        esac
        ;;
    'container inspect '*)
        case "$WF_TEST_MODE" in
            foreign-container) printf '%s\n' "$WF_TEST_ORIGINAL" ;;
            same-directory) printf '%s\n' "$WF_TEST_DIRECTORY" ;;
        esac
        ;;
    'volume ls --quiet --filter name='*)
        case "$WF_TEST_MODE" in
            existing-volume|same-directory|legacy-restart)
                printf '%s_wayfindr-postgres\n' "$project" ;;
        esac
        ;;
    'volume ls --quiet --filter label='*)
        if [ "$WF_TEST_MODE" = storage-only ]; then
            printf '%s_wayfindr-storage\n' "$project"
        fi
        ;;
    'volume create '*)
        case "$WF_TEST_MODE" in
            fresh) printf '%s\n' "$WF_TEST_DIRECTORY" > "$WF_TEST_RESERVATION" ;;
            concurrent-claim) printf '%s\n' "$WF_TEST_ORIGINAL" > "$WF_TEST_RESERVATION" ;;
            *) exit 97 ;;
        esac
        ;;
    'volume inspect '*)
        if [ -f "$WF_TEST_RESERVATION" ]; then
            cat "$WF_TEST_RESERVATION"
        fi
        ;;
    *) printf 'Unexpected Docker command: %s\n' "$*" >&2; exit 97 ;;
esac
DOCKER

cat > "$WORK_DIR/bin/curl" <<'CURL'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$WF_TEST_LOG"
case "$*" in
    *'http://127.0.0.1:18090/up') exit 0 ;;
    *) exit 97 ;;
esac
CURL
chmod +x "$WORK_DIR/bin/docker" "$WORK_DIR/bin/curl"

setup_case() {
    export WF_TEST_MODE="$1" WF_TEST_DIRECTORY="$WORK_DIR/$1"
    rm -f "$WF_TEST_RESERVATION"
    : > "$WF_TEST_LOG"
}

install() {
    COMPOSE_PROJECT_NAME=wf-test \
        bash "$ROOT_DIR/scripts/self-host/install.sh" --source-dir "$ROOT_DIR" \
        --ref v1.7.5 --app-url http://127.0.0.1:18089 --dir "$WF_TEST_DIRECTORY" "$@"
}

expect_refused() {
    if install > "$WORK_DIR/result" 2>&1; then
        printf 'Expected %s to refuse a reused project.\n' "$WF_TEST_MODE" >&2
        return 1
    fi
    grep -Fq "Docker Compose project 'wf-test' already has resources." "$WORK_DIR/result"
    if grep -Eq '^compose .* up -d$' "$WF_TEST_LOG"; then
        printf 'The installer started the stack in %s.\n' "$WF_TEST_MODE" >&2
        return 1
    fi
}

for mode in foreign-container existing-volume storage-only concurrent-claim; do
    setup_case "$mode"
    expect_refused
done

setup_case existing-volume
install --no-start > "$WORK_DIR/result" 2>&1
expect_refused
expect_refused

setup_case same-directory
install > "$WORK_DIR/result" 2>&1
grep -Eq '^compose .* up -d$' "$WF_TEST_LOG"

setup_case legacy-restart
install --no-start > "$WORK_DIR/result" 2>&1
rm "$WF_TEST_DIRECTORY/.wayfindr-install-pending"
install > "$WORK_DIR/result" 2>&1
grep -Eq '^compose .* up -d$' "$WF_TEST_LOG"

setup_case fresh
install > "$WORK_DIR/result" 2>&1
grep -Fq "io.wayfindr.install-directory=$WF_TEST_DIRECTORY wf-test_wayfindr-postgres" "$WF_TEST_LOG"
grep -Fq 'http://127.0.0.1:18090/up' "$WF_TEST_LOG"
test ! -e "$WF_TEST_DIRECTORY/.wayfindr-install-pending"

printf '%s\n' 'Installer protects existing Compose projects and checks the published local health port.'
