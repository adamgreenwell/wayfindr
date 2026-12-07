<?php

declare(strict_types=1);

require __DIR__.'/verify-backup-lib.php';

function expectReason(string $expected, callable $action): void
{
    try {
        $action();
    } catch (M04BackupReadbackFailure $error) {
        if (m04BackupReadbackReason($error) === $expected) {
            return;
        }
        throw new RuntimeException('unexpected bounded reason');
    }
    throw new RuntimeException('failed readback was admitted');
}

$root = sys_get_temp_dir().'/m04-backup-readback-'.bin2hex(random_bytes(8));
$backupRoot = $root.'/backups';
mkdir($backupRoot, 0700, true);
$archive = $backupRoot.'/archive.tar.gz';
$outside = $root.'/outside.tar.gz';
file_put_contents($archive, 'synthetic archive bytes');
file_put_contents($outside, 'synthetic outside bytes');
$never = static fn (): never => throw new RuntimeException('private value must not be used');
$verify = static fn (string $local, string $key, callable $read, callable $ready, callable $exists): array =>
    m04VerifyBackupBytes($local, $key, $backupRoot, $root.'/handoff.tar.gz',
        $read, $ready, $exists);

try {
    $reads = 0;
    $result = $verify($archive, 'safe/key',
        static function (string $key) use (&$reads): string {
            $reads++;
            return 'synthetic archive bytes';
        }, $never, $never);
    if ($reads !== 1 || $result['archive_bytes'] !== 23
        || $result['archive_sha256'] !== hash('sha256', 'synthetic archive bytes')
        || $result['local_remote_bytes_equal'] !== true) {
        throw new RuntimeException('valid readback did not match the archive');
    }

    expectReason('invalid_input', static fn () => $verify($archive, "bad\nkey", $never, $never, $never));
    expectReason('invalid_input', static fn () => $verify($outside, 'safe/key', $never, $never, $never));
    expectReason('local_archive_unavailable',
        static fn () => $verify($backupRoot.'/missing.tar.gz', 'safe/key', $never, $never, $never));

    $reads = 0;
    $failedRead = static function (string $key) use (&$reads): never {
        $reads++;
        throw new RuntimeException('private S3 exception value');
    };
    expectReason('remote_s3_unavailable',
        static fn () => $verify($archive, 'safe/key', $failedRead,
            static fn (): bool => false, $never));
    expectReason('remote_s3_unavailable',
        static fn () => $verify($archive, 'safe/key', $failedRead,
            static fn (): bool => true, $never));
    expectReason('object_missing',
        static fn () => $verify($archive, 'safe/key', $failedRead,
            static fn (): bool => true, static fn (string $key): bool => false));
    expectReason('remote_read_failed',
        static fn () => $verify($archive, 'safe/key', $failedRead,
            static fn (): bool => true, static fn (string $key): bool => true));
    if ($reads !== 4) {
        throw new RuntimeException('a failed remote read was retried');
    }

    expectReason('bytes_mismatch',
        static fn () => $verify($archive, 'safe/key',
            static fn (string $key): string => 'different bytes', $never, $never));
    if (m04BackupReadbackReason(new RuntimeException('private fixture value')) !== 'verifier_internal_failure'
        || m04BackupReadbackReason(new M04BackupReadbackFailure("private\nmarker")) !== 'verifier_internal_failure') {
        throw new RuntimeException('private exception text could cross the boundary');
    }
    echo "M04 bounded backup readback failure injection passed.\n";
} finally {
    unlink($archive);
    unlink($outside);
    rmdir($backupRoot);
    rmdir($root);
}
