<?php

declare(strict_types=1);

// Disposable guest only: create a foreign conversation and toggle operator authority.
require '/app/apps/server/vendor/autoload.php';
$app = require '/app/apps/server/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

use App\Models\Account;
use App\Models\Conversation;
use App\Models\Site;
use App\Models\User;
use App\Models\Visitor;
use Illuminate\Support\Facades\DB;

$mode = $argv[1] ?? '';
if (! in_array($mode, ['role_off', 'role_on', 'mfa_on', 'mfa_off', 'channel', 'foreign_setup'], true)) {
    throw new RuntimeException('mode_invalid');
}
$operator = User::query()->where('email', 'operator@example.test')->sole();
if ($mode === 'foreign_setup') {
    if (Conversation::query()->where('support_code', 'like', 'M14-%')->exists()) {
        throw new RuntimeException('foreign_conversation_already_exists');
    }
    DB::transaction(function () use ($operator): void {
        $suffix = bin2hex(random_bytes(8));
        $account = Account::query()->create([
            'name' => 'M14 Foreign Lab', 'slug' => 'm14-foreign-'.$suffix,
        ]);
        $site = Site::query()->create([
            'account_id' => $account->id, 'name' => 'M14 Foreign Site',
            'public_key' => 'site_'.bin2hex(random_bytes(16)),
        ]);
        $visitor = Visitor::query()->create([
            'site_id' => $site->id, 'name' => 'M14 Foreign Visitor',
        ]);
        $conversation = new Conversation;
        $conversation->fill([
            'site_id' => $site->id, 'visitor_id' => $visitor->id,
            'owner_session_id' => Conversation::NO_OWNER_SESSION,
            'support_code' => 'M14-'.strtoupper(bin2hex(random_bytes(5))),
            'status' => 'open', 'subject' => 'M14 Foreign Conversation',
        ]);
        $conversation->saveQuietly();
        if ((int) $account->id === (int) $operator->account_id
            || (int) $conversation->site->account_id !== (int) $account->id) {
            throw new RuntimeException('foreign_account_invalid');
        }
    });
    echo json_encode(['schema' => 1, 'mode' => $mode, 'verified' => true], JSON_THROW_ON_ERROR), "\n";
    exit(0);
}
if ($mode === 'channel') {
    $private = json_decode(file_get_contents('/app/apps/server/storage/app/m01-private.json'), true,
        flags: JSON_THROW_ON_ERROR);
    $id = $private['people']['survivor']['conversation_id'] ?? null;
    if (! is_int($id)) {
        throw new RuntimeException('conversation_id_invalid');
    }
    $conversation = Conversation::query()->with('site')->findOrFail($id);
    $foreign = Conversation::query()->with('site')->where('support_code', 'like', 'M14-%')->sole();
    if (! is_string($conversation->support_code) || $conversation->support_code === ''
        || ! $conversation->site || (int) $conversation->site->account_id !== (int) $operator->account_id
        || ! $foreign->site || (int) $foreign->site->account_id === (int) $operator->account_id
        || $foreign->support_code === $conversation->support_code) {
        throw new RuntimeException('support_code_invalid');
    }
    echo json_encode(['schema' => 1, 'channel' => 'private-conversations.'.$conversation->support_code,
        'foreign_channel' => 'private-conversations.'.$foreign->support_code,
        'foreign_conversation_exists' => true, 'distinct_accounts' => true],
        JSON_THROW_ON_ERROR), "\n";
    exit(0);
}
if ($operator->hasTwoFactorAuthentication()) {
    throw new RuntimeException('unexpected_two_factor_enrollment');
}
if (str_starts_with($mode, 'role_')) {
    $operator->forceFill(['platform_role' => $mode === 'role_on' ? 'operator' : null])->save();
    if ($operator->fresh()->isPlatformOperator() !== ($mode === 'role_on')) {
        throw new RuntimeException('role_toggle_unverified');
    }
} else {
    $operator->account->forceFill(['requires_two_factor' => $mode === 'mfa_on'])->save();
    if ($operator->account->fresh()->requires_two_factor !== ($mode === 'mfa_on')) {
        throw new RuntimeException('mfa_toggle_unverified');
    }
}
echo json_encode(['schema' => 1, 'mode' => $mode, 'verified' => true], JSON_THROW_ON_ERROR), "\n";
