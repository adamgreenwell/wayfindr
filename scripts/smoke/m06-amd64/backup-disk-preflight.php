<?php

declare(strict_types=1);

// Run as the ordinary web user. Only fixed verdicts leave this guest process.
$config = 'unknown';
$prefixState = 'unknown';
$result = ['archive' => 'not_checked', 'write' => 'unknown', 'exists' => 'unknown',
    'read' => 'skipped', 'cleanup' => 'unknown'];
$gateway = $argv[1] ?? null;
try {
    require '/app/apps/server/vendor/autoload.php';
    $app = require '/app/apps/server/bootstrap/app.php';
    $app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
    require __DIR__.'/probe-backup-s3-lib.php';
    $config = is_string($gateway)
        && preg_match('/^172\.[0-9]{1,3}\.[0-9]{1,3}\.1$/D', $gateway) === 1
        && config('wayfindr.backup.disk') === 'backups'
        && config('filesystems.disks.backups.driver') === 's3'
        && config('filesystems.disks.backups.bucket') === 'wayfindr-m06-backup'
        && config('filesystems.disks.backups.root') === 'backups'
        && config('filesystems.disks.backups.endpoint') === ('http://'.$gateway.':8334')
        && config('filesystems.disks.backups.use_path_style_endpoint') === true
        ? 'match' : 'mismatch';
    if ($config === 'match') {
        $prefix = $app->make(App\Support\Backup\BackupService::class)->backupPrefix();
        $expected = 'wayfindr-backups/'.substr(hash('sha256', (string) config('app.key')), 0, 16);
        $prefixState = $prefix === $expected ? 'match' : 'mismatch';
        if ($prefixState === 'match') {
            // Null archive name: touch only a fresh random 4 KiB probe object.
            $result = m03ProbeBackupDisk(Illuminate\Support\Facades\Storage::disk('backups'),
                $prefix, null, '/tmp/m06-backup');
        }
    }
} catch (Throwable) {
    // No exception detail, object key, credential, or path crosses this boundary.
}

printf('M06_BACKUP_S3_PREFLIGHT config=%s prefix=%s write=%s exists=%s read=%s cleanup=%s'."\n",
    $config, $prefixState, $result['write'], $result['exists'], $result['read'], $result['cleanup']);
exit($config === 'match' && $prefixState === 'match'
    && $result['write'] === 'true' && $result['exists'] === 'present'
    && $result['read'] === 'match' && $result['cleanup'] === 'removed' ? 0 : 1);
