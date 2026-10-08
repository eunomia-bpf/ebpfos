#!/usr/bin/env python3
"""Reports only: join M2 idiom candidates and derive current-batch closures."""
from collections import Counter, defaultdict, deque
import gzip
import json
from pathlib import Path
import re
import tarfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def refresh_failure_diagnostics(run, rows):
    """Reparse saved load logs so a report never keeps an older parser's error."""
    from run import apply_verdict
    by_id = {int(row['id']): row for row in rows}
    for path in sorted((run/'kvm').glob('*.tar.gz')):
        with tarfile.open(path) as archive:
            logs = defaultdict(dict)
            for member in archive:
                name = member.name.removeprefix('./')
                if not member.isfile() or '.' not in name: continue
                number, kind = name.rsplit('.', 1)
                if not number.isdigit() or kind not in {'verifier', 'libbpf'}: continue
                index = int(number)
                if index in by_id:
                    logs[index][kind] = archive.extractfile(member).read().decode(errors='replace')
            for index, saved in logs.items():
                apply_verdict(by_id[index], {}, saved.get('verifier', ''), saved.get('libbpf', ''))


def recover_auxiliary(run, rows, inventory):
    """Read auxiliary verdicts from raw outputs of the original runner format."""
    original = {r['function'] for r in rows}
    auxiliary = {}
    for record in inventory:
        if record['function'] in original: continue
        index = int(record['id']); path = run/'rows'/f'{index}.json.gz'
        if not path.exists(): continue
        with gzip.open(path, 'rt') as stream: row = json.load(stream)
        row.update(admitted=False, verification='not_loaded' if row['compiled'] else 'not_compiled')
        auxiliary[index] = row
    for path in sorted((run/'kvm').glob('*.tar.gz')):
        with tarfile.open(path) as archive:
            for member in archive:
                name = member.name.removeprefix('./')
                if not member.isfile() or not name.endswith('.json'): continue
                index = int(name.removesuffix('.json'))
                if index not in auxiliary: continue
                measured = json.load(archive.extractfile(member)); row = auxiliary[index]
                row.update(measured)
                row['verification'] = 'load_unparsed'
    values = list(auxiliary.values())
    refresh_failure_diagnostics(run, values)
    return values


def idioms():
    archive = ROOT/'results/m2-closure-census-20261006.tar.gz'
    with tarfile.open(archive) as stream:
        data = json.load(stream.extractfile('m2-closure-census-20261006/census.json'))
    return {r['function']: tuple(sorted(r['idioms'])) for r in data['functions']}


def complete_functions(rows, graph):
    """Greatest fixed point: every reachable member admitted, no open edges."""
    admitted = {r['function'] for r in rows if r['admitted']}
    reverse = defaultdict(set); bad = set(graph) - admitted
    for name, record in graph.items():
        if int(record['indirect']): bad.add(name)
        for callee in filter(None, record['callees'].split(',')):
            if callee not in graph: bad.add(name)
            else: reverse[callee].add(name)
    queue = deque(bad)
    while queue:
        for caller in reverse[queue.popleft()]:
            if caller not in bad: bad.add(caller); queue.append(caller)
    return admitted - bad


def cause(row):
    stage = row['compiler_stage'] if not row['compiled'] else row.get('verifier_class', row['verification'])
    text = row.get('compiler_message', '') if not row['compiled'] else row.get('verifier_message', '')
    if 'variadic functions are not supported' in text: text = 'unsupported variadic function ABI'
    elif "allocate output register for constraint" in text:
        match = re.search(r"constraint '([^']+)'", text)
        text = 'unsupported assembly register constraint '+(match[1] if match else '')
    elif 'Cannot select' in text: text = 'Cannot select '+text.split(' = ', 1)[-1].split(' ', 1)[0]
    elif 'inline asm' in text.lower() or 'inline assembly' in text.lower(): text = 'unsupported inline assembly'
    elif stage in {'uncompiled_callee', 'unavailable_body', 'unresolved_indirect_call'}: text = ''
    elif stage == 'unresolved_symbol' and 'failed to find BTF for extern' in text: text = 'missing BTF binding for external symbol'
    else:
        text = re.sub(r'0x[0-9a-fA-F]+|\b\d+\b|R\d+|r\d+', '#', text)
        semantic_types = {'scalar','mem_or_null','map_value_or_null','map_value','fp','ctx','UNKNOWN'}
        text = re.sub(r"'([^']+)'",lambda match:match[0] if match[1] in semantic_types else "'<symbol>'",text)
        text = text[:90]
    return stage + (': '+text if text else '')


def owner(cause, candidates):
    category = cause.split(':',1)[0]
    if category in {'pointer_provenance','memory_bounds','offset_bounds','btf_prototype','btf_metadata','global_linkage','btf_failure'}: return 'V'
    if category in {'unresolved_symbol','unresolved_indirect_call','uncompiled_callee','unavailable_body','call_structure'}: return 'SC'
    if re.search(r'CTTZ|CTLZ|CTPOP', cause, re.I): return 'U'
    if 'abi' in cause.lower(): return 'V'
    if any(s in cause for s in ['assembly', 'inline asm', 'inline assembly', 'Cannot select', 'instruction']): return 'P'
    # Quoted type/register names also normalize to '<symbol>'. That report
    # placeholder does not identify an unresolved ELF symbol or a call edge.
    if any(s in cause for s in ['callee', 'body', 'indirect', 'unresolved_symbol', 'call_structure', 'component_link']): return 'SC'
    if any(s in cause for s in ['ownership', 'lock_state', 'loop_bound', 'stack', 'verifier_limit']): return 'U'
    if any(s in cause for s in ['types', 'btf_', 'pointer', 'bounds', 'global_linkage']): return 'V'
    if any(re.search(r'write|lock|alloc|refcount|per.cpu|loop', c) for c in candidates): return 'U'
    return 'V'


def idiom_label(name):
    labels = {'kernel_field_write':'field write','kernel_global_write':'global write',
              'loop_no_static_bound':'unknown loop bound','pointer_traversal_candidate':'pointer walk',
              'rcu_pointer_load_candidate':'RCU pointer load','indirect_call':'indirect call',
              'per_cpu':'per CPU','may_write':'possible write','lock_acquire':'lock acquire',
              'lock_release':'lock release','lock_interrupt_state':'IRQ state','unknown':'unknown effects'}
    short = name.removeprefix('native_effect:')
    return labels.get(short, short.replace('_',' '))


def publish(run, rows, inventory, limit, auxiliary=()):
    run = run.resolve()
    candidates = idioms(); graph = {r['function']: r for r in inventory}
    if not auxiliary: auxiliary = recover_auxiliary(run, rows, inventory)
    refresh_failure_diagnostics(run, [*rows, *auxiliary])
    complete = complete_functions([*rows, *auxiliary], graph) & {r['function'] for r in rows}
    groups = defaultdict(list)
    for row in rows:
        row['idiom_candidates'] = list(candidates.get(row['function'], ()))
        row['closure_complete'] = row['function'] in complete
        if not row['admitted']: groups[(cause(row), tuple(row['idiom_candidates']))].append(row['function'])
    clusters = [dict(cause=c, idioms=list(i), functions=len(n), examples=sorted(n)[:3], owner=owner(c,i))
                for (c,i), n in sorted(groups.items(), key=lambda pair:(-len(pair[1]),pair[0]))]
    summary = dict(denominator=20965, measured=len(rows), compiled=sum(r['compiled'] for r in rows),
        admitted=sum(r['admitted'] for r in rows), closure_complete=len(complete),
        statuses=dict(Counter(r['verification'] for r in rows)), clusters=clusters,
        raw=str(run.relative_to(ROOT)), diagnostic=bool(limit))
    summary['shared_state_external'] = all(r.get('shared_state_external',False) for r in rows)
    summary['auxiliary'] = dict(measured=len(auxiliary), compiled=sum(r['compiled'] for r in auxiliary),
                               admitted=sum(r['admitted'] for r in auxiliary))
    with gzip.open(run/'auxiliary-functions.jsonl.gz', 'wt') as stream:
        for row in sorted(auxiliary, key=lambda r:r['id']): stream.write(json.dumps(row, sort_keys=True)+'\n')
    previous = []
    for p in sorted((ROOT/'results').glob('wk-*/summary.json.gz')):
        if p.parent.name >= run.name: continue
        with gzip.open(p, 'rt') as stream: old = json.load(stream)
        if not old['diagnostic']: previous.append(old)
    if previous and not limit:
        old = previous[-1]
        summary['delta'] = {key:summary[key]-old[key] for key in ['compiled', 'admitted', 'closure_complete']}
        summary['previous'] = old['raw']
    with gzip.open(run/'summary.json.gz', 'wt') as stream: json.dump(summary, stream, indent=2)
    with gzip.open(run/'per-function.jsonl.gz', 'wt') as stream:
        for row in sorted(rows, key=lambda r:r['id']): stream.write(json.dumps(row, sort_keys=True)+'\n')
    header = '# Whole-image batch\n\n'
    if limit: header += f'**Diagnostic prefix only: {len(rows)} functions; full image unmeasured.**\n\n'
    header += (f'Compiled **{summary["compiled"]}/20,965**; admitted **{summary["admitted"]}/20,965**; '
        f'closure-complete **{summary["closure_complete"]}/20,965**. '
        'All-eBPF boot/BusyBox untested.\n\n')
    if 'delta' in summary: header += 'Delta from previous full run: '+', '.join(f'{k} {v:+d}' for k,v in summary['delta'].items())+'.\n\n'
    if not summary['shared_state_external']:
        header += ('Baseline limitation: isolated mutable state was private during O2, which can fold reads and remove writes. '
                   'These counts describe that compiler output; the next full run preserves shared-state visibility.\n\n')
    elif previous and not previous[-1].get('shared_state_external',False) and not limit:
        header += 'The delta also includes the batch repair preserving shared-state visibility; it cannot be attributed to one owner rule.\n\n'
    header += ('Canonical LLVM 18.1.3 IR and saved BTF; stock canonical Linux `2d3e88d9f` KVM image, verifier limits unchanged. '
        'Every source body receives independent code generation; admission requires the stock success message for its named global root. Loads include actual compiled callees; '
        'uncompiled/unavailable callees and open bindings are link failures, not verifier rejections. '
        'The stock interface requires callee bodies, so prototype-only independent admission is unavailable. '
        'The load test entry is never executed; globals use BTF entry typing, static helpers use caller context.\n\n')
    header += '| Cause × M2 idiom candidates | Functions | Owner | Three examples |\n|---|---:|---|---|\n'
    for c in clusters[:20]:
        label = (c['cause']+' × '+(', '.join(idiom_label(i) for i in c['idioms']) or 'none')).replace('|','/').replace('\n',' ')
        header += f'| {label} | {c["functions"]} | {c["owner"]} | '+', '.join('`'+n+'`' for n in c['examples'])+' |\n'
    header += (f'\nU effects; V types; P assembly; SC call bindings. Candidates are M2 observations, not diagnosed proofs. '
        f'Closure-complete is the conjunction of current batch admissions over the recorded call graph; '
        f'unavailable bodies and open indirect edges block it. Auxiliary assembly/dispatch bodies are measured separately '
        f'and included in the conjunction. Raw: `{summary["raw"]}/per-function.jsonl.gz`, '
        'compressed compiler logs, objects and KVM verifier logs.\n\n'
        'Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores; reruns after compiler changes).\n')
    destination = run/'STATUS.md.gz' if limit else HERE/'STATUS.md'
    if limit:
        with gzip.open(destination, 'wt') as stream: stream.write(header)
    else: destination.write_text(header)
    return summary
