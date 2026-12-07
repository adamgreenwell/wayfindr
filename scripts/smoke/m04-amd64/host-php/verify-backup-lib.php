<?php

declare(strict_types=1);

final class M04BackupReadbackFailure extends RuntimeException
{
    public function __construct(public readonly string $reason)
    {
        parent::__construct($reason);
    }
}

/** Never echo an exception message or a value from the private archive. */
function m04BackupReadbackReason(Throwable $error): string
{
    $allowed = [
        'invalid_input', 'local_archive_unavailable', 'remote_s3_unavailable',
        'object_missing', 'remote_read_failed', 'bytes_mismatch',
        'verifier_internal_failure',
    ];

    if ($error instanceof M04BackupReadbackFailure
        && in_array($error->reason, $allowed, true)) {
        return $error->reason;
    }

    return 'verifier_internal_failure';
}

/**
 * Check the actual local and offsite archive bytes. The remote probes run only
 * after a failed read, so they cannot turn a failed comparison into success.
 *
 * @return array{archive_sha256: string, archive_bytes: int, local_remote_bytes_equal: true}
 */
function m04VerifyBackupBytes(
    string $local,
    string $key,
    string $backupRoot,
    string $handoffArchive,
    callable $remoteRead,
    callable $remoteReady,
    callable $remoteExists,
): array {
    if ($local === '' || ! preg_match('/\A[a-zA-Z0-9_\/.\-]+\z/', $key)) {
        throw new M04BackupReadbackFailure('invalid_input');
    }

    $path = realpath($local);
    if ($path === false || ! is_file($path) || ! is_readable($path)) {
        throw new M04BackupReadbackFailure('local_archive_unavailable');
    }
    $canonicalRoot = realpath($backupRoot);
    if ($canonicalRoot === false
        || (! str_starts_with($path, $canonicalRoot.'/') && $path !== $handoffArchive)) {
        throw new M04BackupReadbackFailure('invalid_input');
    }
    $localBytes = @file_get_contents($path);
    if (! is_string($localBytes)) {
        throw new M04BackupReadbackFailure('local_archive_unavailable');
    }

    try {
        $remoteBytes = $remoteRead($key);
    } catch (Throwable) {
        $remoteBytes = null;
    }
    if (! is_string($remoteBytes)) {
        try {
            $ready = $remoteReady();
        } catch (Throwable) {
            throw new M04BackupReadbackFailure('remote_s3_unavailable');
        }
        if ($ready !== true) {
            throw new M04BackupReadbackFailure('remote_s3_unavailable');
        }

        try {
            $exists = $remoteExists($key);
        } catch (Throwable) {
            throw new M04BackupReadbackFailure('remote_s3_unavailable');
        }
        if ($exists === false) {
            throw new M04BackupReadbackFailure('object_missing');
        }
        if ($exists !== true) {
            throw new M04BackupReadbackFailure('unknown');
        }
        throw new M04BackupReadbackFailure('remote_read_failed');
    }

    $localHash = hash('sha256', $localBytes);
    if (! hash_equals($localHash, hash('sha256', $remoteBytes))) {
        throw new M04BackupReadbackFailure('bytes_mismatch');
    }

    return [
        'archive_sha256' => $localHash,
        'archive_bytes' => strlen($localBytes),
        'local_remote_bytes_equal' => true,
    ];
}
