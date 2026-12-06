<?php

declare(strict_types=1);

require '/app/apps/server/vendor/autoload.php';
$app = require '/app/apps/server/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

try {
    $operation = $argv[1] ?? '';
    $digest = $argv[2] ?? '';
    $size = (int) ($argv[3] ?? 0);
    if (! preg_match('/^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/D', $operation)
        || ! preg_match('/^[a-f0-9]{64}$/D', $digest) || $size < 1000) {
        throw new RuntimeException('arguments_invalid');
    }
    $path = storage_path('app/managed-updates/'.$operation.'/archive.tar.gz');
    $run = App\Models\BackupRun::query()->where('archive_path', $path)
        ->where('status', App\Models\BackupRun::STATUS_SUCCEEDED)->sole();
    $key = $run->offsite_key;
    $expectedKey = '~^wayfindr-backups/[a-f0-9]{16}/protective/'.preg_quote($operation, '~')
        .'/wayfindr-backup-[0-9]{8}-[0-9]{6}-[a-f0-9]{6}\.tar\.gz$~D';
    if ($run->offsite_disk !== 'backups' || ! is_string($key)
        || ! preg_match($expectedKey, $key)) {
        throw new RuntimeException('offsite_record_invalid');
    }
    $local = file_get_contents($path);
    $remote = Illuminate\Support\Facades\Storage::disk('backups')->get($key);
    if (! is_string($local) || ! is_string($remote)
        || strlen($local) !== $size || strlen($remote) !== $size
        || hash('sha256', $local) !== $digest || hash('sha256', $remote) !== $digest) {
        throw new RuntimeException('offsite_bytes_mismatch');
    }
    echo json_encode(['schema' => 1, 'kind' => 'protective_offsite_backup',
        'operation_id' => $operation, 'archive_sha256' => $digest,
        'archive_bytes' => $size, 'offsite_exact_bytes_verified' => true], JSON_THROW_ON_ERROR), "\n";
} catch (Throwable $error) {
    fwrite(STDERR, 'm06_protective_offsite_check_failed:'.get_class($error).':'.$error->getLine()."\n");
    exit(1);
}
