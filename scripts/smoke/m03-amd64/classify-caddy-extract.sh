#!/usr/bin/env bash
# Guest-private stderr and archive state enter here; only fixed classes leave.

m03_caddy_manifest_sha() {
    local expected
    expected=$(jq -er '.files["source-caddy-private-before.tar.gz"]' "$1") || return 1
    [[ $expected =~ ^[0-9a-f]{64}$ ]] || return 1
    printf '%s\n' "$expected"
}

m03_caddy_require_operation() {
    if [[ $1 =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]]; then
        return 0
    fi
    printf 'M03_HANDOFF_REASON operation_invalid\n' >&2
    return 1
}

m03_caddy_emit_handoff_reason() {
    grep -E '^M03_HANDOFF_REASON (bundle_extract_failed|operation_invalid|handoff_validation_failed|caddy_hash_unavailable)$' "$1" 2>/dev/null |
        tail -1 >&2 || true
}

m03_caddy_archive_state() {
    local archive=$1 expected=$2 observed
    if [[ -L $archive || ( -e $archive && ! -f $archive ) ]]; then
        printf 'not_regular\n'
    elif [[ ! -e $archive ]]; then
        printf 'missing\n'
    elif [[ ! -r $archive ]]; then
        printf 'unreadable\n'
    elif [[ ! $expected =~ ^[0-9a-f]{64}$ ]]; then
        printf 'expected_hash_invalid\n'
    elif ! observed=$(sha256sum -- "$archive" 2>/dev/null); then
        printf 'hash_unavailable\n'
    else
        observed=${observed%% *}
        if [[ $observed == "$expected" ]]; then
            printf 'hash_match\n'
        else
            printf 'hash_mismatch\n'
        fi
    fi
}

m03_caddy_emit_archive_marks() {
    grep -E '^M03_CADDY_ARCHIVE (after_stop|after_remove|before_extract|after_failed_extract) (hash_match|missing|unreadable|not_regular|hash_mismatch|hash_unavailable|expected_hash_invalid)$' "$1" >&2 2>/dev/null || true
}

m03_caddy_log_has() {
    local pattern=$1 path
    shift
    for path in "$@"; do
        if [[ -f $path ]] && grep -Eq "$pattern" "$path" 2>/dev/null; then
            return 0
        fi
    done
    return 1
}

m03_caddy_extract_reason() {
    local archive=$1 destination=$2 extract_log=$3 probe_status=$4 probe_log=$5
    if m03_caddy_log_has 'No space left on device|Disk quota exceeded' "$extract_log" "$probe_log"; then
        printf 'no_space\n'
    elif m03_caddy_log_has 'Read-only file system' "$extract_log" "$probe_log"; then
        printf 'read_only\n'
    elif m03_caddy_log_has 'Cannot utime|Cannot change ownership|Cannot change permissions' "$extract_log"; then
        printf 'metadata_restore\n'
    elif m03_caddy_log_has 'Permission denied|Operation not permitted' "$extract_log" "$probe_log"; then
        printf 'permission_denied\n'
    elif [[ ! -f $archive || ! -r $archive ]]; then
        printf 'archive_unavailable\n'
    elif [[ ! -d $destination ]]; then
        printf 'destination_missing\n'
    elif m03_caddy_log_has 'File exists|Is a directory|Not a directory' "$extract_log"; then
        printf 'path_conflict\n'
    elif m03_caddy_log_has 'No such file or directory' "$extract_log"; then
        printf 'path_missing\n'
    elif [[ $probe_status != 0 ]]; then
        if m03_caddy_log_has \
            'unexpected end of file|invalid compressed data|not in gzip format|This does not look like a tar archive|Unexpected EOF in archive' \
            "$probe_log"; then
            printf 'archive_corrupt\n'
        else
            printf 'archive_probe_unavailable\n'
        fi
    elif [[ ! -s $extract_log ]]; then
        printf 'extract_output_unavailable\n'
    else
        printf 'unclassified\n'
    fi
}
