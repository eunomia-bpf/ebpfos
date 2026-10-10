#!/usr/bin/env python3
"""Compare published gradients with saved compiler/KVM records; no execution."""
import csv
import gzip
import json
from pathlib import Path
import re
import sys
import tarfile
from collections import defaultdict

from report import cause, compiler_cause, owner, history_archives
from retention import RawDirectory

ROOT = Path(__file__).resolve().parents[2]


def previous_value(previous, name, table=False):
    """Read the audit's baseline without unpacking externally compressed history."""
    previous = Path(previous)
    path = previous/name
    if path.exists():
        with gzip.open(path, 'rt') as stream:
            return [json.loads(line) for line in stream] if table else json.load(stream)
    for run_name, archive in history_archives(previous.parent):
        if run_name != previous.name: continue
        for member in archive:
            if member.name != name: continue
            with gzip.open(archive.extractfile(member), 'rt') as stream:
                return [json.loads(line) for line in stream] if table else json.load(stream)
        raise ValueError(f'{previous.name}: retained {name} missing')
    raise FileNotFoundError(path)


def load_records(path):
    """Decode each raw triplet once, including concatenated gzip members."""
    pending = defaultdict(dict)
    # gzip.GzipFile supports the cache writer's concatenated members;
    # tarfile's internal r|gz decoder does not. Stream the decoded tar.
    with gzip.open(path, 'rb') as stream, tarfile.open(fileobj=stream, mode='r|') as archive:
        for member in archive:
            if not member.isfile(): continue
            name = member.name.removeprefix('./')
            if '.' not in name: continue
            index, kind = name.rsplit('.', 1)
            if not index.isdigit() or kind not in {'json', 'verifier', 'libbpf'}: continue
            index = int(index)
            pending[index][kind] = archive.extractfile(member).read()
            if {'json', 'verifier', 'libbpf'} <= pending[index].keys():
                yield index, pending.pop(index)
        # Tar iteration can stop before gzip's footer. Retain the existing
        # full-stream integrity check, without a second decompression pass.
        while stream.read(1 << 20): pass
    yield from pending.items()


def audit(run):
    run = Path(run).resolve()

    def read(name):
        with gzip.open(run / name, 'rt') as stream:
            return json.load(stream)

    def rows(name):
        with gzip.open(run / name, 'rt') as stream:
            return [json.loads(line) for line in stream]

    summary = read('summary.json.gz')
    identity = read('identity.json.gz')
    original = rows('per-function.jsonl.gz')
    auxiliary = rows('auxiliary-functions.jsonl.gz')
    allrows = original + auxiliary
    if any(row.get('verdict_cached') for row in allrows):
        from cache import key, content
        cache_inputs = read('verdict-cache-inputs.json.gz')
        assert cache_inputs['image'] == identity['input']['image.bzImage']
        assert cache_inputs['btf'] == identity['input']['vmlinux.btf']
        assert cache_inputs['loader'] == identity['compiler']['loader']
        for row in allrows:
            if not row.get('verdict_cached'): continue
            object_hash = cache_inputs['objects'][str(row['id'])]
            obj = run/'load-objects'/f'{row["id"]}.o.gz'
            if obj.exists(): assert content(gzip.decompress(obj.read_bytes())) == object_hash
            assert row['verdict_cache_key'] == key(dict(object=object_hash,image=cache_inputs['image'],
                btf=cache_inputs['btf'],loader=cache_inputs['loader'],protocol=cache_inputs['protocol']))
    byname = {row['function']: row for row in allrows}
    byid = {row['id']: row for row in allrows}
    assert len(original) == 20965 == summary['denominator']
    assert len(byname) == len(allrows) == len(byid)
    assert sum(row['compiled'] for row in original) == summary['compiled']
    assert all(row['instructions'] > 0 for row in allrows if row['compiled'])
    assert all(row['compiled'] for row in allrows if row['admitted'])

    legacy = defaultdict(set)
    with gzip.open(run / 'function-debug-names.tsv.gz', 'rt') as stream:
        for line in stream:
            function, debug_name = line.rstrip('\n').split('\t')
            legacy[debug_name].add(function)

    def decode(name):
        if name.startswith('__wk_btf_'):
            return bytes.fromhex(name[9:]).decode()
        if name in legacy:
            return next(iter(legacy[name])) if len(legacy[name]) == 1 else None
        return name

    # Read the stock messages independently of the report's verdict join.
    safe_rx = re.compile(r"^Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype", re.M)
    start_rx = re.compile(r'^Validating (.*?)\(\) func#(\d+)\.\.\.$', re.M)
    own_rejections = defaultdict(list)
    for row in allrows:
        evidence = row.get('own_body_evidence', {})
        if evidence.get('verdict') == 'rejected':
            own_rejections[evidence['load_id']].append(row)
    safe, loadids = set(), set()
    archives = rejected = retained = 0
    incomplete_records = []
    for path in sorted((run / 'kvm').glob('*.tar.gz')):
        for index, log in load_records(path):
            if not {'json', 'verifier', 'libbpf'} <= log.keys():
                assert index in byid and b'Killed' in log.get('libbpf', b'')
                incomplete_records.append(dict(archive=path.name, load_id=index,
                    function=byid[index]['function'], present=sorted(log)))
                continue
            assert index not in loadids and index in byid
            loadids.add(index)
            measured = json.loads(log['json'])
            text = log['verifier'].decode(errors='replace')
            successes = {decode(match[2]) for match in safe_rx.finditer(text)} - {None}
            safe.update(successes)
            if measured['rc'] and successes:
                retained += 1
            starts = list(start_rx.finditer(text))
            for row in own_rejections[index]:
                evidence = row['own_body_evidence']
                assert starts and decode(starts[-1][1]) == row['function']
                assert int(starts[-1][2]) == evidence['subprogram']
                section = text[starts[-1].end():]
                message = row.get('verifier_message', '')
                if message:
                    assert message in section
                pc = row.get('verifier_instruction')
                if pc is not None:
                    assert re.search(r'^\s*' + str(pc) + r': \([0-9a-f]+\)', section, re.M)
                rejected += 1
        archives += 1
        if archives % 25 == 0:
            print('KVM audit archives', archives, flush=True)
    compiled = {row['function'] for row in allrows if row['compiled']}
    admitted = {row['function'] for row in allrows if row['admitted']}
    assert all(row['load_id'] in loadids for row in incomplete_records), 'missing completed retries'
    assert loadids == {row['id'] for row in allrows if 'rc' in row}, 'missing complete raw load records'
    assert safe & compiled == admitted, 'own-body verdicts differ from named stock successes'
    assert rejected == sum(row.get('own_body_evidence', {}).get('verdict') == 'rejected' for row in allrows)

    with gzip.open(run / 'functions.tsv.gz', 'rt') as stream:
        graph = {row['function']: row for row in csv.DictReader(stream, delimiter='\t')}
    complete = set(admitted)
    rounds = 0
    while True:
        following = {name for name in complete if name in graph and not int(graph[name]['indirect'])
            and all(callee in complete for callee in graph[name]['callees'].split(',') if callee)}
        rounds += 1
        if following == complete:
            break
        complete = following
    assert sum(row['function'] in complete for row in original) == summary['closure_complete']
    assert all(row['closure_complete'] == (row['function'] in complete) for row in original)

    clusters = summary['clusters']
    assert clusters == sorted(clusters, key=lambda cluster: (-cluster['functions'], cluster['cause']))
    assert sum(cluster['functions'] for cluster in clusters) == 20965 - summary['admitted']
    compiler_failures = 0
    with RawDirectory(run / 'compile') as raw:
        for row in allrows:
            if row['compiled']:
                continue
            data = raw.read(f"{row['id']}/{row['compiler_stage']}.gz")
            assert data is not None
            text = gzip.decompress(data).decode(errors='replace').split('\n', 1)[-1]
            normalized, diagnostic = compiler_cause(row, text)
            assert normalized == row['compiler_cause'] and diagnostic == row['compiler_diagnostic']
            compiler_failures += 1
    partition = defaultdict(list)
    for row in original:
        if not row['admitted']:
            partition[cause(row)].append(row)
    for cluster in clusters:
        members = partition[cluster['cause']]
        assert len(members) == cluster['functions']
        assert cluster['examples'] == sorted(row['function'] for row in members)[:3]
        assert sum(row['functions'] for row in cluster['idiom_breakdown']) == len(members)
        assert sum(row['functions'] for row in cluster['diagnostic_breakdown']) == len(members)
        if cluster['cause'] != 'dependency not compiled':
            assert cluster['owner'] == owner(cluster['cause'], [])

    blocked, bound = defaultdict(set), defaultdict(set)
    for row in allrows:
        if not row['compiled'] or row['admitted']:
            continue
        for name in row.get('blocking_dependencies', []):
            assert name not in byname or not byname[name]['compiled']
            blocked[name].add(row['function'])
        if row.get('dependency_status') == 'dependency binding unresolved':
            for name in row['unresolved_compiled_callees']:
                assert byname[name]['compiled']
                bound[name].add(row['function'])
    for key, groups in [('blocking_callees', blocked), ('unresolved_compiled_bindings', bound)]:
        ranked = sorted(groups, key=lambda name: (-len(groups[name]), name))
        assert [row['callee'] for row in summary[key]] == ranked
        for row in summary[key]:
            assert row['functions'] == len(groups[row['callee']])
            assert row['examples'] == sorted(groups[row['callee']])[:3]
    comparison = {key: identity['input'][key] for key in ('linked-ir.bc', 'vmlinux.btf', 'image.bzImage')}
    assert summary['comparison_inputs'] == comparison

    delta_evidence = None
    if 'previous' in summary:
        previous = ROOT / summary['previous']

        old_identity = previous_value(previous, 'identity.json.gz')
        assert comparison == {key: old_identity['input'][key] for key in comparison}
        old_rows = previous_value(previous, 'per-function.jsonl.gz', True)
        delta_evidence = dict(previous=summary['previous'], gradients={})
        for metric in ['compiled', 'admitted', 'closure_complete']:
            before = {row['function'] for row in old_rows if row[metric]}
            after = {row['function'] for row in original if row[metric]}
            assert len(after) - len(before) == summary['delta'][metric]
            delta_evidence['gradients'][metric] = dict(net=len(after) - len(before),
                gained=sorted(after - before), lost=sorted(before - after))
        with gzip.open(run / 'function-delta.json.gz', 'wt') as stream:
            json.dump(delta_evidence, stream, indent=2)
    else:
        assert 'delta' not in summary
    result = dict(original=len(original), auxiliary=len(auxiliary), compiled=summary['compiled'],
        own_body_admitted=summary['admitted'], closure_complete=summary['closure_complete'],
        kvm_archives=archives, kvm_loads=len(loadids), failed_body_evidence=rejected,
        compiler_failures_matching_raw_logs=compiler_failures,
        failed_loads_retaining_global_success=retained, closure_fixed_point_rounds=rounds,
        cluster_partition_and_rank=True, blocking_callee_rank=True, compiled_binding_rank=True,
        comparison_inputs=comparison, first_image_baseline=('previous' not in summary))
    result['cached_load_records'] = sum(bool(row.get('verdict_cached')) for row in allrows)
    if incomplete_records:
        result['incomplete_records_with_completed_retries'] = incomplete_records
    if delta_evidence:
        result['delta'] = {key: dict(net=value['net'], gained=len(value['gained']), lost=len(value['lost']))
            for key, value in delta_evidence['gradients'].items()}
    with gzip.open(run / 'whole-run-audit.json.gz', 'wt') as stream:
        json.dump(result, stream, indent=2)
    return result


if __name__ == '__main__':
    print(json.dumps(audit(sys.argv[1]), indent=2))
