#!/usr/bin/env python3
"""Extract an audited open-boundary cohort without launching compilation or KVM."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
from busybox_coverage import measure, trace_names
from publication import digest, published, submit
from scheduler_kinds import KINDS, kind as scheduler_kind
from report import (cause as body_cause, enrich_compiler_failures, owner as cause_owner,
                    page_clusters, refresh_failure_diagnostics)


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def refresh_status_page(text):
    # A long-running compiler observer may have imported this renderer before
    # newer RT evidence landed. Admission work must not restore an old caption.
    import importlib
    import hub_board
    return importlib.reload(hub_board).preserve(text)


def refresh_reporter():
    """A waiting observer can outlive diagnostic/owner classifier repairs."""
    import importlib
    import report
    current = importlib.reload(report)
    global body_cause, enrich_compiler_failures, cause_owner
    global page_clusters, refresh_failure_diagnostics
    body_cause = current.cause
    enrich_compiler_failures = current.enrich_compiler_failures
    cause_owner = current.owner
    page_clusters = current.page_clusters
    refresh_failure_diagnostics = current.refresh_failure_diagnostics


def table(path, fields, rows):
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    if path.stat().st_size > 1_000_000:
        raise ValueError('extract exceeds 1 MB: ' + str(path))


def complete_cause_counts(counts):
    """Share the page's required categories without truncating the CSV."""
    rows = [dict(cause=cause, functions=count, owner='')
            for cause, count in counts.items()]
    return sorted(page_clusters(rows, max_rows=len(rows) + 3),
                  key=lambda row: (-row['functions'], row['cause']))


def refresh_verifier_causes(raw, rows):
    """Read actual named checks; changing a parser must preserve admission."""
    before = {r['function']: tuple(r.get(k) for k in
              ('compiled', 'admitted', 'closure_complete')) for r in rows}
    # Metadata-only dependencies have no compile attempt or object. The
    # full-run refresher's failed-compilation default does not apply to them.
    refresh_failure_diagnostics(raw, [r for r in rows if r.get('compilation_attempted', True)])
    after = {r['function']: tuple(r.get(k) for k in
             ('compiled', 'admitted', 'closure_complete')) for r in rows}
    if before != after:
        raise ValueError('diagnostic refresh changed measured admission flags')


def refresh_root_causes(rows, graph, roots):
    """Use actual missing transitive bodies without replacing load evidence."""
    from report import dependency_rank
    dependency_rank(rows, graph, {r['function'] for r in roots})
    by_name = {r['function']: r for r in rows}
    for root in roots:
        if not root['admitted']:
            root['normalized_cause'] = body_cause(by_name[root['function']])
            root['owner'] = cause_owner(root['normalized_cause'], [])


def physical_object_readback(raw, rows):
    """Read the actual ELF/protocol inputs before generated objects retire."""
    from cache import content, key
    from verdict_protocol import VerdictProtocols
    inputs = read(raw / 'verdict-cache-inputs.json.gz')
    protocols = VerdictProtocols(raw, inputs['protocol'])
    by_id = {int(row['id']): row for row in rows}
    if not (raw / 'load-objects').exists():
        # Republishing a retired result reads the physical readback captured
        # before deletion, including the preceding manually audited format.
        saved = read(raw / 'physical-object-audit.json.gz')
        records = saved.get('objects', saved.get('checked', []))
        names = {row['function']: index for index, row in by_id.items()}
        checked = []
        for record in records:
            index = int(record.get('id', names[record['function']]))
            name = str(index)
            protocol = inputs.get('object_protocols', {}).get(name, inputs['protocol'])
            receipt = key(dict(object=inputs['objects'][name], image=inputs['image'],
                               btf=inputs['btf'], loader=inputs['loader'], protocol=protocol))
            if (record['object_sha256'] != inputs['objects'][name]
                    or record.get('protocol_sha256', key(protocol)) != key(protocol)
                    or record['verdict_cache_key'] != receipt
                    or by_id[index]['verdict_cache_key'] != receipt):
                raise ValueError('retained physical readback differs from verdict inputs: ' + name)
            checked.append(dict(id=index, function=record['function'],
                object_sha256=record['object_sha256'], protocol_sha256=key(protocol),
                verdict_cache_key=receipt,
                verdict_cached=bool(record.get('verdict_cached', record.get('cached')))))
        if {str(row['id']) for row in checked} != set(inputs['objects']):
            raise ValueError('retained physical readback has missing or duplicate objects')
        return checked
    checked = []
    for name, expected in sorted(inputs['objects'].items(), key=lambda item: int(item[0])):
        row = by_id[int(name)]
        obj = gzip.decompress((raw / 'load-objects' / (name + '.o.gz')).read_bytes())
        actual = content(obj)
        if actual != expected:
            raise ValueError('physical load object differs from recorded verdict input: ' + name)
        protocol = protocols.for_object(obj, int(name))
        if protocol != inputs.get('object_protocols', {}).get(name, inputs['protocol']):
            raise ValueError('physical load object authority protocol differs: ' + name)
        receipt = key(dict(object=actual, image=inputs['image'], btf=inputs['btf'],
                           loader=inputs['loader'], protocol=protocol))
        if receipt != row['verdict_cache_key']:
            raise ValueError('physical load object verdict key differs: ' + name)
        checked.append(dict(id=int(name), function=row['function'], object_sha256=actual,
                            protocol_sha256=key(protocol), verdict_cache_key=receipt,
                            verdict_cached=bool(row.get('verdict_cached'))))
    return checked


def queue_guest_refresh(raw):
    """Called after the audited scoped evidence is pushed and retired."""
    identity = read(raw / 'identity.json.gz')
    folder = ROOT / '.build/wk-whole-kernel/guest-refresh-inputs' / raw.name
    folder.mkdir(parents=True, exist_ok=True)
    preparation = folder / 'native-preparation.def'
    preparation.write_bytes(gzip.decompress((raw / 'preparation-native.def.gz').read_bytes()))
    request = dict(kernel_build=identity['kernel_build'], native_set=identity['native_set'],
                   native_preparation_set=str(preparation),
                   native_boundary_data=str(raw / 'candidate-definition.json.gz'),
                   native_support=str(raw), image_sha256=identity['input']['image.bzImage'],
                   btf_sha256=identity['input']['vmlinux.btf'])
    marker = ROOT / '.build/wk-whole-kernel/guest-refresh.json'
    temporary = marker.with_suffix('.tmp')
    temporary.write_text(json.dumps(request, sort_keys=True))
    temporary.replace(marker)
    (raw / 'whole-image-refresh-request.json.gz').write_bytes(
        gzip.compress(json.dumps(request, sort_keys=True).encode(), mtime=0))
    print('queued matching native boundary for the completed whole-image boundary', flush=True)
    return request


def retire_intermediates(raw, evidence, build=None, wait=False, refresh_guest=False,
                         analysis_dir=None):
    """Retire generated units only after this audited result is pushed."""
    if not all((raw / name).is_file() for name in
               ('result.json.gz', 'audit.json.gz', 'per-function.jsonl.gz')):
        return False
    original_paths = set(evidence)
    while True:
        if analysis_dir is not None:
            # Completion audits may enrich the report while publication waits.
            # Require every original extract and every current report/table;
            # an unpublished enrichment must keep its source intermediates.
            paths = {p for p in (ROOT / analysis_dir).rglob('*')
                     if p.is_file() and p.suffix in {'.md', '.csv'}}
            paths.update(ROOT / name for name in original_paths)
            if not all(p.is_file() for p in paths):
                return False
            evidence = {str(p.relative_to(ROOT)): digest(p.read_bytes())
                        for p in sorted(paths)}
        if published(ROOT, evidence):
            break
        if not wait:
            return False
        time.sleep(30)
    candidates = [raw / name for name in ('objects', 'units', 'load-objects')]
    if build is not None and build.is_dir():
        # These tools and snapshots are rebuildable from the committed pin.
        # Preserve observer output before retiring the complete scoped tree.
        logs = raw / 'build-logs'
        logs.mkdir(exist_ok=True)
        for log in build.glob('*.log'):
            (logs / (log.name + '.gz')).write_bytes(
                gzip.compress(log.read_bytes(), mtime=0))
    if build is not None:
        candidates.append(build)
        candidates.append(ROOT/'.build/wk-whole-kernel'/(raw.name+'-controller.py'))
    removed = []
    for path in candidates:
        if path.is_symlink():
            # A cache backing directory is shared; remove only the local link.
            path.unlink()
            removed.append(str(path))
        elif path.is_dir():
            shutil.rmtree(path)
            removed.append(str(path))
        elif path.is_file():
            path.unlink()
            removed.append(str(path))
    previous_receipt = raw / 'intermediate-retirement.json.gz'
    previous_removed = read(previous_receipt).get('removed', []) if previous_receipt.exists() else []
    receipt = dict(removed=list(dict.fromkeys(previous_removed + removed)), pushed_evidence=evidence,
                   compiler_calls=0, kvm_calls=0)
    (raw / 'intermediate-retirement.json.gz').write_bytes(
        gzip.compress(json.dumps(receipt, sort_keys=True).encode(), mtime=0))
    if refresh_guest:
        queue_guest_refresh(raw)
    print('retired scoped generated units after analysis/CSV push: ' +
          str(len(removed)), flush=True)
    return True


def cohort_comparison(previous, current, details):
    before = {r['function']: r for r in previous}
    after = {r['function']: r for r in current}
    if len(before) != len(previous) or len(after) != len(current) or before.keys() != after.keys():
        raise ValueError('scoped comparison requires the same named roots')
    details = {r['function']: r for r in details}
    counts, changes = [], []
    for gradient, flag in [('compiled', 'compiled'), ('own_body_admitted', 'admitted'),
                           ('closure_complete', 'closure_complete')]:
        gained = sorted(n for n in before if not before[n][flag] and after[n][flag])
        lost = sorted(n for n in before if before[n][flag] and not after[n][flag])
        counts.append(dict(gradient=gradient, previous=sum(r[flag] for r in previous),
            current=sum(r[flag] for r in current), gained=len(gained), lost=len(lost),
            net=len(gained)-len(lost)))
        for movement, names in [('gained', gained), ('lost', lost)]:
            for name in names:
                detail = details[name]
                changes.append(dict(function=name, gradient=gradient, change=movement,
                    previous=before[name][flag], current=after[name][flag],
                    current_cause=detail['cause'], owner=detail['owner'],
                    current_closure_obligation=detail['closure_obligation']))
    return counts, changes


def uncompiled_blockers(blockers, by_name):
    """Separate failed compilation from missing named checks and source edges."""
    result = []
    for blocker in blockers:
        row = by_name.get(blocker['callee'])
        if row is None or row['compiled'] or row.get('native_entry'):
            continue
        cause = body_cause(row)
        result.append(dict(callee=blocker['callee'], functions=blocker['functions'],
                           cause=cause, owner=cause_owner(cause, []),
                           source_edge_state=blocker['state']))
    return sorted(result, key=lambda row: (-int(row['functions']), row['callee']))


def scheduler_admission_kinds(previous, current, members):
    """Split the actual scheduler intersection, keeping wrappers out of logic."""
    before = {r['function']: r for r in previous}
    after = {r['function']: r for r in current}
    groups = {kind: [] for kind in KINDS}
    for name in before.keys() & members:
        groups[scheduler_kind(name)].append(name)
    rows = []
    for kind, names in groups.items():
        row = dict(kind=kind, functions=len(names))
        for label in ('own_body', 'closure'):
            def admitted(record):
                return (record.get('own_body_verdict') == 'admitted' if label == 'own_body'
                        else bool(record.get('closure_complete')))
            row[label+'_gains'] = sum(not admitted(before[n]) and admitted(after[n]) for n in names)
            row[label+'_losses'] = sum(admitted(before[n]) and not admitted(after[n]) for n in names)
        row['new_real_entry_credit'] = 0
        rows.append(row)
    return rows


def root_compile_rows(raw, names):
    """Capture the first fully joined root table; never read partial gzip output."""
    snapshot = raw / 'root-compile-checkpoint.json.gz'
    if snapshot.exists():
        roots = read(snapshot)['roots']
        if len(roots) != len(names) or {row['function'] for row in roots} != names:
            raise ValueError('root compile snapshot differs from the named cohort')
        return roots
    path = raw / 'per-function.jsonl.gz'
    if not path.exists():
        return None
    try:
        with gzip.open(path, 'rt') as stream:
            rows = [json.loads(line) for line in stream]
    except (OSError, EOFError, json.JSONDecodeError):
        return None
    roots = [row for row in rows if row['function'] in names]
    if {row['function'] for row in roots} != names:
        return None
    if len(roots) != len(names):
        raise ValueError('root compile table contains duplicate functions')
    payload = dict(roots=roots, denominator=len(names),
                   compiled=sum(bool(row['compiled']) for row in roots),
                   compiler_calls=0, kvm_calls=0)
    temporary = snapshot.with_suffix('.tmp')
    temporary.write_bytes(gzip.compress(json.dumps(payload, sort_keys=True).encode(), mtime=0))
    temporary.replace(snapshot)
    return roots


def publish_root_compile(raw, output, previous=None, publish_git=False, update_status=True):
    names = trace_names(ROOT / 'experiments/m2-busybox-set/canonical-executed.tsv')
    roots = root_compile_rows(raw, names)
    if roots is None:
        return False
    enrich_compiler_failures(raw, roots)
    before = None if previous is None else {r['function']: r for r in read(previous / 'result.json.gz')['root_rows']}
    if before is not None and before.keys() != names:
        raise ValueError('root compile comparison requires the same named roots')
    data, causes, owners = [], {}, Counter()
    for row in sorted(roots, key=lambda r: r['function']):
        compiled = bool(row['compiled'])
        prior = None if before is None else bool(before[row['function']]['compiled'])
        movement = '' if prior is None else 'unchanged' if prior == compiled else 'gained' if compiled else 'lost'
        cause = '' if compiled else body_cause(row)
        owner = '' if compiled else cause_owner(cause, [])
        if not compiled:
            causes.setdefault(cause, Counter())[owner] += 1
            owners[owner] += 1
        data.append(dict(function=row['function'], compiled=compiled, previous_compiled=prior,
                         change=movement, cause=cause, owner=owner,
                         diagnostic=row.get('compiler_diagnostic', row.get('compiler_message', '')) if not compiled else ''))
    counts = dict(denominator=len(names), compiled=sum(r['compiled'] for r in data),
                  previous_compiled=None if before is None else sum(bool(r['compiled']) for r in before.values()),
                  gained=sum(r['change'] == 'gained' for r in data), lost=sum(r['change'] == 'lost' for r in data),
                  own_body_admission='pending', closure_complete='pending', compiler_calls=0, kvm_calls=0)
    output.mkdir(parents=True, exist_ok=True)
    fields = ['function', 'compiled', 'previous_compiled', 'change', 'cause', 'owner', 'diagnostic']
    table(output / 'functions.csv', fields, data)
    table(output / 'losses.csv', fields, [r for r in data if r['change'] == 'lost'])
    table(output / 'counts.csv', ['metric', 'value'], [dict(metric=k, value=v) for k, v in counts.items()])
    cause_rows = []
    for row in complete_cause_counts({c: sum(group.values()) for c, group in causes.items()}):
        group = causes.get(row['cause'], Counter())
        dependency = row['cause'] == 'dependency not compiled'
        cause_rows.append(dict(cause=row['cause'], functions='pending' if dependency else row['functions'],
            scope='load/closure not measured' if dependency else 'compiler first stop',
            **{o: '' if dependency else group[o] for o in ('SC', 'V', 'P', 'U')},
            other='' if dependency else sum(n for o, n in group.items() if o not in ('SC', 'V', 'P', 'U'))))
    table(output / 'root-causes.csv', ['cause', 'functions', 'scope', 'SC', 'V', 'P', 'U', 'other'], cause_rows)
    table(output / 'root-owners.csv', ['owner', 'functions'],
          [dict(owner=o, functions=n) for o, n in owners.most_common()])
    identity = read(raw / 'identity.json.gz')
    image = identity['input'].get('image.bzImage', identity['input'].get('image'))
    comparison = '' if before is None else (f" Against {counts['previous_compiled']} preceding compilations: "
                                            f"{counts['gained']} gains/{counts['lost']} losses.")
    owner_text = '; '.join(f'{o} {n}' for o, n in owners.most_common())
    raw_name = str(raw.relative_to(ROOT))
    (output / 'analysis.md').write_text(f'''# BusyBox root compilation checkpoint

**{counts['compiled']}/{len(names)} roots compiled.**{comparison} Own-body admission and closure remain **pending**. This is joined host compilation feedback, with no new compiler or KVM calls for the extract. Default unchecked admission flags in this checkpoint are not admission losses.

[Every root](functions.csv), [compile losses](losses.csv), [counts](counts.csv), [cause-ranked groups](root-causes.csv) and [owner totals](root-owners.csv) read `{raw_name}/root-compile-checkpoint.json.gz` and the actual compiler diagnostics under `compile/`. The snapshot is captured only after the entire compressed root table can be read and all {len(names)} canonical names have joined. Dependency-not-compiled load/closure counts are pending, not zero. Additional real callee compilation and verification continue; no placeholder bodies satisfy dependencies. Uncompiled owners: {owner_text}.

Compiler `{identity['git']}`, matching image `{image}`. The preceding cohort is `{previous.name if previous else 'uncompared'}`. Recorded identities determine which compiler, image and boundary inputs changed; this pair alone does not isolate one compiler rule. Normalized cause alone determines rank; owners are a breakdown. Full verifier and closure results will supersede this partial phase.
''')
    selected = [str((output / name).relative_to(ROOT)) for name in
                ('analysis.md', 'functions.csv', 'losses.csv', 'counts.csv', 'root-causes.csv', 'root-owners.csv')]
    if update_status:
        status = ROOT / 'experiments/wk-whole-kernel/STATUS.md'
        lines = status.read_text().splitlines()
        for index, line in enumerate(lines):
            if line.startswith(('Pending scoped BusyBox:', 'Active BusyBox ')) and raw.name.split('-')[-1] in line:
                pending = line.split(' Root compilation:')[0].replace(
                    'compilation/own-body/closure pending', 'own-body/closure pending')
                lines[index] = (pending +
                    f" Root compilation: **{counts['compiled']}/{len(names)}**; {counts['gained']} gains/{counts['lost']} losses. "
                    f"[Compile worklist/CSVs](../../{output.relative_to(ROOT)}/analysis.md).")
                status.write_text(refresh_status_page('\n'.join(lines) + '\n'))
                selected.append(str(status.relative_to(ROOT)))
                break
    if publish_git:
        submit(ROOT, selected)
    print('joined root compilation checkpoint', counts['compiled'], 'gains', counts['gained'], 'losses', counts['lost'], flush=True)
    return True


def publish(raw, output, publish_git=False, build=None, wait_for_push=False, previous_scoped=None):
    refresh_reporter()
    result = read(raw / 'result.json.gz')
    audit = read(raw / 'audit.json.gz')
    identity = read(raw / 'identity.json.gz')
    roots = result['root_rows']
    names = trace_names(ROOT / 'experiments/m2-busybox-set/canonical-executed.tsv')
    if len(roots) != 1012 or {r['function'] for r in roots} != names:
        raise ValueError('joined roots differ from the canonical BusyBox trace')
    for field, flag in [('compiled', 'compiled'), ('admitted', 'admitted'),
                        ('closure_complete', 'closure_complete')]:
        if result[field] != sum(bool(r[flag]) for r in roots):
            raise ValueError('joined root count differs: ' + field)
    if audit['complete_triplets'] != result['ready'] or not audit['own_body_evidence_matches']:
        raise ValueError('scoped load audit is incomplete')
    with gzip.open(raw / 'per-function.jsonl.gz', 'rt') as stream:
        rows = [json.loads(line) for line in stream]
    physical = physical_object_readback(raw, rows)
    if len(physical) != audit['complete_triplets']:
        raise ValueError('physical object readback differs from audited load count')
    (raw / 'physical-object-audit.json.gz').write_bytes(gzip.compress(
        json.dumps(dict(objects=physical, compiler_calls=0, kvm_calls=0), sort_keys=True).encode(), mtime=0))
    # Re-read named diagnostics with the current reporting normalizer. This
    # changes clusters only; the frozen controller's KVM flags remain intact.
    enrich_compiler_failures(raw, [r for r in rows if r.get('compilation_attempted', True)])
    refresh_verifier_causes(raw, rows)
    graph = {r['function']: r for r in csv.DictReader(io.StringIO(
        gzip.decompress((raw / 'functions.tsv.gz').read_bytes()).decode()), delimiter='\t')}
    refresh_root_causes(rows, graph, roots)
    by_name = {r['function']: r for r in rows}
    coverage = measure(rows, graph, names)
    if coverage['closure_complete'] != result['closure_complete']:
        raise ValueError('retained root closure flags differ from the joined result')
    output.mkdir(parents=True, exist_ok=True)
    from admitted_sources import capture as capture_admitted_sources
    from module_readiness import table_parts
    runtime_records,runtime_summary=capture_admitted_sources(raw,rows)
    table_parts(output,'admitted-sources',runtime_records)
    table(output/'runtime-source-inputs.csv',['metric','value'],
          [dict(metric=k,value=v) for k,v in runtime_summary.items()])
    from terminal_authority import publish_counts as publish_terminal_authority
    terminal_authority_counts = publish_terminal_authority(raw, output)
    table(output / 'object-audit.csv',
          ['id', 'function', 'object_sha256', 'protocol_sha256', 'verdict_cache_key', 'verdict_cached'],
          physical)
    fields = ['function', 'compiled', 'own_body_admitted', 'closure_complete',
              'own_body_verdict', 'verification', 'cause', 'owner',
              'closure_obligation', 'closure_owner']
    root_data = []
    groups = Counter()
    owners = Counter()
    for row in sorted(roots, key=lambda r: r['function']):
        admitted, closed = row['admitted'], row['closure_complete']
        cause, owner = row['normalized_cause'] or '', row['owner']
        obligation, closure_owner = '', ''
        if admitted and not closed:
            if row.get('loaded_global_bodies_not_admitted'):
                obligation, closure_owner = 'loaded global bodies not admitted', 'P/U/V/SC (callees)'
            elif int(graph[row['function']]['indirect']):
                obligation, closure_owner = 'unresolved indirect source edge', 'SC'
            else:
                obligation, closure_owner = 'callee closure not complete', 'P/U/V/SC (callees)'
            groups['closure only', obligation, closure_owner] += 1
        elif not admitted:
            groups['own body', cause, owner] += 1
            owners[owner] += 1
        root_data.append(dict(function=row['function'], compiled=row['compiled'],
            own_body_admitted=admitted, closure_complete=closed,
            own_body_verdict=row['own_body_verdict'], verification=row['verification'],
            cause=cause, owner=owner, closure_obligation=obligation, closure_owner=closure_owner))
    table(output / 'functions.csv', fields, root_data)
    # Rank normalized causes alone before their owner breakdown.
    causes = Counter()
    for (scope, cause, owner), count in groups.items():
        causes[scope, cause] += count
    for row in complete_cause_counts({c: n for (s, c), n in causes.items() if s == 'own body'}):
        causes['own body', row['cause']] = row['functions']
    ranked = sorted(causes, key=lambda key: (-causes[key], key))
    table(output / 'causes.csv', ['scope', 'cause', 'functions'],
          [dict(scope=s, cause=c, functions=causes[s, c]) for s, c in ranked])
    table(output / 'owners.csv', ['scope', 'cause', 'owner', 'functions'],
          [dict(scope=s, cause=c, owner=o, functions=groups[s, c, o])
           for s, c in ranked for o in sorted(o for ss, cc, o in groups if (ss, cc) == (s, c))])
    blockers = coverage['blocking_callees']
    table(output / 'blocking-callees.csv', ['callee', 'functions', 'state', 'cause', 'owner'], blockers)
    uncompiled = uncompiled_blockers(blockers, by_name)
    table(output / 'uncompiled-callees.csv',
          ['callee', 'functions', 'cause', 'owner', 'source_edge_state'],
          uncompiled)
    counts = dict(roots=1012, compiled=result['compiled'], own_body_admitted=result['admitted'],
        closure_complete=result['closure_complete'], roots_without_own_body_admission=1012-result['admitted'],
        named_own_body_rejections=sum(r.get('own_body_verdict')=='rejected' for r in roots),
        own_body_unchecked=sum(r.get('own_body_verdict')=='not_checked' for r in roots),
        compiler_failures=sum(not r['compiled'] for r in roots),
        admitted_but_unclosed=result['admitted']-result['closure_complete'],
        target=810, target_gap=max(0, 810-result['closure_complete']),
        real_units=result['real_units'], inventory_only_dependencies=result['inventory_only_dependencies'],
        load_triplets=audit['complete_triplets'], exact_cache_receipts=audit['exact_receipts'])
    table(output / 'counts.csv', ['metric', 'value'],
          [dict(metric=k, value=v) for k, v in counts.items()])
    raw_name = str(raw.relative_to(ROOT))
    owner_text = '; '.join(f'{o} {n}' for o, n in sorted(owners.items(), key=lambda item: (-item[1], item[0])))
    own_clusters = [dict(cause=c, functions=causes[s, c], owner=cause_owner(c, []))
                    for s, c in ranked if s == 'own body']
    displayed = [('own body', row['cause'], row['functions'])
                 for row in page_clusters(own_clusters, max_rows=10)]
    displayed += [(s, c, causes[s, c]) for s, c in ranked if s == 'closure only']
    cause_text = '\n'.join(f'| {s} | {c.replace("|", "/").replace("assembly: ", "inline assembly: ", 1)} | {n} |'
                           for s, c, n in displayed)
    analysis = f'''# Scoped open BusyBox boundary

**{result['closure_complete']}/1,012 ({result['closure_complete']/1012:.2%}) admitted with closure**; {result['compiled']} compiled and {result['admitted']} own-body admitted. The 810-function target gap is {counts['target_gap']}. This is a KVM load/admission measurement; no entry, replacement workload or BusyBox execution was performed. The active whole-image boundary remains unchanged.

[Every root](functions.csv), [counts](counts.csv), [cause ranking](causes.csv), [cause/owner breakdown](owners.csv), [overlapping callee blockers](blocking-callees.csv) and [uncompiled callees](uncompiled-callees.csv) are extracted from `{raw_name}/result.json.gz`, `per-function.jsonl.gz`, `functions.tsv.gz` and `audit.json.gz`. Raw KVM triplets are compressed under `{raw_name}/kvm/`. Missing own-body admission by owner: {owner_text}. Own-body failures and admitted bodies with incomplete closures are counted separately; absence of a named check is not a verifier rejection. The uncompiled ranking preserves the body cause/owner separately from any source-edge obligation; compiled-but-unchecked bodies and unavailable bindings remain in the broader blocker table.

| Scope | Normalized cause | Functions |
|---|---|---:|
{cause_text}

Zero rows show required categories with no observed own-body failure; they add no failures to the complete cause CSV.

Each original trace root retained its body while calls into the provided native definition became kfunc imports; previously admitted support bodies stayed eBPF. Callees loaded as real compiled global bodies. Named successes in failed loads count for their own body, while any unchecked loaded body or open source edge blocks closure. {counts['inventory_only_dependencies']} metadata-only dependencies beyond failed bodies have no compile attempt or placeholder object. The {counts['load_triplets']} complete KVM triplets replay the named evidence; {counts['exact_cache_receipts']} retained receipts match their actual object-specific protocol.

[Physical object readback](object-audit.csv) recomputes all {len(physical)} loaded ELF hashes, authority protocols and receipt keys from the retained objects and field table before retirement. It reads `{raw_name}/physical-object-audit.json.gz` and adds no compilation, KVM call or admission credit.

The lowering/extraction compiler pin is `{identity['git']}`; the metadata-only inventory reader is `{identity['inventory_reader']['sha256']}`. Actual image `{result['image']}`, BTF `{result['btf']}`, and native definition `{identity['input']['native_set']}` are recorded in `{raw_name}/identity.json.gz`, along with individual compiler hashes. P9 caches reuse content-identical stages and verdicts. Guest configuration delta is `{identity['kernel_configuration_delta']}`; four CPUs, 4,096 MiB and verifier budgets are unchanged. Canonical IR/BTF/images were not copied. This scoped boundary and compiler differ from the last whole-image cohort; no single-rule causal delta is claimed.

After this analysis and all CSV extracts are pushed, the result publisher retires generated raw objects/units and, when supplied, the complete scoped build tree. Compiler tools and snapshots are rebuildable from the committed pin; observer logs are compressed under `build-logs/`. Compressed per-function tables, KVM triplets, compiler diagnostics and shared P9 blobs remain. `{raw_name}/intermediate-retirement.json.gz` records completed retirement; a queued publication retains all intermediates until exact pushed evidence is available. It then queues this matching image, preparation list, per-function boundary and real eBPF support for the sole whole-image watcher's completed full-run boundary. `whole-image-refresh-request.json.gz` records that request; the active full run's inputs remain fixed.
'''
    comparison_text = ''
    scheduler_split = []
    if previous_scoped is not None:
        previous = read(previous_scoped / 'result.json.gz')
        delta, changed = cohort_comparison(previous['root_rows'], roots, root_data)
        table(output / 'cohort-delta.csv', ['gradient', 'previous', 'current', 'gained', 'lost', 'net'], delta)
        table(output / 'cohort-changes.csv', ['function', 'gradient', 'change', 'previous', 'current',
            'current_cause', 'owner', 'current_closure_obligation'], changed)
        movement = '; '.join(f"{r['gradient']} {r['previous']}→{r['current']} "
            f"({r['gained']} gained/{r['lost']} lost, net {r['net']:+d})" for r in delta)
        previous_name = str(previous_scoped.relative_to(ROOT))
        analysis += (f'\n[Same-root comparison](cohort-delta.csv) and [every changed flag](cohort-changes.csv) '
            f'to `{previous_name}/result.json.gz`: {movement}. Recorded identities determine which compiler, '
            'image/BTF and native definition inputs changed; no isolated rule attribution. Comparison reads retained verdicts without new compiler or KVM calls.\n')
        from first_stop import write as write_first_stops, status_summary
        stop_counts, stop_classes = write_first_stops(raw, previous_scoped, output,
            names, body_cause, table)
        from regression_sources import capture as capture_regression_sources, FIELDS as regression_fields
        with (output/'first-stop-functions.csv').open() as stream:
            regressed = {r['function'] for r in csv.DictReader(stream) if r['movement']=='regressed'}
        regression_records, regression_inputs = capture_regression_sources(
            raw, previous_scoped, rows, previous['root_rows'], regressed)
        table(output/'regression-typed-inputs.csv', regression_fields, regression_records)
        table(output/'regression-typed-input-counts.csv', ['metric','value'],
              [dict(metric=k,value=v) for k,v in regression_inputs.items()])
        advanced = ', '.join(f"{r['previous_cause']}={r['functions']}" for r in stop_classes)
        analysis += ('\n[Every first stop](first-stop-functions.csv), [phase-advance classes](first-stop-classes.csv) '
            'and [transition totals](first-stop-counts.csv) compare all named roots, including instruction '
            'positions and failing subprogram attribution. Newly admitted: '
            f"{stop_counts.get('newly admitted', 0)}; advanced to a later check phase without admission: "
            f"{stop_counts.get('advanced phase', 0)} ({advanced}); earlier-phase/admission regressions: "
            f"{stop_counts.get('regressed', 0)}. Changed classes or instruction positions within a phase "
            'have unestablished direction because compiler/image inputs changed; a larger instruction '
            'number alone proves no progress. This diagnostic changes no admission flag.\n')
        comparison_text = ' Scoped cohort delta: ' + movement + '; differing inputs, no isolated attribution.'
        comparison_text += (' ' + status_summary(stop_counts, stop_classes) +
            f" [Classes/positions](../../{output.relative_to(ROOT)}/first-stop-classes.csv).")
        membership = ROOT/'experiments/wk-module-cut/large-members.csv'
        if membership.is_file():
            with membership.open() as stream:
                members = {r['function'] for r in csv.DictReader(stream) if r['module']=='kernel/sched'}
            scheduler_split = scheduler_admission_kinds(previous['root_rows'], roots, members)
            table(output/'scheduler-admission-kinds.csv', list(scheduler_split[0]), scheduler_split)
            split_text = '; '.join(f"{r['kind']} {r['own_body_gains']} gained/{r['own_body_losses']} lost"
                                   for r in scheduler_split)
            analysis += ('\n[Scheduler subset gains/losses](scheduler-admission-kinds.csv): '+split_text+
                '. Membership comes from the source module manifest; functions outside kernel/sched '
                'are excluded even if their names resemble wrappers. Closure changes remain separate, '
                'and admission adds no real-entry credit.\n')
            comparison_text += ' Scheduler subset: '+split_text+'.'
        import importlib.util
        spec = importlib.util.spec_from_file_location('wk_regression_followup',
            ROOT/'experiments/wk-module-cut/regression_followup.py')
        followup = importlib.util.module_from_spec(spec); spec.loader.exec_module(followup)
        regressions = followup.publish_busybox(output, raw.relative_to(ROOT))
        analysis += ('\n[All original145 regression names, commit evidence and current stops]'
                     '(busybox-145.md) remain separate from the full-cohort net delta.\n')
        analysis += (f"\n[Regression typed-input manifest](regression-typed-inputs.csv) retains "
            f"{regression_inputs['retained']}/{regression_inputs['selected']} actual current inputs, "
            f"with {regression_inputs['missing']} explicitly missing, before generated-unit retirement. "
            "The compressed `regression-typed-inputs.zip` is diagnostic/non-admitted; its typed-input "
            "stage follows the frozen producer, and no pre-lowering hash or previous source substitutes "
            "for missing current bytes. [Counts](regression-typed-input-counts.csv).\n")
    analysis += ('\nFinal admitted typed source inputs are retained in `admitted-sources.zip`; '
        '[availability counts](runtime-source-inputs.csv) and `admitted-sources-01.csv` parts '
        'retain missing units explicitly. These derived runtime inputs survive generated-unit '
        'retirement and add no admission or execution.\n')
    if terminal_authority_counts:
        analysis += ('\n[Terminal-source write declarations](terminal-authority-counts.csv) '
            'supplement the original prepared-source declarations before loading. The existing '
            'field tool analyzes each real terminal unit through P9; only its original root name '
            'contributes supplemental rows. Unit-local helper names receive no merged authority.\n')
    (output / 'analysis.md').write_text(analysis)
    relative = output.relative_to(ROOT)
    line = (f"Scoped open boundary BusyBox: **{result['closure_complete']}/1,012 ({result['closure_complete']/1012:.2%}) with closure**; "
            f"compiled {result['compiled']}, own-body {result['admitted']}; failures by owner: {owner_text}. "
            f"80% gap {counts['target_gap']}; image `{result['image'][:12]}`. "
            f"[Analysis/CSVs](../../{relative}/analysis.md). Whole-image boundary unchanged; replacement execution untested.")
    line += comparison_text
    if blockers:
        line += ' Path blockers (overlapping): ' + '; '.join(
            f"`{row['callee']}` {row['functions']} ({row['state']})"
            for row in blockers[:3]) + '.'
    if uncompiled:
        line += ' Uncompiled callees: ' + '; '.join(
            f"`{row['callee']}` {row['functions']} ({row['owner']})"
            for row in uncompiled[:3]) + '.'
    status = ROOT / 'experiments/wk-whole-kernel/STATUS.md'
    lines = [text for text in status.read_text().splitlines()
             if not text.startswith(('Scoped open boundary BusyBox:', 'Pending scoped BusyBox:',
                                     'Path blockers (overlapping):'))]
    if previous_scoped is not None:
        movement = regressions['movement']
        summary = (f"Completed BusyBox `{raw.name.split('-')[-1]}`: of the original145 regressions, "
            f"**{movement.get('newly admitted',0)} newly admitted /"
            f"{movement.get('advanced phase',0)} advanced phase /"
            f"{movement.get('regressed',0)} regressed**; {movement}. "
            f"[Commit/lane follow-up](../../{output.relative_to(ROOT)}/busybox-145.md).")
        prior = next((i for i,text in enumerate(lines) if text.startswith('Completed BusyBox ')),None)
        if prior is None: lines.append(summary)
        else: lines[prior] = summary
    # Fit the one-page status by sharing an existing prose paragraph separator.
    position = next((i for i,text in enumerate(lines) if text.startswith('BusyBox worklist')),
                    next((i for i,text in enumerate(lines) if text.startswith('Last completed full-run causes')),len(lines)))
    lines.insert(position, line)
    status.write_text(refresh_status_page('\n'.join(lines) + '\n'))
    selected = [str((output / name).relative_to(ROOT)) for name in
        ['analysis.md', 'functions.csv', 'causes.csv', 'owners.csv', 'blocking-callees.csv',
         'uncompiled-callees.csv', 'counts.csv', 'object-audit.csv']]
    selected += [str((output/'runtime-source-inputs.csv').relative_to(ROOT))]
    selected += [str(p.relative_to(ROOT)) for p in output.glob('admitted-sources-*.csv')]
    if terminal_authority_counts:
        selected.append(str(terminal_authority_counts.relative_to(ROOT)))
    if previous_scoped is not None:
        selected += [str((output / name).relative_to(ROOT)) for name in ['cohort-delta.csv', 'cohort-changes.csv',
            'first-stop-functions.csv', 'first-stop-classes.csv', 'first-stop-counts.csv',
            'busybox-145.md','busybox-145.csv','busybox-145-counts.csv',
            'regression-typed-inputs.csv','regression-typed-input-counts.csv']]
    if scheduler_split:
        selected.append(str((output/'scheduler-admission-kinds.csv').relative_to(ROOT)))
    evidence = {name: digest((ROOT / name).read_bytes()) for name in selected}
    selected += ['experiments/wk-busybox-open/publish_scoped.py',
                 'experiments/wk-whole-kernel/hub_board.py', 'experiments/wk-whole-kernel/STATUS.md']
    if publish_git:
        print('pushed' if submit(ROOT, selected) else 'queued for WK publication phase', flush=True)
        print(json.dumps(counts, sort_keys=True), flush=True)
        retire_intermediates(raw, evidence, build=build, wait=wait_for_push,
                             refresh_guest=True, analysis_dir=output)
    else:
        print(json.dumps(counts, sort_keys=True), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--publish', action='store_true')
    parser.add_argument('--build', type=Path, help='retire the complete scoped build after result publication')
    parser.add_argument('--previous-scoped', type=Path, help='completed scoped raw run for same-root gradients')
    parser.add_argument('--watch', action='store_true', help='wait for the joined audited result without launching another batch')
    args = parser.parse_args()
    if args.watch:
        root_published = False
        while not (args.raw / 'result.json.gz').is_file():
            if not root_published:
                root_published = publish_root_compile(args.raw.resolve(),
                    args.out.resolve().with_name(args.out.name.removesuffix('-result') + '-compile'),
                    previous=args.previous_scoped.resolve() if args.previous_scoped else None,
                    publish_git=args.publish)
            time.sleep(30)
    publish(args.raw.resolve(), args.out.resolve(), args.publish,
            build=args.build.resolve() if args.build else None,
            wait_for_push=args.watch,
            previous_scoped=args.previous_scoped.resolve() if args.previous_scoped else None)
