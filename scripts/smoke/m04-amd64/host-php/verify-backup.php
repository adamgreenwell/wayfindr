<?php

declare(strict_types=1);

require '/opt/wayfindr/apps/server/vendor/autoload.php';
$app = require '/opt/wayfindr/apps/server/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

try {
    [$script, $local, $key] = $argv;
    $path = realpath($local);
    if ($path === false || (! str_starts_with($path, '/opt/wayfindr/apps/server/storage/app/backups/')
            && $path !== '/var/tmp/wayfindr-m04-proof/handoff/archive.tar.gz')
        || ! preg_match('/\A[a-zA-Z0-9_\/.\-]+\z/', $key)) {
        throw new RuntimeException('backup_path_invalid');
    }
    $localBytes = file_get_contents($path);
    $remoteBytes = Illuminate\Support\Facades\Storage::disk('backups')->get($key);
    if (! is_string($localBytes) || ! is_string($remoteBytes)
        || ! hash_equals(hash('sha256', $localBytes), hash('sha256', $remoteBytes))) {
        throw new RuntimeException('backup_remote_bytes_mismatch');
    }
    echo json_encode(['archive_sha256' => hash('sha256', $localBytes),
        'archive_bytes' => strlen($localBytes), 'local_remote_bytes_equal' => true], JSON_THROW_ON_ERROR), "\n";
} catch (Throwable $error) {
    fwrite(STDERR, "backup_verification_failed\n");
    exit(1);
}
