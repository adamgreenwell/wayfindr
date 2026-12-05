<?php

declare(strict_types=1);

// Invoke only after the managed protective archive is final and retained.
// The explicit argument makes a premature invocation harder to do by accident.
require '/app/apps/server/vendor/autoload.php';
$app = require '/app/apps/server/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

use App\Models\User;
use App\Models\Visitor;
use App\Models\VisitorErasure;
use App\Support\Visitors\ErasureLedger;
use App\Support\Visitors\VisitorEraser;

const M01_PRIVATE = '/app/apps/server/storage/app/m01-private.json';

function m01_assert(bool $condition, string $code): void
{
    if (! $condition) {
        throw new RuntimeException($code);
    }
}

function m01_save_state(array $state): void
{
    $temp = M01_PRIVATE.'.'.bin2hex(random_bytes(8)).'.tmp';
    $json = json_encode($state, JSON_THROW_ON_ERROR | JSON_PRETTY_PRINT);
    $handle = fopen($temp, 'x');
    m01_assert($handle !== false, 'state_temp_create_failed');
    chmod($temp, 0600);
    $offset = 0;
    while ($offset < strlen($json)) {
        $written = fwrite($handle, substr($json, $offset));
        m01_assert(is_int($written) && $written > 0, 'state_temp_write_failed');
        $offset += $written;
    }
    fflush($handle);
    if (function_exists('fsync')) {
        fsync($handle);
    }
    fclose($handle);
    m01_assert(rename($temp, M01_PRIVATE), 'state_rename_failed');
}

try {
    m01_assert(($argv[1] ?? '') === 'after-snapshot', 'snapshot_confirmation_argument_required');
    $state = json_decode((string) file_get_contents(M01_PRIVATE), true, 512, JSON_THROW_ON_ERROR);
    m01_assert(is_array($state) && ($state['schema'] ?? null) === 1, 'private_state_invalid');
    $victimId = (int) ($state['people']['victim']['visitor_id'] ?? 0);
    m01_assert($victimId > 0, 'victim_id_invalid');
    $existing = VisitorErasure::query()
        ->where('account_id', $state['account_id'])
        ->where('site_id', $state['site_id'])
        ->where('erased_visitor_id', $victimId)->first();
    if ($existing instanceof VisitorErasure) {
        m01_assert(! Visitor::query()->whereKey($victimId)->exists(), 'erasure_receipt_conflict');
        $receipt = $existing;
    } else {
        m01_assert(($state['erasure_receipt'] ?? null) === null, 'state_receipt_conflict');
        $owner = User::query()->findOrFail($state['owner_id']);
        $victim = Visitor::query()->findOrFail($victimId);
        $receipt = app(VisitorEraser::class)->erase($owner, $victim);
    }
    m01_assert(($state['erasure_receipt'] ?? null) === null
        || $state['erasure_receipt'] === $receipt->public_id, 'state_receipt_mismatch');
    $state['erasure_receipt'] = $receipt->public_id;
    m01_save_state($state);
    $entry = app(ErasureLedger::class)->find($receipt->public_id);
    $clean = $receipt->pending_files === null || $receipt->pending_files === [];
    $committed = is_array($entry);
    echo json_encode(['erasure_recorded' => true, 'ledger_committed' => $committed,
        'pending_files_clean' => $clean], JSON_THROW_ON_ERROR), "\n";
    exit($clean && $committed ? 0 : 1);
} catch (Throwable $error) {
    fwrite(STDERR, 'm01_erase_failed:'.get_class($error).':'.$error->getLine()."\n");
    exit(1);
}
