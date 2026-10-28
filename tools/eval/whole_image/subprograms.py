"""Attribute stock global-function checks separately from the whole load."""
import re

SUCCESS = re.compile(r"^Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype", re.M)
START = re.compile(r'^Validating (.*?)\(\) func#(\d+)\.\.\.$', re.M)
LEGACY_NAMES = {}


def source_name(name):
    if name.startswith('__wk_btf_'):
        try: return bytes.fromhex(name.removeprefix('__wk_btf_')).decode()
        except (ValueError, UnicodeError): return None
    candidates = LEGACY_NAMES.get(name)
    return next(iter(candidates)) if candidates and len(candidates) == 1 else None if candidates else name


def configure_names(records):
    global LEGACY_NAMES
    names = {}
    for function, debug_name in records: names.setdefault(debug_name, set()).add(function)
    LEGACY_NAMES = names


def verdicts(raw, failed, failure_parser):
    results = {int(m[1]): dict(function=source_name(m[2]), raw_function=m[2], subprogram=int(m[1]), verdict='admitted')
               for m in SUCCESS.finditer(raw)}
    starts = list(START.finditer(raw))
    for number, start in enumerate(starts):
        name = source_name(start[1]); index = int(start[2])
        if index in results: continue
        end = starts[number + 1].start() if number + 1 < len(starts) else len(raw)
        record = dict(function=name, raw_function=start[1], subprogram=index, verdict='not_checked')
        # Stock stops at the first failing subprogram. Earlier checks with a
        # success marker remain valid even though BPF_PROG_LOAD returns failure.
        if failed and number == len(starts) - 1:
            message, instruction = failure_parser(raw[start.end():end])
            record.update(verdict='rejected', message=message, instruction=instruction)
            if message.startswith('no terminating verifier diagnostic'):
                record.update(message='', diagnostic_note=message)
        results[index] = record
    return list(results.values())


def own_verdict(row, raw, failure_parser, classifier):
    row['load_verification'] = row['verification']
    row['load_verifier_message'] = row.get('verifier_message', '')
    row['load_verifier_instruction'] = row.get('verifier_instruction')
    row['load_verifier_class'] = row.get('verifier_class')
    if row['load_verifier_message'].startswith('no terminating verifier diagnostic'):
        row['load_verifier_note'] = row['load_verifier_message']
        row['load_verifier_message'] = ''
    checks = verdicts(raw, row['rc'] != 0, failure_parser)
    # The loader keeps explicit successes across its same-ELF logging retries.
    # Preserve the final syscall failure and diagnostics independently.
    retained = {int(m[1]): dict(function=source_name(m[2]), raw_function=m[2],
                subprogram=int(m[1]), verdict='admitted', retained_log_retry=True)
                for line in row.get('retained_global_successes', ())
                for m in SUCCESS.finditer(line)}
    checks = [c for c in checks if c['subprogram'] not in retained] + list(retained.values())
    row['subprogram_verdicts'] = checks
    rejected = next((c for c in checks if c['verdict'] == 'rejected'), None)
    row['failed_subprogram'] = (rejected['function'] or rejected['raw_function']) if rejected else None
    own = next((c for c in checks if c['function'] == row['function']), None)
    row['own_body_verdict'] = own['verdict'] if own else 'not_checked'
    row['admitted'] = bool(own and own['verdict'] == 'admitted')
    if row['admitted']: row['global_root_verified'] = True
    if row['admitted']:
        row.update(verification='admitted', verifier_class=None, verifier_message='', verifier_instruction=None)
    elif own and own['verdict'] == 'rejected':
        row.update(verification='verifier_failure', verifier_class=classifier(own.get('diagnostic_note') or own['message']),
                   verifier_message=own['message'], verifier_instruction=own['instruction'])
        if own.get('diagnostic_note'): row['verifier_note'] = own['diagnostic_note']
    elif any(c['function'] is None for c in checks):
        row.update(verification='not_checked', verifier_class='btf_name_ambiguous',
                   verifier_message='', verifier_instruction=None,
                   verifier_note='source debug name does not distinguish the LLVM bodies')
    elif row['stock_verifier_attempted'] and row['rc'] != 0:
        # A callee or the measurement entry can fail before this global body
        # starts. This is an unmeasured body, never the caller's rejection.
        row.update(verification='not_checked', verifier_class='blocked_subprogram' if rejected else 'load_entry',
                   verifier_message=('not checked after '+row['failed_subprogram']+' rejected') if rejected
                   else row['load_verifier_message'], verifier_instruction=None)


def collect_evidence(rows):
    """Use independently checked globals, including checks in other loads."""
    by_name = {r['function']: r for r in rows}
    evidence = []
    # A body's first saved rejection and its evidence must describe the same
    # check. Compilation completes out of order; use stable load-id order.
    for load in sorted(rows, key=lambda row: row['id']):
        for check in load.get('subprogram_verdicts', ()):
            record = dict(check, load_id=load['id'])
            evidence.append(record)
            target = by_name.get(check['function'])
            if not target or not target.get('compiled', True): continue
            if check['verdict'] == 'admitted':
                target.update(admitted=True, own_body_verdict='admitted', global_root_verified=True,
                              verification='admitted', verifier_message='', verifier_class=None,
                              verifier_instruction=None)
                target.pop('verifier_note', None)
                if target.get('own_body_evidence', {}).get('verdict') != 'admitted':
                    target['own_body_evidence'] = record
                    if 'function_verifier_scope_options' in load:
                        from runtime_scopes import apply_function_scope, function_options
                        options = function_options(target, load['function_verifier_scope_options'])
                        incomplete = bool(load.get('scope_runtime_unmapped') or load.get('verifier_log_full'))
                        apply_function_scope(target, options, incomplete)
            elif check['verdict'] == 'rejected' and not target['admitted']:
                if 'own_body_evidence' in target: continue
                from run import classify
                target.update(own_body_verdict='rejected', verification='verifier_failure',
                              verifier_message=check['message'], verifier_instruction=check['instruction'],
                              verifier_class=classify(check.get('diagnostic_note') or check['message']))
                target.pop('verifier_note', None)
                if check.get('diagnostic_note'): target['verifier_note'] = check['diagnostic_note']
                target['own_body_evidence'] = record
    return evidence
