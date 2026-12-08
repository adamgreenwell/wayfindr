#!/usr/bin/env python3
"""Guest-local, disposable AMD64 M01 operator client; credentials stay in the guest."""

import argparse
import http.cookiejar
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import secrets
import ssl
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor, HTTPSHandler, ProxyHandler, Request
from uuid import uuid4

span = Path('/root/m01-amd64/span').read_text().strip()
assert span in {'patch', 'minor', 'skipped', 'identity', 'failures', 'disk', 'backup',
                'network', 'restart', 'long', 'duplicate', 'conflict', 'reboot', 'migration', 'm14', 'm15', 'stale', 'origin', 'realtime'}
pair_name = ('patch' if span in {'failures', 'disk', 'backup', 'network', 'duplicate', 'conflict'}
             else 'identity' if span in {'restart', 'long', 'reboot', 'migration', 'm14', 'stale', 'origin', 'realtime'} else 'minor' if span == 'm15' else span)
pair = json.loads(Path('/root/m01-amd64/release-pairs.json').read_text())[pair_name]
if span == 'failures' and Path('/root/m01-amd64/store').read_text().strip() == 'containerd':
    sys.path.insert(0, '/root/m05-amd64')
    from plan_failure import diagnose as diagnose_m05_pull_plan_failure
if span == 'restart':
    sys.path.insert(0, '/root/m10-amd64')
    from authorization import ensure_recent as ensure_m10_authorization
    from plan_failure import diagnose as diagnose_m10_plan_failure
if span in {'stale', 'origin', 'realtime'}:
    sys.path.insert(0, '/root/m13-amd64')
    from plan_failure import diagnose as diagnose_m13_plan_failure
if span == 'm14':
    # The M14 guest stages the same guarded classifier beside this client.
    from plan_failure import diagnose as diagnose_m14_plan_failure
if span == 'duplicate':
    sys.path.insert(0, '/root/m07-amd64')
    from authorization import ensure_recent as ensure_m07_authorization
if span == 'm15' and Path('/root/m01-amd64/store').read_text().strip() == 'containerd':
    sys.path.insert(0, '/root/m15-amd64')
    from plan_failure import diagnose as diagnose_m15_plan_failure
    from plan_failure import diagnose_old as diagnose_m15_old_plan_failure


class Fields(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tokens = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "input" and attrs.get("name") == "_token":
            self.tokens["setup"] = attrs.get("value")
        if tag == "meta" and attrs.get("name") == "csrf-token":
            self.tokens["csrf"] = attrs.get("content")


parser = argparse.ArgumentParser()
parser.add_argument("action", choices=("setup", "plan", "metadata", "start", "status"))
parser.add_argument("--base", required=True)
parser.add_argument("--work", required=True)
args = parser.parse_args()
os.umask(0o077)
base = args.base.rstrip("/")
assert base.startswith("https://") and base.endswith(":8443")
work = Path(args.work)
work.mkdir(mode=0o700, parents=True, exist_ok=True)
assert work.stat().st_mode & 0o077 == 0
cookies = http.cookiejar.MozillaCookieJar(str(work / "cookies.txt"))
if (work / "cookies.txt").exists():
    cookies.load(ignore_discard=True, ignore_expires=True)
context = ssl.create_default_context()
opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(cookies), HTTPSHandler(context=context))


def save(name, data):
    path = work / name
    if path.exists():
        raise RuntimeError("Refusing to overwrite " + name)
    path.write_text(json.dumps(data, sort_keys=True) if not isinstance(data, str) else data)
    path.chmod(0o600)


def call(path, body=None, csrf=None, form=False):
    headers = {"Accept": "text/html" if form else "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded" if form else "application/json"
        body = urlencode(body).encode() if form else json.dumps(body).encode()
    if csrf:
        headers["X-CSRF-TOKEN"] = csrf
    request = Request(base + path, data=body, headers=headers)
    try:
        with opener.open(request, timeout=20) as response:
            result = response.status, response.read().decode()
    except HTTPError as error:
        raw = error.read()
        try:
            details = json.loads(raw)
            reason = details.get("reason") if isinstance(details, dict) else None
            error.refusal_reason = reason
            print(path, error.code, reason, flush=True)
        except (TypeError, ValueError):
            reason = None
            print(path, error.code, flush=True)
        if args.action in {"plan", "metadata", "start"}:
            path_name = {
                "/operator/updates/console": "console",
                "/operator/updates/reauthenticate": "reauthenticate",
                "/operator/updates": "capabilities",
                "/operator/updates/plan": "submit",
            }.get(path)
            if path_name is None and re.fullmatch(
                    r"/operator/updates/[0-9a-f-]{36}/review", path):
                path_name = "review"
            if args.action == "start" and path_name is None and re.fullmatch(
                    r"/operator/updates/[0-9a-f-]{36}/start", path):
                path_name = "submit"
            if path_name is None and path.startswith("/operator/updates/status?"):
                path_name = "status"
            if path_name is not None:
                status = str(error.code) if error.code in {
                    400, 401, 403, 404, 409, 419, 422, 429, 500, 502, 503, 504
                } else "other"
                reason = reason if isinstance(reason, str) and reason in {
                    "installation_ineligible", "managed_update_busy",
                    "metadata_rate_limited", "metadata_unavailable",
                    "operation_already_active", "reauthentication_required",
                    "plan_not_ready", "stale_plan", "identity_unverified",
                    "configuration_changed", "execution_not_available",
                } else "other"
                marker = "M01_START_HTTP" if args.action == "start" else "M01_PLAN_HTTP"
                print(f"{marker} {path_name}/{status}/{reason}", flush=True)
        raise
    cookies.save(ignore_discard=True, ignore_expires=True)
    (work / "cookies.txt").chmod(0o600)
    return result


def csrf():
    _, html = call("/operator/updates/console", form=True)
    fields = Fields()
    fields.feed(html)
    return fields.tokens["csrf"]


def reauthenticate(token):
    def confirm():
        password = (work / "password.txt").read_text()
        _, raw = call("/operator/updates/reauthenticate", {"current_password": password}, token)
        response = json.loads(raw)
        assert response["reauthenticated"] is True
        return response['expires_at']

    if span == 'duplicate':
        ensure_m07_authorization(work / 'm07-authorization.json', confirm)
    else:
        confirm()


def authorize_m10(token):
    def confirm():
        password = (work / 'password.txt').read_text()
        _, raw = call('/operator/updates/reauthenticate', {'current_password': password}, token)
        response = json.loads(raw)
        assert response['reauthenticated'] is True
        return response['expires_at']

    ensure_m10_authorization(work / 'm10-authorization.json', confirm)


def snapshot():
    operation_id = (work / "operation-id.txt").read_text()
    _, raw = call("/operator/updates/status?" + urlencode({"operation_id": operation_id}))
    operation = json.loads(raw)["snapshot"]["operation"]
    return operation


def emit_plan_state(operation):
    """Expose only fixed status codes from the private operator log."""
    phase = operation.get("phase")
    checkpoint = operation.get("checkpoint")
    error = operation.get("error")
    phase = phase if phase in {"accepted", "preparing", "blocked", "reconciliation_required"} else "unknown"
    checkpoint = checkpoint if checkpoint in {"accepted", "prepare_started", "plan_reported"} else "unknown"
    error = error if error in {"prepare_failed", "prepare_timeout", "prepare_unavailable",
                               "prepare_output_invalid", "prerequisites_unmet", "identity_unverified",
                               "no_update_required", "configuration_changed", "execution_not_available",
                               "reconciliation_required", "interrupted_prepare"} else "other"
    print(f"M01_PLAN_STATE {phase}/{checkpoint}/{error}", flush=True)


if args.action == "setup":
    assert not (work / "password.txt").exists()
    _, html = call("/setup", form=True)
    fields = Fields()
    fields.feed(html)
    password = secrets.token_urlsafe(30) + "aA1!"
    setup = {"_token": fields.tokens["setup"], "account_name": "Wayfindr M01 Patch Lab",
             "agent_name": "Lab Operator", "agent_email": "operator@example.test",
             "password": password, "password_confirmation": password, "site_name": "Patch Lab Site"}
    call("/setup", setup, form=True)
    save("password.txt", password)
    del password, setup
    print("Synthetic operator created; no update plan or Start submitted.")

elif args.action in {"plan", "metadata"}:
    print("M01_PLAN_STEP workdir", flush=True)
    assert (work / "password.txt").exists()
    assert not (work / "operation-id.txt").exists()
    print("M01_PLAN_STEP csrf", flush=True)
    token = csrf()
    print("M01_PLAN_STEP reauthenticate", flush=True)
    if span == 'restart':
        authorize_m10(token)
    else:
        reauthenticate(token)
    print("M01_PLAN_STEP capabilities", flush=True)
    _, raw = call("/operator/updates")
    capabilities = json.loads(raw)
    assert capabilities["managed_execution_available"], capabilities.get("reason")
    save("capabilities.json", capabilities)
    print("M01_PLAN_STEP submit", flush=True)
    _, raw = call("/operator/updates/plan", {"release_tag": pair['target_tag'], "request_id": str(uuid4())}, token)
    initial = json.loads(raw)["snapshot"]
    operation_id = initial["operation"]["operation_id"]
    save("operation-id.txt", operation_id)
    save("plan-initial.json", initial)
    print("M01_PLAN_STEP settle", flush=True)
    # Published preparation may spend more than two minutes resolving registry
    # metadata on a cold containerd guest. Keep polling the same operation.
    for _ in range(150):
        operation = snapshot()
        if operation["checkpoint"] == "plan_reported" or operation["phase"] in {"blocked", "reconciliation_required"}:
            break
        time.sleep(2)
    else:
        emit_plan_state(operation)
        raise RuntimeError("Plan did not settle")
    if args.action == 'metadata':
        assert span == 'failures'
        assert operation['phase'] == 'blocked' and operation['checkpoint'] == 'prepare_started'
        assert operation['error'] == 'prepare_failed' and operation['mutation_started'] is False
        assert operation['plan_id'] is None and operation['source'] is None and operation['target'] is None
        assert operation['operator']['start'] is None
        save('metadata-terminal.json', operation)
        print(json.dumps({'phase': operation['phase'], 'checkpoint': operation['checkpoint'],
                          'error': operation['error'], 'mutation_started': False}, sort_keys=True))
    elif span == 'identity':
        assert operation['phase'] == 'blocked' and operation['checkpoint'] == 'plan_reported'
        assert operation['error'] == 'identity_unverified' and operation['mutation_started'] is False
        assert operation['plan_id'] is not None and operation['operator']['start'] is None
        save('identity-plan-terminal.json', operation)
        refusals = {}
        for name, path, body in (
            ('review', '/operator/updates/' + operation_id + '/review', None),
            ('start', '/operator/updates/' + operation_id + '/start',
             {'request_id': str(uuid4()), 'plan_id': operation['plan_id']}),
        ):
            try:
                call(path, body, token if body else None)
            except HTTPError as error:
                assert error.code == 409 and getattr(error, 'refusal_reason', None) == 'plan_not_ready'
                refusals[name] = {'status': error.code, 'reason': error.refusal_reason}
            else:
                raise RuntimeError('Blocked identity unexpectedly admitted ' + name)
        final = snapshot()
        assert final['operation_id'] == operation_id and final['revision'] == operation['revision']
        assert final['phase'] == 'blocked' and final['mutation_started'] is False
        assert final['operator']['start'] is None
        receipt = {key: final[key] for key in
                   ('operation_id', 'phase', 'checkpoint', 'error', 'mutation_started', 'revision')}
        receipt['review_and_start_refused'] = refusals
        save('identity-refusal-receipt.json', receipt)
        print(json.dumps(receipt, sort_keys=True))
    else:
        if (operation["checkpoint"] != "plan_reported" or operation["phase"] != "blocked"
                or operation["error"] != "execution_not_available"):
            emit_plan_state(operation)
            if (span == 'failures' and args.action == 'plan'
                    and Path('/root/m01-amd64/store').read_text().strip() == 'containerd'
                    and work == Path('/var/tmp/wayfindr-m01-proof/operator-pull')):
                marker = diagnose_m05_pull_plan_failure(operation, pair['target_tag'], pair['source_index'])
                if marker is not None:
                    print(f"M05_PULL_PLAN_PROBE {marker}", flush=True)
            if span == 'restart' and work == Path('/var/tmp/wayfindr-m01-proof/operator/pre_migration'):
                marker = diagnose_m10_plan_failure(operation, pair['target_tag'], pair['source_amd64_config'])
                if marker is not None:
                    print(f"M01_PLAN_PROBE {marker}", flush=True)
            if (span == 'm15' and Path('/root/m01-amd64/store').read_text().strip() == 'containerd'
                    and work == Path('/var/tmp/wayfindr-m01-proof/operator')):
                marker = diagnose_m15_plan_failure(operation, pair['target_tag'], pair['source_index'])
                if marker is not None:
                    print(f"M01_PLAN_PROBE {marker}", flush=True)
            if (span == 'm15' and os.environ.get('WAYFINDR_M15_OLD_PLAN_DIAGNOSTIC') == '1'
                    and Path('/root/m01-amd64/store').read_text().strip() == 'containerd'
                    and work == Path('/var/tmp/wayfindr-m01-proof/operator-old')):
                marker = diagnose_m15_old_plan_failure(operation, pair['target_tag'], pair['source_index'])
                if marker is not None:
                    print(f"M01_OLD_PLAN_PROBE {marker}", flush=True)
            if (span in {'stale', 'origin', 'realtime'}
                    and work == Path('/var/tmp/wayfindr-m01-proof/operator')):
                marker = diagnose_m13_plan_failure(operation, pair['target_tag'], pair['source_amd64_config'])
                if marker is not None:
                    print(f"M01_PLAN_PROBE {marker}", flush=True)
            if span == 'm14' and work == Path('/var/tmp/wayfindr-m01-proof/operator'):
                store = Path('/root/m01-amd64/store').read_text().strip()
                image_key = 'source_index' if store == 'containerd' else 'source_amd64_config'
                marker = diagnose_m14_plan_failure(
                    operation, pair['target_tag'], pair[image_key], expected_store=store)
                if marker is not None:
                    print(f"M01_PLAN_PROBE {marker}", flush=True)
            raise RuntimeError("Plan settled in an unexpected state")
        print("M01_PLAN_STEP review", flush=True)
        _, raw = call("/operator/updates/" + operation_id + "/review")
        reviewed = json.loads(raw)
        review = reviewed["review"]
        assert reviewed["execution_available"] is True
        assert review["status"] == "update_available" and review["target"]["tag"] == pair['target_tag'] and review["source"]["recorded_version"] == pair['source_tag'].removeprefix('v')
        assert review["plan_id"] == operation["plan_id"] and len(review["plan_id"]) == 64
        assert review["release_requirements"]["migration_blocked"] is False
        save("review.json", reviewed)
        save("plan-id.txt", review["plan_id"])
        print(json.dumps({"operation_id": operation_id, "plan_id": review["plan_id"],
                          "phase": operation["phase"], "checkpoint": operation["checkpoint"],
                          "target_status": review["status"]}, sort_keys=True))

elif args.action == "start":
    operation_id = (work / "operation-id.txt").read_text()
    plan_id = (work / "plan-id.txt").read_text()
    assert not (work / "start-request-id.txt").exists()
    print("M01_START_STEP console", flush=True)
    token = csrf()
    print("M01_START_STEP reauthenticate", flush=True)
    if span == 'restart':
        authorize_m10(token)
    else:
        reauthenticate(token)
    print("M01_START_STEP review", flush=True)
    _, raw = call("/operator/updates/" + operation_id + "/review")
    review = json.loads(raw)["review"]
    assert json.loads(raw)["execution_available"] is True
    assert review["plan_id"] == plan_id and review["status"] == "update_available"
    assert review["release_requirements"]["migration_blocked"] is False
    request_id = str(uuid4())
    save("start-request-id.txt", request_id)  # Durable intent before one POST.
    print("M01_START_STEP submit", flush=True)
    _, raw = call("/operator/updates/" + operation_id + "/start",
                  {"request_id": request_id, "plan_id": plan_id}, token)
    print("M01_START_STEP settle", flush=True)
    save("start-response.json", json.loads(raw))
    snapshot_after_start = json.loads(raw)["snapshot"]
    operation = snapshot_after_start["operation"]
    assert operation["operation_id"] == operation_id and operation["plan_id"] == plan_id
    print(json.dumps({key: operation.get(key) for key in
                      ("operation_id", "phase", "checkpoint", "error", "mutation_started", "revision")}, sort_keys=True))

else:
    operation = snapshot()
    print(json.dumps({key: operation.get(key) for key in
                      ("operation_id", "phase", "checkpoint", "error", "mutation_started", "hold_owned", "revision")}, sort_keys=True))
