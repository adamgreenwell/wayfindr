<?php

declare(strict_types=1);

// Run on the independent restore guest after copying the private state and
// latest erasure ledger, and before restoring the pre-erasure archive. Its
// remote object store must be a separate disposable instance.
require '/app/apps/server/vendor/autoload.php';
$app = require '/app/apps/server/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

use App\Support\Visitors\ErasureLedger;
use Aws\Credentials\Credentials;
use Aws\S3\S3Client;
use Illuminate\Support\Facades\Storage;

const M01_PRIVATE = '/app/apps/server/storage/app/m01-private.json';

function m01_assert(bool $condition, string $code): void
{
    if (! $condition) {
        throw new RuntimeException($code);
    }
}

try {
    $state = json_decode((string) file_get_contents(M01_PRIVATE), true, 512, JSON_THROW_ON_ERROR);
    m01_assert(is_array($state) && ($state['schema'] ?? null) === 1, 'private_state_invalid');
    $runKey = base64_decode((string) ($state['run_key_b64'] ?? ''), true);
    $receipt = $state['erasure_receipt'] ?? null;
    m01_assert(is_string($runKey) && strlen($runKey) === 32, 'run_key_invalid');
    m01_assert(is_string($receipt) && $receipt !== ''
        && is_array(app(ErasureLedger::class)->find($receipt)), 'latest_ledger_missing');

    $config = config('filesystems.disks.attachments-s3');
    m01_assert(is_array($config), 's3_disk_missing');
    foreach (['key', 'secret', 'region', 'bucket', 'endpoint'] as $field) {
        m01_assert(is_string($config[$field] ?? null) && $config[$field] !== '', 's3_config_incomplete');
    }
    m01_assert(($config['use_path_style_endpoint'] ?? false) === true, 's3_path_style_required');
    $client = new S3Client([
        'version' => 'latest',
        'region' => $config['region'],
        'endpoint' => $config['endpoint'],
        'use_path_style_endpoint' => true,
        'credentials' => new Credentials($config['key'], $config['secret']),
    ]);
    if (! $client->doesBucketExistV2($config['bucket'])) {
        $client->createBucket(['Bucket' => $config['bucket']]);
    }
    m01_assert($client->doesBucketExistV2($config['bucket']), 'bucket_unavailable');

    $remote = $state['attachments'] ?? [];
    $disk = Storage::disk('attachments-s3');
    foreach (['survivor_remote', 'victim_remote'] as $name) {
        $record = $remote[$name] ?? null;
        m01_assert(is_array($record) && ($record['disk'] ?? null) === 'attachments-s3',
            'remote_record_invalid');
        $key = $record['key'] ?? null;
        $bytes = base64_decode((string) ($record['bytes_b64'] ?? ''), true);
        m01_assert(is_string($key) && str_starts_with($key, 'm01/') && is_string($bytes)
            && hash_equals((string) ($record['bytes_hmac'] ?? ''), hash_hmac('sha256', $bytes, $runKey)),
            'remote_object_invalid');
        m01_assert($disk->put($key, $bytes) === true && $disk->get($key) === $bytes,
            'remote_readback_failed');
    }

    echo json_encode(['remote_objects_seeded' => 2, 'remote_readback' => true,
        'latest_ledger_present' => true], JSON_THROW_ON_ERROR), "\n";
} catch (Throwable $error) {
    fwrite(STDERR, 'm01_seed_restore_s3_failed:'.get_class($error).':'.$error->getLine()."\n");
    exit(1);
}
