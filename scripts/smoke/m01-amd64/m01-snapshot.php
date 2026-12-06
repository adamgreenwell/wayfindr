<?php

declare(strict_types=1);

// Run after m01-verify.php. Export only run-keyed digests of observed data.
require '/app/apps/server/vendor/autoload.php';
$app = require '/app/apps/server/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

use App\Models\Account;
use App\Models\Conversation;
use App\Models\ConversationMessage;
use App\Models\ConversationMessageAttachment;
use App\Models\OutboundWebhookEndpoint;
use App\Models\Site;
use App\Models\Ticket;
use App\Models\User;
use App\Models\VisitorErasure;
use App\Support\Visitors\ErasureLedger;
use Illuminate\Support\Facades\Storage;

try {
    $stage = $argv[1] ?? '';
    if (! in_array($stage, ['before', 'after_metadata', 'after_pull', 'after_preparation', 'after_fault', 'after', 'post_erasure', 'restored'], true)) {
        throw new RuntimeException('stage_invalid');
    }
    $state = json_decode((string) file_get_contents('/app/apps/server/storage/app/m01-private.json'), true, 512, JSON_THROW_ON_ERROR);
    $key = base64_decode((string) ($state['run_key_b64'] ?? ''), true);
    if (! is_string($key) || strlen($key) !== 32 || ($state['schema'] ?? null) !== 1) {
        throw new RuntimeException('fixture_invalid');
    }
    $person = $state['people']['survivor'];
    $account = Account::query()->findOrFail($state['account_id']);
    $site = Site::query()->findOrFail($state['site_id']);
    $owner = User::query()->findOrFail($state['owner_id']);
    $endpoint = OutboundWebhookEndpoint::query()->findOrFail($state['endpoint_id']);
    $conversation = Conversation::query()->findOrFail($person['conversation_id']);
    $message = ConversationMessage::query()->findOrFail($person['message_id']);
    $ticket = Ticket::query()->findOrFail($person['ticket_id']);
    $attachments = [];
    foreach (['survivor_local', 'survivor_remote'] as $name) {
        $expected = $state['attachments'][$name];
        $row = ConversationMessageAttachment::query()->findOrFail($expected['id']);
        $attachments[$name] = [
            (int) $row->id, $row->storage_disk, $row->storage_key,
            hash('sha256', Storage::disk($row->storage_disk)->get($row->storage_key)),
        ];
    }
    $previous = config('app.previous_keys');
    if (! is_array($previous) || count($previous) !== 1) {
        throw new RuntimeException('previous_key_invalid');
    }
    $erasure = ['not_yet_erased'];
    if (in_array($stage, ['post_erasure', 'restored'], true)) {
        $receiptId = $state['erasure_receipt'] ?? null;
        $receipt = VisitorErasure::query()->where('public_id', $receiptId)->firstOrFail();
        $ledger = app(ErasureLedger::class)->find($receiptId);
        if (! is_array($ledger)) {
            throw new RuntimeException('ledger_missing');
        }
        $erasure = [$receipt->public_id, (int) $receipt->erased_visitor_id,
            (int) $receipt->site_id, (int) $ledger['erased_visitor_id'], $ledger['site_public_key']];
    }
    $observed = [
        'conversations' => [(int) $conversation->id, $conversation->subject,
            (int) $message->id, $message->body, (int) $ticket->id,
            $ticket->subject, $ticket->description, $state['people']['victim']['message_hmac']],
        'local_attachments' => [$attachments['survivor_local'], $state['attachments']['victim_local']['bytes_hmac']],
        'remote_attachments' => [$attachments['survivor_remote'], $state['attachments']['victim_remote']['bytes_hmac']],
        'encrypted_settings' => [$site->identity_secret, $endpoint->secret],
        'application_key' => [config('app.key'), $previous[0]],
        'installation_identity' => [(int) $account->id, $account->name,
            (int) $site->id, $site->public_key, (int) $owner->id, $owner->email],
        'erasure_tombstones' => $erasure,
    ];
    $digests = [];
    foreach ($observed as $name => $value) {
        $digests[$name] = hash_hmac('sha256', json_encode($value, JSON_THROW_ON_ERROR), $key);
    }
    $runId = explode('/', $state['attachments']['survivor_local']['key'])[1] ?? '';
    if (! preg_match('/^[0-9a-f]{16}$/', $runId)) {
        throw new RuntimeException('run_id_invalid');
    }
    $counts = [
        'conversations' => 1,
        'local_attachments' => 1,
        'remote_attachments' => 1,
        'encrypted_settings' => 2,
        'application_key' => 2,
        'installation_identity' => 3,
        'erasure_tombstones' => 1,
    ];
    echo json_encode(['stage' => $stage, 'run_id' => $runId,
        'digests' => $digests, 'counts' => $counts], JSON_THROW_ON_ERROR), "\n";
} catch (Throwable $error) {
    fwrite(STDERR, 'm01_snapshot_failed:'.get_class($error).':'.$error->getLine()."\n");
    exit(1);
}
