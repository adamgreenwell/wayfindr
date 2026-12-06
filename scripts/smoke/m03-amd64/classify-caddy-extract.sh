#!/usr/bin/env bash
# Guest-private stderr enters here; only one fixed class leaves this function.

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
