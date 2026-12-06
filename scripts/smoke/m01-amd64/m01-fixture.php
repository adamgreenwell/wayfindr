<?php

declare(strict_types=1);

// Run once inside a fresh published Wayfindr web container, from /app/apps/server.
// The private state file is transferred separately from the managed archive.
require '/app/apps/server/vendor/autoload.php';
$app = require '/app/apps/server/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

use App\Enums\AccountPermission;
use App\Models\Account;
use App\Models\Conversation;
use App\Models\ConversationMessage;
use App\Models\ConversationMessageAttachment;
use App\Models\OutboundWebhookEndpoint;
use App\Models\Site;
use App\Models\Ticket;
use App\Models\User;
use App\Models\Visitor;
use Aws\Credentials\Credentials;
use Aws\S3\S3Client;
use Illuminate\Encryption\Encrypter;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Storage;

const M01_PRIVATE = '/app/apps/server/storage/app/m01-private.json';

function m01_check(bool $condition, string $code): void
{
    if (! $condition) {
        throw new RuntimeException($code);
    }
}

function m01_hmac(string $key, string $value): string
{
    return hash_hmac('sha256', $value, $key);
}

function m01_s3_client(): array
{
    $config = config('filesystems.disks.attachments-s3');
    m01_check(is_array($config), 's3_disk_missing');
    foreach (['key', 'secret', 'region', 'bucket', 'endpoint'] as $field) {
        m01_check(is_string($config[$field] ?? null) && $config[$field] !== '', 's3_config_incomplete');
    }
    m01_check(($config['use_path_style_endpoint'] ?? false) === true, 's3_path_style_required');
    $client = new S3Client([
        'version' => 'latest',
        'region' => $config['region'],
        'endpoint' => $config['endpoint'],
        'use_path_style_endpoint' => true,
        'credentials' => new Credentials($config['key'], $config['secret']),
    ]);

    return [$client, $config['bucket']];
}

function m01_attachment(
    ConversationMessage $message,
    Conversation $conversation,
    Site $site,
    string $disk,
    string $key,
    string $bytes,
    string $runKey
): array {
    m01_check(Storage::disk($disk)->put($key, $bytes) === true, 'attachment_write_failed');
    m01_check(Storage::disk($disk)->get($key) === $bytes, 'attachment_readback_failed');
    $row = ConversationMessageAttachment::query()->create([
        'conversation_message_id' => $message->id,
        'conversation_id' => $conversation->id,
        'account_id' => $site->account_id,
        'site_id' => $site->id,
        'uploaded_by_type' => null,
        'uploaded_by_id' => null,
        'storage_disk' => $disk,
        'storage_key' => $key,
        'original_filename' => 'synthetic.bin',
        'mime_type' => 'application/octet-stream',
        'size_bytes' => strlen($bytes),
        'checksum' => hash('sha256', $bytes),
        'status' => ConversationMessageAttachment::STATUS_READY,
    ]);

    return [
        'id' => $row->id,
        'message_id' => $message->id,
        'disk' => $disk,
        'key' => $key,
        'bytes_b64' => base64_encode($bytes),
        'bytes_hmac' => m01_hmac($runKey, $bytes),
    ];
}

try {
    m01_check(! file_exists(M01_PRIVATE), 'fixture_already_exists');
    m01_check(Account::query()->count() === 1 && Site::query()->count() === 1
        && User::query()->count() === 1, 'fresh_owner_baseline_required');
    m01_check(Visitor::query()->count() === 0 && Conversation::query()->count() === 0
        && Ticket::query()->count() === 0, 'fixture_database_not_empty');
    $account = Account::query()->sole();
    $site = Site::query()->sole();
    $owner = User::query()->sole();
    m01_check((int) $site->account_id === (int) $account->id
        && (int) $owner->account_id === (int) $account->id
        && $owner->hasAccountPermission(AccountPermission::HandleDataRequests), 'owner_scope_invalid');
    $oldKeys = config('app.previous_keys');
    m01_check(is_array($oldKeys) && count($oldKeys) === 1 && is_string($oldKeys[0])
        && str_starts_with($oldKeys[0], 'base64:'), 'one_previous_key_required');
    $oldRaw = base64_decode(substr($oldKeys[0], 7), true);
    m01_check(is_string($oldRaw) && strlen($oldRaw) === 32, 'previous_key_invalid');
    [$s3, $bucket] = m01_s3_client();
    if (! $s3->doesBucketExistV2($bucket)) {
        $s3->createBucket(['Bucket' => $bucket]);
    }
    m01_check($s3->doesBucketExistV2($bucket), 's3_bucket_unavailable');

    $runKey = random_bytes(32);
    $runId = bin2hex(random_bytes(8));
    $currentSecret = 'm01-current-'.bin2hex(random_bytes(24));
    $previousSecret = 'm01-previous-'.bin2hex(random_bytes(24));
    $site->identity_secret = $currentSecret;
    $site->save();
    $endpoint = OutboundWebhookEndpoint::query()->create([
        'account_id' => $account->id,
        'created_by_id' => $owner->id,
        'name' => 'Synthetic disabled endpoint',
        'url' => 'https://example.invalid/m01/'.$runId,
        'secret' => 'temporary-synthetic-secret',
        'secret_last_four' => substr($previousSecret, -4),
        'events' => [],
        'restricts_sites' => true,
        'disabled_at' => now(),
    ]);
    $oldEncrypter = new Encrypter($oldRaw, (string) config('app.cipher'));
    DB::table('outbound_webhook_endpoints')->where('id', $endpoint->id)
        ->update(['secret' => $oldEncrypter->encryptString($previousSecret)]);
    m01_check($site->fresh()?->identity_secret === $currentSecret
        && $endpoint->fresh()?->secret === $previousSecret, 'key_fallback_unverified');

    $people = [];
    $attachments = [];
    foreach (['survivor', 'victim'] as $kind) {
        $person = Visitor::query()->create([
            'site_id' => $site->id,
            'name' => 'Synthetic '.$kind.' '.$runId,
            'email' => $kind.'-'.$runId.'@example.invalid',
        ]);
        $conversation = new Conversation;
        $conversation->fill([
            'site_id' => $site->id,
            'visitor_id' => $person->id,
            'owner_session_id' => Conversation::NO_OWNER_SESSION,
            'support_code' => 'M01-'.strtoupper(bin2hex(random_bytes(5))),
            'status' => 'open',
            'subject' => 'Synthetic '.$kind.' support',
        ]);
        $conversation->saveQuietly();
        $message = new ConversationMessage;
        $message->fill([
            'conversation_id' => $conversation->id,
            'sender_type' => $person->getMorphClass(),
            'sender_id' => $person->id,
            'type' => 'text',
            'body' => 'Synthetic '.$kind.' message '.$runId,
        ]);
        $message->saveQuietly();
        $ticket = new Ticket;
        $ticket->fill([
            'account_id' => $account->id,
            'site_id' => $site->id,
            'conversation_id' => $conversation->id,
            'requester_id' => $person->id,
            'assignee_id' => $owner->id,
            'status' => 'open',
            'priority' => 'normal',
            'subject' => 'Synthetic '.$kind.' ticket '.$runId,
            'description' => 'Synthetic '.$kind.' ticket body '.$runId,
        ]);
        $ticket->saveQuietly();
        $people[$kind] = [
            'visitor_id' => $person->id,
            'conversation_id' => $conversation->id,
            'message_id' => $message->id,
            'ticket_id' => $ticket->id,
            'name_hmac' => m01_hmac($runKey, $person->name),
            'message_hmac' => m01_hmac($runKey, $message->body),
            'ticket_hmac' => m01_hmac($runKey, $ticket->subject.'\n'.$ticket->description),
        ];
        foreach (['local' => 'attachments', 'remote' => 'attachments-s3'] as $surface => $disk) {
            $bytes = random_bytes(257 + ($kind === 'victim' ? 13 : 0) + ($surface === 'remote' ? 19 : 0));
            $key = 'm01/'.$runId.'/'.$kind.'-'.$surface.'.bin';
            $attachments[$kind.'_'.$surface] = m01_attachment($message, $conversation, $site,
                $disk, $key, $bytes, $runKey);
        }
    }

    $state = [
        'schema' => 1,
        'created_at' => now()->toIso8601String(),
        'run_key_b64' => base64_encode($runKey),
        'current_key_hmac' => m01_hmac($runKey, (string) config('app.key')),
        'previous_key_hmac' => m01_hmac($runKey, $oldKeys[0]),
        'account_id' => $account->id,
        'site_id' => $site->id,
        'site_public_key_hmac' => m01_hmac($runKey, $site->public_key),
        'owner_id' => $owner->id,
        'site_current_hmac' => m01_hmac($runKey, $currentSecret),
        'endpoint_id' => $endpoint->id,
        'endpoint_previous_hmac' => m01_hmac($runKey, $previousSecret),
        'people' => $people,
        'attachments' => $attachments,
        'erasure_receipt' => null,
    ];
    $handle = fopen(M01_PRIVATE, 'x');
    m01_check($handle !== false, 'private_state_create_failed');
    chmod(M01_PRIVATE, 0600);
    $json = json_encode($state, JSON_THROW_ON_ERROR | JSON_PRETTY_PRINT);
    $offset = 0;
    while ($offset < strlen($json)) {
        $written = fwrite($handle, substr($json, $offset));
        m01_check(is_int($written) && $written > 0, 'private_state_write_failed');
        $offset += $written;
    }
    fflush($handle);
    if (function_exists('fsync')) {
        fsync($handle);
    }
    fclose($handle);
    echo json_encode(['fixture_created' => true, 'people' => 2, 'conversations' => 2,
        'tickets' => 2, 'attachments' => 4, 's3_readback' => true,
        'current_and_previous_decryption' => true], JSON_THROW_ON_ERROR), "\n";
} catch (Throwable $error) {
    fwrite(STDERR, 'm01_fixture_failed:'.get_class($error).':'.$error->getLine()."\n");
    exit(1);
}
