<?php

declare(strict_types=1);

// Run inside the published web image. All observations are fixed enums; client
// exceptions, object keys, configuration and guest paths stay in the guest.
$mode = $argv[1] ?? '';
$archiveName = $argv[2] ?? null;
if (! in_array($mode, ['preflight', 'failed'], true)
    || ($mode === 'preflight' && $archiveName !== null)
    || ($mode === 'failed' && (! is_string($archiveName)
        || preg_match('/^wayfindr-backup-[0-9]{8}-[0-9]{6}-[a-f0-9]{6}\.tar\.gz$/', $archiveName) !== 1))) {
    exit(2);
}

$config = 'unknown';
$result = ['archive' => 'unknown', 'write' => 'unknown', 'exists' => 'unknown',
    'read' => 'skipped', 'cleanup' => 'unknown'];
try {
    require '/app/apps/server/vendor/autoload.php';
    $app = require '/app/apps/server/bootstrap/app.php';
    $app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
    require __DIR__.'/probe-backup-s3-lib.php';
    $config = config('wayfindr.backup.disk') === 'backups'
        && config('filesystems.disks.backups.bucket') === 'wayfindr-m03-backup'
        ? 'match' : 'mismatch';
    if ($config === 'match') {
        $prefix = $app->make(App\Support\Backup\BackupService::class)->backupPrefix();
        $result = m03ProbeBackupDisk(Illuminate\Support\Facades\Storage::disk('backups'),
            $prefix, $archiveName, '/tmp/m03-backup');
    }
} catch (Throwable) {
    // No exception text can cross the public guest-log boundary.
}

printf('M03_BACKUP_S3_PROBE mode=%s config=%s archive=%s write=%s exists=%s read=%s cleanup=%s'."\n",
    $mode, $config, $result['archive'], $result['write'], $result['exists'],
    $result['read'], $result['cleanup']);
exit($mode === 'failed' || ($config === 'match' && $result['write'] === 'true'
    && $result['exists'] === 'present' && $result['read'] === 'match'
    && $result['cleanup'] === 'removed') ? 0 : 1);
