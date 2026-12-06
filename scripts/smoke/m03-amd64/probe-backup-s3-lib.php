<?php

declare(strict_types=1);

/** Bounded observations of the disposable backup disk; never return keys or errors. */
function m03ProbeBackupDisk(object $disk, string $prefix, ?string $archiveName, string $archiveRoot): array
{
    if (preg_match('~^wayfindr-backups/[a-f0-9]{16}$~', $prefix) !== 1
        || ($archiveName !== null && preg_match('/^wayfindr-backup-[0-9]{8}-[0-9]{6}-[a-f0-9]{6}\.tar\.gz$/', $archiveName) !== 1)) {
        throw new InvalidArgumentException('invalid probe inputs');
    }

    $archive = 'not_checked';
    if ($archiveName !== null) {
        $local = rtrim($archiveRoot, '/').'/'.$prefix.'/'.$archiveName;
        if (! is_file($local) || is_link($local)) {
            $archive = 'local_missing';
        } else {
            try {
                $key = $prefix.'/'.$archiveName;
                if (! $disk->exists($key)) {
                    $archive = 'remote_missing';
                } else {
                    $archive = $disk->size($key) === filesize($local)
                        ? 'remote_size_match' : 'remote_size_mismatch';
                }
            } catch (Throwable) {
                $archive = 'unknown';
            }
        }
    }

    $key = $prefix.'/m03-probe-'.bin2hex(random_bytes(8)).'.bin';
    $bytes = random_bytes(4096);
    $stream = fopen('php://temp', 'w+b');
    if ($stream === false) {
        throw new RuntimeException('probe stream unavailable');
    }
    $write = 'unknown';
    $exists = 'unknown';
    $read = 'skipped';
    $cleanup = 'unknown';
    try {
        if (fwrite($stream, $bytes) !== strlen($bytes) || ! rewind($stream)) {
            throw new RuntimeException('probe stream incomplete');
        }
        $write = $disk->writeStream($key, $stream) === true ? 'true' : 'false';
        $exists = $disk->exists($key) ? 'present' : 'missing';
        if ($exists === 'present') {
            $read = $disk->get($key) === $bytes ? 'match' : 'mismatch';
        }
    } catch (Throwable) {
        // A thrown client error is distinct from a false write or missing object.
    } finally {
        fclose($stream);
        try {
            if ($write === 'false' && ! $disk->exists($key)) {
                $cleanup = 'not_needed';
            } else {
                $deleted = $disk->delete($key);
                $cleanup = $deleted === true
                    ? ($disk->exists($key) ? 'left' : 'removed') : 'unknown';
            }
        } catch (Throwable) {
            $cleanup = 'unknown';
        }
    }

    return compact('archive', 'write', 'exists', 'read', 'cleanup');
}
