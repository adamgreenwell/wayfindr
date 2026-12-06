<?php

declare(strict_types=1);

// Disposable guest only: toggle one synthetic operator's authority for M14.
require '/app/apps/server/vendor/autoload.php';
$app = require '/app/apps/server/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

use App\Models\User;

$mode = $argv[1] ?? '';
if (! in_array($mode, ['role_off', 'role_on', 'mfa_on', 'mfa_off', 'channel'], true)) {
    throw new RuntimeException('mode_invalid');
}
$operator = User::query()->where('email', 'operator@example.test')->sole();
if ($mode === 'channel') {
    $private = json_decode(file_get_contents('/app/apps/server/storage/app/m01-private.json'), true,
        flags: JSON_THROW_ON_ERROR);
    $id = $private['people']['survivor']['conversation_id'] ?? null;
    if (! is_int($id)) {
        throw new RuntimeException('conversation_id_invalid');
    }
    $conversation = App\Models\Conversation::query()->findOrFail($id);
    if (! is_string($conversation->support_code) || $conversation->support_code === '') {
        throw new RuntimeException('support_code_invalid');
    }
    echo json_encode(['schema' => 1, 'channel' => 'private-conversations.'.$conversation->support_code],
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
