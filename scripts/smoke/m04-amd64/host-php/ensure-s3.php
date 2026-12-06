<?php

declare(strict_types=1);

require '/opt/wayfindr/apps/server/vendor/autoload.php';
$app = require '/opt/wayfindr/apps/server/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

try {
    foreach (['attachments-s3', 'backups'] as $disk) {
        $config = config("filesystems.disks.$disk");
        if (! is_array($config) || ($config['use_path_style_endpoint'] ?? null) !== true) {
            throw new RuntimeException('s3_disk_invalid');
        }
        $client = new Aws\S3\S3Client([
            'version' => 'latest', 'region' => $config['region'],
            'endpoint' => $config['endpoint'], 'use_path_style_endpoint' => true,
            'credentials' => new Aws\Credentials\Credentials($config['key'], $config['secret']),
        ]);
        if (! $client->doesBucketExistV2($config['bucket'])) {
            $client->createBucket(['Bucket' => $config['bucket']]);
        }
        if (! $client->doesBucketExistV2($config['bucket'])) {
            throw new RuntimeException('s3_bucket_unavailable');
        }
    }
    echo json_encode(['separate_s3_services_ready' => true], JSON_THROW_ON_ERROR), "\n";
} catch (Throwable $error) {
    fwrite(STDERR, "s3_preflight_failed\n");
    exit(1);
}
