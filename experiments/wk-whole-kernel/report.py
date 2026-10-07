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
    if 'Cannot select' in text: text = 'Cannot select '+text.split(' = ', 1)[-1].split(' ', 1)[0]
    elif 'inline asm' in text.lower() or 'inline assembly' in text.lower(): text = 'unsupported inline assembly'
    elif stage in {'uncompiled_callee', 'unavailable_body', 'unresolved_indirect_call'}: text = ''
    else:
        text = re.sub(r'0x[0-9a-fA-F]+|\b\d+\b|R\d+|r\d+', '#', text)
        text = re.sub(r"'[^']+'", "'<symbol>'", text)
        text = text[:90]
    return stage + (': '+text if text else '')


def owner(cause, candidates):
    if any(s in cause for s in ['assembly', 'inline asm', 'inline assembly', 'Cannot select', 'instruction']): return 'P'
    if any(s in cause for s in ['callee', 'body', 'indirect', 'symbol', 'call_structure', 'component_link']): return 'SC'
    if any(s in cause for s in ['ownership', 'lock_state', 'loop_bound', 'stack', 'verifier_limit']): return 'U'
    if any(s in cause for s in ['types', 'btf_', 'pointer', 'bounds']): return 'V'
    if any(re.search(r'write|lock|alloc|refcount|per.cpu|loop', c) for c in candidates): return 'U'
    return 'V'


def publish(run, rows, inventory, limit):
    candidates = idioms(); graph = {r['function']: r for r in inventory}
    complete = complete_functions(rows, graph)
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
    previous = []
    for p in sorted((ROOT/'results').glob('wk-*/summary.json.gz')):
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
    header += ('Canonical LLVM 18.1.3 IR and saved BTF; stock canonical Linux `2d3e88d9f` KVM image, verifier limits unchanged. '
        'Every source body is compiled as a global function. Loads include actual compiled callees; '
        'uncompiled/unavailable callees and open bindings are link failures, not verifier rejections. '
        'The stock interface requires callee bodies, so prototype-only independent admission is unavailable. '
        'The load test entry is never executed; globals use BTF entry typing, static helpers use caller context.\n\n')
    header += '| Cause × M2 idiom candidates | Functions | Owner | Three examples |\n|---|---:|---|---|\n'
    for c in clusters[:20]:
        label = (c['cause']+' × '+(', '.join(c['idioms']) or 'none')).replace('|','/').replace('\n',' ')
        header += f'| {label} | {c["functions"]} | {c["owner"]} | '+', '.join('`'+n+'`' for n in c['examples'])+' |\n'
    header += (f'\nU effects; V types; P assembly; SC call bindings. Candidates are M2 observations, not diagnosed proofs. '
        f'Closure-complete is the conjunction of current batch admissions over the recorded call graph; '
        f'unavailable bodies and open indirect edges block it. Raw: `{summary["raw"]}/per-function.jsonl.gz`, '
        'compressed compiler logs, objects and KVM verifier logs.\n\n'
        'Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores; reruns after compiler changes).\n')
    destination = run/'STATUS.md.gz' if limit else HERE/'STATUS.md'
    if limit:
        with gzip.open(destination, 'wt') as stream: stream.write(header)
    else: destination.write_text(header)
    return summary
