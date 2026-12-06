<?php

declare(strict_types=1);

require __DIR__.'/probe-backup-s3-lib.php';

final class ProbeDiskFixture
{
    /** @var array<string, string> */
    public array $objects = [];

    public function __construct(private readonly string $fault = '') {}

    public function writeStream(string $key, mixed $stream): bool
    {
        if ($this->fault === 'write_false') {
            return false;
        }
        $this->objects[$key] = stream_get_contents($stream);

        return true;
    }

    public function exists(string $key): bool
    {
        if ($this->fault === 'exists_false' && str_contains($key, '/m03-probe-')) {
            return false;
        }

        return array_key_exists($key, $this->objects);
    }

    public function get(string $key): string
    {
        return $this->fault === 'read_mismatch' ? 'wrong' : $this->objects[$key];
    }

    public function size(string $key): int
    {
        return strlen($this->objects[$key]);
    }

    public function delete(string $key): bool
    {
        unset($this->objects[$key]);

        return true;
    }
}

function check(bool $condition, string $case): void
{
    if (! $condition) {
        throw new RuntimeException($case);
    }
}

$prefix = 'wayfindr-backups/1234567890abcdef';
$root = sys_get_temp_dir().'/m03-probe-test-'.bin2hex(random_bytes(6));
$archiveName = 'wayfindr-backup-20261206-123456-abcdef.tar.gz';
mkdir($root.'/'.$prefix, 0700, true);
try {
    $normal = new ProbeDiskFixture();
    $result = m03ProbeBackupDisk($normal, $prefix, null, $root);
    check($result === ['archive' => 'not_checked', 'write' => 'true', 'exists' => 'present',
        'read' => 'match', 'cleanup' => 'removed'], 'normal write/read/delete');
    check($normal->objects === [], 'normal probe object removed');

    $failed = new ProbeDiskFixture('write_false');
    $result = m03ProbeBackupDisk($failed, $prefix, null, $root);
    check($result['write'] === 'false' && $result['exists'] === 'missing'
        && $result['read'] === 'skipped', 'false write distinguished');

    $missing = new ProbeDiskFixture('exists_false');
    $result = m03ProbeBackupDisk($missing, $prefix, null, $root);
    check($result['write'] === 'true' && $result['exists'] === 'missing'
        && $result['read'] === 'skipped', 'missing readback distinguished');

    $mismatch = new ProbeDiskFixture('read_mismatch');
    $result = m03ProbeBackupDisk($mismatch, $prefix, null, $root);
    check($result['write'] === 'true' && $result['exists'] === 'present'
        && $result['read'] === 'mismatch', 'wrong bytes distinguished');

    file_put_contents($root.'/'.$prefix.'/'.$archiveName, 'original-archive');
    $normal->objects[$prefix.'/'.$archiveName] = 'original-archive';
    $result = m03ProbeBackupDisk($normal, $prefix, $archiveName, $root);
    check($result['archive'] === 'remote_size_match', 'failed archive checked independently');
    check($normal->objects === [$prefix.'/'.$archiveName => 'original-archive'],
        'failed archive never changed');

    $normal->objects[$prefix.'/'.$archiveName] = 'short';
    $result = m03ProbeBackupDisk($normal, $prefix, $archiveName, $root);
    check($result['archive'] === 'remote_size_mismatch', 'short archive identified');

    try {
        m03ProbeBackupDisk($normal, $prefix, '../secret', $root);
        throw new RuntimeException('invalid archive accepted');
    } catch (InvalidArgumentException) {
        // Untrusted archive names cannot select paths or remote keys.
    }
    echo "M03 bounded backup disk probe tests passed.\n";
} finally {
    if (is_file($root.'/'.$prefix.'/'.$archiveName)) {
        unlink($root.'/'.$prefix.'/'.$archiveName);
    }
    rmdir($root.'/'.$prefix);
    rmdir($root.'/wayfindr-backups');
    rmdir($root);
}
