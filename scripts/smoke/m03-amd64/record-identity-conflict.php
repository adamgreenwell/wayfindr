<?php

declare(strict_types=1);

// Disposable source VM only. Change the recorded commit, never the running image.
$source = $argv[1] ?? '';
$conflict = $argv[2] ?? '';
$path = '/app/apps/server/storage/app/release-state.json';

try {
    if (! preg_match('/^[a-f0-9]{40}$/', $source)
        || ! preg_match('/^[a-f0-9]{40}$/', $conflict) || $source === $conflict) {
        throw new RuntimeException('commit_arguments_invalid');
    }
    $original = file_get_contents($path);
    if (! is_string($original)) {
        throw new RuntimeException('release_state_missing');
    }
    $metadata = stat($path);
    if (! is_array($metadata) || ($metadata['mode'] & 0002) !== 0) {
        throw new RuntimeException('release_state_permissions_invalid');
    }
    $state = json_decode($original, true, 512, JSON_THROW_ON_ERROR);
    if (! is_array($state) || ($state['version'] ?? null) !== '1.7.1'
        || ($state['commit'] ?? null) !== $source) {
        throw new RuntimeException('source_release_state_unexpected');
    }
    $changed = $state;
    $changed['commit'] = $conflict;
    $encoded = json_encode($changed, JSON_THROW_ON_ERROR | JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n";
    $temporary = tempnam(dirname($path), '.m03-release-state-');
    if (! is_string($temporary)) {
        throw new RuntimeException('temporary_state_unavailable');
    }
    try {
        if (file_put_contents($temporary, $encoded, LOCK_EX) !== strlen($encoded)
            || ! chown($temporary, $metadata['uid'])
            || ! chgrp($temporary, $metadata['gid'])
            || ! chmod($temporary, $metadata['mode'] & 0777)
            || ! rename($temporary, $path)) {
            throw new RuntimeException('state_replace_failed');
        }
    } finally {
        if (is_file($temporary)) {
            unlink($temporary);
        }
    }
    $observed = json_decode((string) file_get_contents($path), true, 512, JSON_THROW_ON_ERROR);
    if ($observed !== $changed || ($observed['commit'] ?? null) !== $conflict) {
        throw new RuntimeException('state_readback_failed');
    }
    unset($observed['commit'], $state['commit']);
    if ($observed !== $state) {
        throw new RuntimeException('unrelated_state_field_changed');
    }
    echo json_encode([
        'schema' => 1,
        'kind' => 'recorded_source_commit_conflict',
        'recorded_release' => 'v1.7.1',
        'running_release' => 'v1.7.1',
        'running_commit' => $source,
        'recorded_commit' => $conflict,
        'semantic_fields_unchanged' => true,
        'state_before_sha256' => hash('sha256', $original),
        'state_after_sha256' => hash_file('sha256', $path),
    ], JSON_THROW_ON_ERROR), "\n";
} catch (Throwable $error) {
    fwrite(STDERR, 'm03_identity_fault_failed:'.get_class($error).':'.$error->getLine()."\n");
    exit(1);
}
