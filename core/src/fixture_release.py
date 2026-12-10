"""Admitted TEST_ONLY fixture distribution. No network or live adapter exists.

drbt journal and destination are separate SQLite stores. Entry counting commits
before destination deduplication. A claimed operation can never submit again.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
import time
from contextlib import contextmanager

NODE = '/usr/local/libexec/drbt-fixture-node'
CAPABILITY = 'drbt.distribution.fixture'
OPERATORS = {'fixture-submit': 'ACT', 'fixture-reconcile': 'OBSERVE', 'fixture-verify': 'VERIFY'}
PINNED = {}  # Supplied from CLI's already verified, captured bytes.


def encode(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')) + '\n').encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('DUPLICATE_KEY')
        result[key] = value
    return result


def bounded(path, limit=65536):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise ValueError('UNSAFE_INPUT')
        data = source.read(limit + 1)
    if len(data) > limit:
        raise ValueError('INPUT_TOO_LARGE')
    return data


def document(path):
    return json.loads(bounded(path), object_pairs_hook=unique)


def signed(root, path, role):
    raw = bounded(path)
    # Key selection is fixed by the operation, not by untrusted envelope data.
    envelope = json.loads(raw, object_pairs_hook=unique)
    if set(envelope) != {'payload', 'signature'}:
        raise ValueError('INVALID_ENVELOPE')
    trust = json.loads(PINNED['config/fixture-trust.json'])
    if role not in {'authority', 'approver'} or trust.get('profile') != 'TEST_ONLY':
        raise ValueError('INVALID_TRUST_ROLE')
    verified = subprocess.run(
        [NODE, '--input-type=module', '--eval', PINNED['core/src/verify_fixture_signature.mjs'].decode()],
        input=encode({'envelope': envelope, 'public_key': trust[role]}),
        capture_output=True, timeout=5,
        env={'PATH': '/usr/bin:/bin'})
    if verified.returncode != 0 or verified.stdout != b'VERIFIED\n':
        raise ValueError('INVALID_FIXTURE_SIGNATURE')
    return envelope['payload'], sha(raw)


def resolve(root, operation):
    mapping = json.loads(PINNED['config/fixture-map.json'])
    registry = json.loads(PINNED['config/fixture-registry.json'])
    operator = OPERATORS[operation]
    if (mapping.get('profile') != 'TEST_ONLY' or mapping.get('capability') != CAPABILITY
            or mapping.get('semantic_parent') != 'mdbo.l1.execution-behavior'
            or mapping.get('state') != 'DEFINED' or operator not in mapping.get('operators', [])):
        raise ValueError('CAPABILITY_NOT_ADMITTED')
    if (registry.get('profile') != 'TEST_ONLY' or registry.get('state') != 'REGISTERED'
            or not registry.get('validation_ref') or not registry.get('registration_ref')):
        raise ValueError('REALIZATION_NOT_REGISTERED')
    matches = [entry for entry in registry.get('entries', [])
               if entry.get('capability') == CAPABILITY and entry.get('operator') == operator
               and entry.get('state') == 'REGISTERED' and entry.get('scope') == 'DISPOSABLE_LOCAL_FIXTURE']
    if len(matches) != 1:
        raise ValueError('REALIZATION_NOT_UNIQUE')
    selected = matches[0]
    if selected.get('artifact_sha256') != sha(PINNED['core/src/fixture_release.py']):
        raise ValueError('REALIZATION_BYTES_CHANGED')
    return {'capability': CAPABILITY, 'operator': operator,
            'lineage': ['mdbo.l1.execution-behavior', CAPABILITY],
            'map_sha256': sha(PINNED['config/fixture-map.json']),
            'registry_sha256': sha(PINNED['config/fixture-registry.json']),
            'selected': selected, 'profile': 'TEST_ONLY'}


def authority(root, case, expected_revision=None):
    current, snapshot_digest = signed(root, case / 'authority.json', 'authority')
    instance = json.loads(PINNED['config/fixture-instance.json'])['instance_id']
    floor = json.loads(PINNED['config/fixture-authority-floor.json'])
    if (floor.get('profile') != 'TEST_ONLY' or floor.get('instance_id') != instance
            or type(floor.get('minimum_revision', {}).get(case.name)) is not int
            or type(current.get('revision')) is not int
            or current['revision'] < floor['minimum_revision'][case.name]):
        raise ValueError('AUTHORITY_BELOW_ADMITTED_FLOOR')
    head, _ = signed(root, root / 'trustee/current-head.json', 'authority')
    if (head.get('profile') != 'TEST_ONLY' or head.get('instance_id') != instance
            or head.get('expires_at_ms', 0) <= int(time.time() * 1000)
            or head.get('heads', {}).get(case.name) != {'revision': current.get('revision'),
                                                       'snapshot_sha256': snapshot_digest,
                                                       'active': True}):
        raise ValueError('CURRENT_AUTHORITY_HEAD_MISMATCH')
    if (set(current) != {'schema', 'profile', 'instance_id', 'case_id', 'revision', 'active', 'expires_at_ms'}
            or current['schema'] != 'drbt.fixture-authority/v1' or current['profile'] != 'TEST_ONLY'
            or current['instance_id'] != instance or current['case_id'] != case.name
            or type(current['revision']) is not int or current['revision'] < 1
            or current['active'] is not True or type(current['expires_at_ms']) is not int
            or current['expires_at_ms'] <= int(time.time() * 1000)
            or (expected_revision is not None and current['revision'] != expected_revision)):
        raise ValueError('CURRENT_AUTHORITY_NOT_ESTABLISHED')
    return current


def prepare(root, case, build_plan):
    request = document(case / 'request.json')
    artifact = Path(request.get('artifact', ''))
    if artifact != case / 'artifact.txt':
        raise ValueError('ARTIFACT_OUTSIDE_FIXTURE')
    # Reuse the unchanged R3 request/scope/byte checks and exact plan digest.
    captured_artifact = bounded(artifact, 64 * 1024 * 1024)
    plan = build_plan(request)
    instance = json.loads(PINNED['config/fixture-instance.json'])
    if plan['scope']['provider'] not in instance.get('provider_ids', []):
        raise ValueError('PROVIDER_NOT_IN_FIXTURE')
    if (len(captured_artifact) != plan['scope']['artifact_bytes']
            or sha(captured_artifact) != plan['scope']['artifact_sha256']):
        raise ValueError('CAPTURED_ARTIFACT_MISMATCH')
    if document(case / 'plan.json') != plan:
        raise ValueError('PLAN_CHANGED')
    current = authority(root, case)
    approval, approval_digest = signed(root, case / 'approval.json', 'approver')
    wanted = {'schema': 'drbt.fixture-approval/v1', 'profile': 'TEST_ONLY',
              'case_id': case.name, 'operation_id': request['operation_id'],
              'plan_sha256': plan['plan_sha256'], 'scope_sha256': sha(encode(plan['scope'])),
              'artifact_sha256': plan['scope']['artifact_sha256'],
              'authority_revision': current['revision']}
    if (set(approval) != set(wanted) | {'expires_at_ms'}
            or any(approval.get(k) != v for k, v in wanted.items())
            or type(approval['expires_at_ms']) is not int
            or approval['expires_at_ms'] <= int(time.time() * 1000)):
        raise ValueError('EXACT_APPROVAL_REQUIRED')
    binding = {'operation_id': request['operation_id'], 'scope': plan['scope'],
               'plan_sha256': plan['plan_sha256'], 'case_id': case.name,
               'approval_sha256': approval_digest,
               'authority_revision': current['revision']}
    return binding, captured_artifact


def current_authorization(root, case, binding):
    authority(root, case, binding['authority_revision'])
    approval, approval_digest = signed(root, case / 'approval.json', 'approver')
    if (approval_digest != binding['approval_sha256']
            or type(approval.get('expires_at_ms')) is not int
            or approval['expires_at_ms'] <= int(time.time() * 1000)):
        raise ValueError('APPROVAL_CHANGED_OR_EXPIRED')


def sqlite_path(path):
    parent = path.parent
    info = parent.lstat()
    if (parent.resolve() != parent or not stat.S_ISDIR(info.st_mode)
            or info.st_uid != os.getuid() or info.st_mode & 0o022):
        raise ValueError('UNSAFE_STORE_DIRECTORY')
    if os.path.lexists(path):
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or info.st_uid != os.getuid() or info.st_mode & 0o077):
            raise ValueError('UNSAFE_STORE')
    for suffix in ('-journal', '-wal', '-shm'):
        if os.path.lexists(str(path) + suffix):
            # Fail closed rather than repair an unowned/hot sidecar.
            raise ValueError('STORE_SIDECAR_PRESENT')


def establish_store(path):
    sqlite_path(path)
    try:
        fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        os.close(fd)
    except FileExistsError:
        pass
    sqlite_path(path)


@contextmanager
def database(path, readonly=False):
    if not readonly:
        establish_store(path)
    else:
        sqlite_path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    initial = os.fstat(fd)
    db = None
    try:
        if not stat.S_ISREG(initial.st_mode) or initial.st_nlink != 1:
            raise ValueError('UNSAFE_STORE')
        db = sqlite3.connect(path.as_uri() + ('?mode=ro' if readonly else '?mode=rw'),
                             uri=True, timeout=5, isolation_level=None)
        observed = path.lstat()
        if (observed.st_dev, observed.st_ino) != (initial.st_dev, initial.st_ino):
            raise ValueError('STORE_IDENTITY_CHANGED')
        yield db
    finally:
        if db is not None:
            db.close()
        observed = path.lstat()
        os.close(fd)
        if ((observed.st_dev, observed.st_ino) != (initial.st_dev, initial.st_ino)
                or not stat.S_ISREG(observed.st_mode) or observed.st_nlink != 1):
            raise ValueError('STORE_IDENTITY_CHANGED')


def journal_schema(db):
    db.execute('PRAGMA synchronous=FULL')
    db.execute('CREATE TABLE IF NOT EXISTS operations (op TEXT PRIMARY KEY, binding TEXT NOT NULL, state TEXT NOT NULL, receipt TEXT)')


def destination_submit(case, binding, artifact):
    """Actual adapter entry; its count is committed BEFORE the dedup query."""
    path = case / 'destination.sqlite'
    with database(path) as db:
        db.execute('PRAGMA synchronous=FULL')
        db.execute('CREATE TABLE IF NOT EXISTS entries (n INTEGER PRIMARY KEY, op TEXT NOT NULL, binding TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS effects (op TEXT PRIMARY KEY, binding TEXT NOT NULL, artifact BLOB NOT NULL, receipt TEXT NOT NULL)')
        raw = encode(binding).decode()
        db.execute('BEGIN IMMEDIATE')
        db.execute('INSERT INTO entries(op,binding) VALUES (?,?)', (binding['operation_id'], raw))
        db.execute('COMMIT')
        db.execute('BEGIN IMMEDIATE')
        prior = db.execute('SELECT binding,artifact,receipt FROM effects WHERE op=?', (binding['operation_id'],)).fetchone()
        if prior:
            if (prior[0] != raw or bytes(prior[1]) != artifact
                    or json.loads(prior[2]) != expected_receipt(binding, artifact)):
                raise ValueError('DESTINATION_CONFLICT')
            receipt = json.loads(prior[2])
        else:
            receipt = expected_receipt(binding, artifact)
            db.execute('INSERT INTO effects VALUES (?,?,?,?)',
                       (binding['operation_id'], raw, artifact, encode(receipt).decode()))
        db.execute('COMMIT')
    return receipt


def expected_receipt(binding, artifact):
    result = {'schema': 'drbt.fixture-acceptance/v1', 'profile': 'TEST_ONLY',
              'operation_id': binding['operation_id'], 'binding_sha256': sha(encode(binding)),
              'artifact_sha256': sha(artifact), 'artifact_bytes': len(artifact),
              'provider': binding['scope']['provider'], 'destination': binding['scope']['destination']}
    result['receipt_sha256'] = sha(encode(result))
    return result


def lookup(case, binding, artifact):
    fault = document(case / 'fault.json')
    if fault.get('lookup_unknown') is True:
        return {'status': 'UNKNOWN', 'receipt': None}
    path = case / 'destination.sqlite'
    sqlite_path(path)
    if not path.exists():
        return {'status': 'ABSENT', 'receipt': None}
    # Read-only URI; lookup never initializes/migrates/repairs the destination.
    with database(path, readonly=True) as db:
        row = db.execute('SELECT binding,artifact,receipt FROM effects WHERE op=?', (binding['operation_id'],)).fetchone()
        entries = db.execute('SELECT count(*) FROM entries WHERE op=?', (binding['operation_id'],)).fetchone()[0]
        effects = db.execute('SELECT count(*) FROM effects WHERE op=?', (binding['operation_id'],)).fetchone()[0]
    if row is None:
        return {'status': 'ABSENT', 'receipt': None, 'submit_calls': entries, 'committed_effects': effects}
    if row[0] != encode(binding).decode() or bytes(row[1]) != artifact:
        return {'status': 'CONFLICT', 'receipt': None, 'submit_calls': entries, 'committed_effects': effects}
    receipt = json.loads(row[2])
    if receipt != expected_receipt(binding, artifact):
        return {'status': 'CONFLICT', 'receipt': None, 'submit_calls': entries, 'committed_effects': effects}
    return {'status': 'ACCEPTED', 'receipt': receipt, 'submit_calls': entries, 'committed_effects': effects}


def execute(operation, root, case, build_plan):
    resolution = resolve(root, operation)
    binding, artifact = prepare(root, case, build_plan)
    op = binding['operation_id']
    raw = encode(binding).decode()
    if operation == 'fixture-submit':
        with database(case / 'journal.sqlite') as db:
            journal_schema(db)
            db.execute('BEGIN IMMEDIATE')
            old = db.execute('SELECT binding,state,receipt FROM operations WHERE op=?', (op,)).fetchone()
            if old:
                db.execute('ROLLBACK')
                if old[0] != raw:
                    raise ValueError('OPERATION_BINDING_CONFLICT')
                # Neither a committed claim nor uncertainty permits redispatch.
                return {'status': 'NO_REDISPATCH', 'state': old[1], 'resolution': resolution}
            db.execute('INSERT INTO operations VALUES (?,?,?,NULL)', (op, raw, 'CLAIMED'))
            db.execute('COMMIT')
            fault = document(case / 'fault.json')
            if fault.get('die_before_adapter') is True:
                os._exit(87)
            current_authorization(root, case, binding)
            receipt = destination_submit(case, binding, artifact)
            if fault.get('drop_ack_after_accept') is True:
                # Destination committed; no acknowledgment or journal update.
                os._exit(86)
            current_authorization(root, case, binding)
            db.execute('UPDATE operations SET state=?,receipt=? WHERE op=?', ('ACKED', encode(receipt).decode(), op))
            return {'status': 'ACKED', 'receipt': receipt, 'resolution': resolution}
    path = case / 'journal.sqlite'
    sqlite_path(path)
    if not path.exists():
        raise ValueError('NO_EXISTING_CLAIM')
    with database(path, readonly=True) as db:
        row = db.execute('SELECT binding,state,receipt FROM operations WHERE op=?', (op,)).fetchone()
    if not row or row[0] != raw:
        raise ValueError('OPERATION_BINDING_CONFLICT')
    observed = lookup(case, binding, artifact)
    current_authorization(root, case, binding)
    if operation == 'fixture-reconcile':
        # Destination stays read-only. Only drbt's own journal is advanced.
        state = 'ACKED' if observed['status'] == 'ACCEPTED' else 'UNKNOWN'
        with database(path) as db:
            if state == 'ACKED':
                db.execute('UPDATE operations SET state=?,receipt=? WHERE op=? AND binding=? AND state IN (?,?)',
                           ('ACKED', encode(observed['receipt']).decode(), op, raw, 'CLAIMED', 'UNKNOWN'))
            else:
                db.execute('UPDATE operations SET state=? WHERE op=? AND binding=? AND state=?',
                           ('UNKNOWN', op, raw, 'CLAIMED'))
            current = db.execute('SELECT state,receipt FROM operations WHERE op=?', (op,)).fetchone()
        return {**observed, 'state': current[0], 'journal_receipt': json.loads(current[1]) if current[1] else None,
                'resolution': resolution}
    if observed['status'] != 'ACCEPTED' or observed.get('submit_calls') != 1 or observed.get('committed_effects') != 1:
        raise ValueError('VERIFY_EXACT_ONE_SUBMIT_ONE_EFFECT_FAILED')
    if row[1] != 'ACKED' or json.loads(row[2] or 'null') != observed['receipt']:
        raise ValueError('JOURNAL_RECEIPT_NOT_RECONCILED')
    return {**observed, 'status': 'VERIFIED', 'resolution': resolution}


def run(argv, root, build_plan, captured_pins, fixture_root):
    global PINNED
    PINNED = captured_pins
    parser = argparse.ArgumentParser(prog='drbt release fixture')
    parser.add_argument('operation', choices=sorted(OPERATORS))
    parser.add_argument('--case', required=True)
    parser.add_argument('--fixture-root', required=True)
    args = parser.parse_args(argv)
    try:
        if not re.fullmatch(r'[a-z][a-z0-9-]{0,63}', args.case):
            raise ValueError('INVALID_CASE')
        if Path(args.fixture_root) != fixture_root:
            raise ValueError('FIXTURE_CONTEXT_ROOT_MISMATCH')
        case = fixture_root / 'runs' / args.case
        if case.is_symlink() or case.resolve(strict=True) != case or not case.is_dir():
            raise ValueError('UNSAFE_CASE')
        result = execute(args.operation, fixture_root, case, build_plan)
        result.update({'profile': 'TEST_ONLY', 'operation': args.operation, 'pid': os.getpid(),
                       'code_root': str(root), 'fixture_root': str(fixture_root),
                       'model_calls': 0, 'live_provider_calls': 0, 'publication': False})
        print(encode(result).decode(), end='')
        return 0
    except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError, KeyError, TypeError) as error:
        reason = str(error)
        if not re.fullmatch(r'[A-Z][A-Z_]+', reason):
            reason = 'FIXTURE_INPUT_OR_STORE_UNAVAILABLE'
        print(encode({'status': 'REFUSED', 'reason': reason, 'profile': 'TEST_ONLY',
                      'operation': args.operation, 'pid': os.getpid(), 'publication': False,
                      'model_calls': 0, 'live_provider_calls': 0}).decode(), end='')
        return 2
