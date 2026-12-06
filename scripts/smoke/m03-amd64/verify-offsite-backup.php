<?php

declare(strict_types=1);

require '/app/apps/server/vendor/autoload.php';
$app = require '/app/apps/server/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

try {
    $key = $argv[1] ?? '';
    $digest = $argv[2] ?? '';
    $size = (int) ($argv[3] ?? 0);
    if (! preg_match('~^wayfindr-backups/[a-f0-9]{16}/wayfindr-backup-[0-9]{8}-[0-9]{6}-[a-f0-9]{6}\.tar\.gz$~', $key)
        || ! preg_match('/^[a-f0-9]{64}$/', $digest) || $size < 1000) {
        throw new RuntimeException('backup_arguments_invalid');
    }
    $bytes = Illuminate\Support\Facades\Storage::disk('backups')->get($key);
    if (! is_string($bytes) || strlen($bytes) !== $size || hash('sha256', $bytes) !== $digest) {
        throw new RuntimeException('offsite_backup_mismatch');
    }
    echo json_encode(['offsite_exists' => true, 'size_and_sha256_match' => true], JSON_THROW_ON_ERROR), "\n";
} catch (Throwable $error) {
    fwrite(STDERR, 'm03_offsite_backup_check_failed:'.get_class($error).':'.$error->getLine()."\n");
    exit(1);
}
