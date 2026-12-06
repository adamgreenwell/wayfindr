<?php

declare(strict_types=1);

// Read-only verifier for the private M01 used-install state. Run on the source
// before/after update, after erasure, and on an independent restored guest.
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
use App\Models\Visitor;
use App\Models\VisitorErasure;
use App\Support\Visitors\ErasureLedger;
use Illuminate\Support\Facades\Storage;

const M01_PRIVATE = '/app/apps/server/storage/app/m01-private.json';

function m01_equal_hmac(string $key, mixed $value, mixed $expected): bool
{
    return is_string($value) && is_string($expected)
        && hash_equals($expected, hash_hmac('sha256', $value, $key));
}

function m01_equal_id(mixed $actual, mixed $expected): bool
{
    return is_numeric($actual) && is_numeric($expected) && (int) $actual === (int) $expected;
}

function m01_row_present(array $record, string $runKey, int $siteId, int $ownerId): bool
{
    $visitor = Visitor::query()->find($record['visitor_id'] ?? 0);
    $conversation = Conversation::query()->find($record['conversation_id'] ?? 0);
    $message = ConversationMessage::query()->find($record['message_id'] ?? 0);
    $ticket = Ticket::query()->find($record['ticket_id'] ?? 0);

    return $visitor instanceof Visitor && $conversation instanceof Conversation
        && $message instanceof ConversationMessage && $ticket instanceof Ticket
        && m01_equal_id($visitor->site_id, $siteId)
        && m01_equal_hmac($runKey, $visitor->name, $record['name_hmac'] ?? null)
        && m01_equal_id($conversation->site_id, $siteId)
        && m01_equal_id($conversation->visitor_id, $visitor->id)
        && m01_equal_id($message->conversation_id, $conversation->id)
        && $message->sender_type === $visitor->getMorphClass()
        && m01_equal_id($message->sender_id, $visitor->id)
        && m01_equal_hmac($runKey, $message->body, $record['message_hmac'] ?? null)
        && m01_equal_id($ticket->site_id, $siteId)
        && m01_equal_id($ticket->conversation_id, $conversation->id)
        && m01_equal_id($ticket->requester_id, $visitor->id)
        && m01_equal_id($ticket->assignee_id, $ownerId)
        && m01_equal_hmac($runKey, $ticket->subject.'\n'.$ticket->description,
            $record['ticket_hmac'] ?? null);
}

function m01_victim_erased(array $record, int $siteId): bool
{
    $ticket = Ticket::query()->find($record['ticket_id'] ?? 0);

    return ! Visitor::query()->whereKey($record['visitor_id'] ?? 0)->exists()
        && ! Conversation::query()->whereKey($record['conversation_id'] ?? 0)->exists()
        && ! ConversationMessage::query()->whereKey($record['message_id'] ?? 0)->exists()
        && $ticket instanceof Ticket
        && m01_equal_id($ticket->site_id, $siteId)
        && $ticket->requester_id === null && $ticket->conversation_id === null
        && $ticket->description === null
        && data_get($ticket->metadata, 'requester_erased') === true;
}

function m01_attachment_ok(array $record, string $runKey, int $accountId, int $siteId, bool $erased): bool
{
    $disk = $record['disk'] ?? null;
    $key = $record['key'] ?? null;
    if (! is_string($disk) || ! in_array($disk, ['attachments', 'attachments-s3'], true)
        || ! is_string($key) || ! str_starts_with($key, 'm01/')) {
        return false;
    }

    $row = ConversationMessageAttachment::query()->find($record['id'] ?? 0);
    $message = ConversationMessage::query()->find($record['message_id'] ?? 0);
    $storage = Storage::disk($disk);
    if ($erased) {
        return $row === null && ! $storage->exists($key);
    }

    $bytes = base64_decode((string) ($record['bytes_b64'] ?? ''), true);

    return $row instanceof ConversationMessageAttachment
        && $message instanceof ConversationMessage && is_string($bytes)
        && m01_equal_id($row->conversation_message_id, $record['message_id'] ?? null)
        && m01_equal_id($row->conversation_id, $message->conversation_id)
        && m01_equal_id($row->account_id, $accountId)
        && m01_equal_id($row->site_id, $siteId)
        && $row->storage_disk === $disk && $row->storage_key === $key
        && $row->status === ConversationMessageAttachment::STATUS_READY
        && (int) $row->size_bytes === strlen($bytes)
        && hash_equals((string) $row->checksum, hash('sha256', $bytes))
        && m01_equal_hmac($runKey, $bytes, $record['bytes_hmac'] ?? null)
        && $storage->exists($key)
        && $storage->get($key) === $bytes;
}

try {
    $stage = $argv[1] ?? '';
    if (! in_array($stage, ['before', 'after_metadata', 'after_pull', 'after_preparation', 'after_fault', 'after', 'post_erasure', 'restored'], true)) {
        throw new RuntimeException('invalid_stage');
    }
    $state = json_decode((string) file_get_contents(M01_PRIVATE), true, 512, JSON_THROW_ON_ERROR);
    if (! is_array($state) || ($state['schema'] ?? null) !== 1) {
        throw new RuntimeException('invalid_private_state');
    }
    $runKey = base64_decode((string) ($state['run_key_b64'] ?? ''), true);
    if (! is_string($runKey) || strlen($runKey) !== 32) {
        throw new RuntimeException('invalid_run_key');
    }
    $accountId = (int) $state['account_id'];
    $siteId = (int) $state['site_id'];
    $ownerId = (int) $state['owner_id'];
    $account = Account::query()->find($accountId);
    $site = Site::query()->find($siteId);
    $owner = User::query()->find($ownerId);
    $endpoint = OutboundWebhookEndpoint::query()->find($state['endpoint_id'] ?? 0);
    $oldKeys = config('app.previous_keys');
    $erased = in_array($stage, ['post_erasure', 'restored'], true);
    $people = $state['people'] ?? [];
    $attachments = $state['attachments'] ?? [];
    $receiptId = $state['erasure_receipt'] ?? null;

    $checks = [
        'application_key' => is_string(config('app.key'))
            && m01_equal_hmac($runKey, config('app.key'), $state['current_key_hmac'] ?? null)
            && is_array($oldKeys) && count($oldKeys) === 1
            && m01_equal_hmac($runKey, $oldKeys[0], $state['previous_key_hmac'] ?? null),
        'installation_identity' => $account instanceof Account && $site instanceof Site
            && $owner instanceof User
            && m01_equal_id($site->account_id, $accountId)
            && m01_equal_id($owner->account_id, $accountId)
            && m01_equal_hmac($runKey, $site->public_key, $state['site_public_key_hmac'] ?? null),
        'encrypted_settings' => $site instanceof Site && $endpoint instanceof OutboundWebhookEndpoint
            && m01_equal_id($endpoint->account_id, $accountId)
            && $endpoint->disabled_at !== null
            && m01_equal_hmac($runKey, $site->identity_secret, $state['site_current_hmac'] ?? null)
            && m01_equal_hmac($runKey, $endpoint->secret, $state['endpoint_previous_hmac'] ?? null),
        'conversations' => is_array($people)
            && isset($people['survivor'], $people['victim'])
            && m01_row_present($people['survivor'], $runKey, $siteId, $ownerId)
            && ($erased
                ? m01_victim_erased($people['victim'], $siteId)
                : m01_row_present($people['victim'], $runKey, $siteId, $ownerId)),
        'local_attachments' => is_array($attachments)
            && isset($attachments['survivor_local'], $attachments['victim_local'])
            && m01_attachment_ok($attachments['survivor_local'], $runKey, $accountId, $siteId, false)
            && m01_attachment_ok($attachments['victim_local'], $runKey, $accountId, $siteId, $erased),
        'remote_attachments' => is_array($attachments)
            && isset($attachments['survivor_remote'], $attachments['victim_remote'])
            && m01_attachment_ok($attachments['survivor_remote'], $runKey, $accountId, $siteId, false)
            && m01_attachment_ok($attachments['victim_remote'], $runKey, $accountId, $siteId, $erased),
    ];

    if ($erased) {
        $receipt = is_string($receiptId)
            ? VisitorErasure::query()->where('public_id', $receiptId)->first() : null;
        $entry = is_string($receiptId) ? app(ErasureLedger::class)->find($receiptId) : null;
        $checks['erasure_tombstones'] = $receipt instanceof VisitorErasure
            && is_array($entry)
            && m01_equal_id($receipt->erased_visitor_id, $people['victim']['visitor_id'] ?? null)
            && m01_equal_id($receipt->site_id, $siteId)
            && m01_equal_id($entry['erased_visitor_id'] ?? null, $people['victim']['visitor_id'] ?? null)
            && m01_equal_hmac($runKey, $entry['site_public_key'] ?? null,
                $state['site_public_key_hmac'] ?? null)
            && ($receipt->pending_files === null || $receipt->pending_files === []);
    } else {
        $checks['erasure_tombstones'] = $receiptId === null
            && VisitorErasure::query()->count() === 0
            && ! app(ErasureLedger::class)->holdsEntries();
    }

    $passed = ! in_array(false, $checks, true);
    echo json_encode(['stage' => $stage, 'checks' => $checks, 'passed' => $passed], JSON_THROW_ON_ERROR), "\n";
    exit($passed ? 0 : 1);
} catch (Throwable $error) {
    fwrite(STDERR, 'm01_verify_failed:'.get_class($error).':'.$error->getLine()."\n");
    exit(1);
}
