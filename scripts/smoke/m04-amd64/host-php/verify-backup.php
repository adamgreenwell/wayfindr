<?php

declare(strict_types=1);

require __DIR__.'/verify-backup-lib.php';

try {
    require '/opt/wayfindr/apps/server/vendor/autoload.php';
    $app = require '/opt/wayfindr/apps/server/bootstrap/app.php';
    $app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

    if (count($argv) !== 3) {
        throw new M04BackupReadbackFailure('invalid_input');
    }
    [, $local, $key] = $argv;
    $result = m04VerifyBackupBytes(
        $local,
        $key,
        '/opt/wayfindr/apps/server/storage/app/backups',
        '/var/tmp/wayfindr-m04-proof/handoff/archive.tar.gz',
        fn (string $name): mixed => Illuminate\Support\Facades\Storage::disk('backups')->get($name),
        static function (): bool {
            // One read-only local socket probe, used only after the S3 read
            // fails. No retry or replacement archive is admitted.
            $socket = @fsockopen('127.0.0.1', 8334, $number, $message, 1.0);
            if (! is_resource($socket)) {
                return false;
            }
            fclose($socket);

            return true;
        },
        fn (string $name): mixed => Illuminate\Support\Facades\Storage::disk('backups')->exists($name),
    );
    echo json_encode($result, JSON_THROW_ON_ERROR), "\n";
} catch (Throwable $error) {
    fwrite(STDERR, 'M04_BACKUP_READBACK_REASON '.m04BackupReadbackReason($error)."\n");
    exit(1);
}
