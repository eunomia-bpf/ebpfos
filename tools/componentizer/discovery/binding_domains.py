#!/usr/bin/env python3
"""Static F2 measurement; no compilation, verification or binding admission claim."""
import sys
from functools import partial
from tools.common import run_logged
from tools import toolchain
import argparse
from collections import Counter, defaultdict, deque
from contextlib import ExitStack
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
CONTEXTS = {'syscall': 1, 'ops': 2, 'interrupt': 4, 'worker': 8, 'timer': 16, 'other': 32}
DISPATCHERS = {'do_syscall_64', 'do_int80_emulation', 'do_fast_syscall_32',
               'x64_sys_call', 'x32_sys_call', 'ia32_sys_call'}


def machine_edges(lines):
    """Include direct machine transfers, including source inline/standalone assembly."""
    label = re.compile(r'^([0-9a-f]+) <([^>]+)>:$')
    transfer = re.compile(r'^\s*[0-9a-f]+:\s+(callq?|jmpq?|j[a-z]+)\s+.*<([^>]+)>')
    current = None
    for line in lines:
        match = label.match(line.strip())
        if match:
            current = match[2]
            continue
        match = transfer.match(line)
        if current is None or match is None:
            continue
        target = match[2].split('+0x', 1)[0]
        if target != current:
            yield current, target


def graph_edges(graph, native_edges=()):
    nodes = {row['function']: dict(row) for row in graph['nodes']}
    edges = {(row['from'], row['to'], bool(row['binding_cut']),
              row['kind'] in {'type', 'type-target', 'open-slot'}) for row in graph['edges']}
    for source, target in native_edges:
        cut = source in DISPATCHERS and bool(nodes.get(target, {}).get('syscall_target'))
        edges.add((source, target, cut, False))
    return edges


def measure(graph, inventory, native_edges=()):
    image_names = {row['function'] for row in inventory}
    nodes = {row['function']: dict(row) for row in graph['nodes']}
    edges = graph_edges(graph, native_edges)
    incoming = Counter(target for source, target, cut, approximate in edges if source != target)
    forward = defaultdict(list)
    for source, target, cut, approximate in sorted(edges):
        forward[source].append((target, cut, approximate))
        nodes.setdefault(source, {})
        nodes.setdefault(target, {})
    for row in inventory:
        nodes.setdefault(row['function'], {})
    for name, node in nodes.items():
        if name.startswith('@'):
            continue
        if name in {'entry_SYSCALL_64', 'entry_SYSENTER_compat', 'entry_SYSCALL_compat', 'entry_INT80_compat'}:
            node['roots'] = node.get('roots', 0) | 1
            node['global_root'] = True
        if name.startswith(('asm_sysvec_', 'asm_common_interrupt')):
            node['roots'] = node.get('roots', 0) | 4
            node['global_root'] = True
        if not node.get('roots') and not incoming[name]:
            node['roots'], node['global_root'] = 32, True
        # A definition outside the IR has no closed callback graph in this reader.
        if not node.get('definition') and name in image_names:
            node['roots'] = node.get('roots', 0) | 32
            node['global_root'] = True
    contexts, global_reach, bound, approximate_reach = {}, {}, {}, {}
    for name, node in nodes.items():
        contexts[name] = node.get('roots', 0)
        global_reach[name] = bool(node.get('global_root'))
        bound[name] = bool(node.get('roots', 0) & 3) and not node.get('global_root', False)
        approximate_reach[name] = False

    def propagate(seeds):
        queue, pending = deque(seeds), set(seeds)
        while queue:
            source = queue.popleft()
            pending.discard(source)
            for target, cut, approximate in forward[source]:
                before = contexts[target], global_reach[target], bound[target], approximate_reach[target]
                contexts[target] |= contexts[source]
                global_reach[target] |= global_reach[source] and not cut
                bound[target] |= bound[source] or (cut and bool(contexts[source]))
                approximate_reach[target] |= approximate_reach[source] or approximate
                after = contexts[target], global_reach[target], bound[target], approximate_reach[target]
                if before != after and target not in pending:
                    queue.append(target)
                    pending.add(target)

    propagate([name for name in nodes if contexts[name] or global_reach[name]])
    # Disconnected SCCs and unrepresented assembly entries are unknown, not private.
    unknown = [name for name in nodes if not name.startswith('@') and not contexts[name]]
    for name in unknown:
        contexts[name], global_reach[name] = 32, True
    propagate(unknown)
    rows = []
    for original in inventory:
        name = original['function']
        row = {'function': name, **{key: int(bool(contexts[name] & bit)) for key, bit in CONTEXTS.items()},
               'unbound': int(global_reach[name]),
               'per_process': int(bound[name] and not global_reach[name]),
               'approximate': int(approximate_reach[name]),
               'ir': int(nodes[name].get('definition') == 'definition')}
        rows.append(row)
    summary = {'functions': len(rows), 'contexts': {key: sum(row[key] for row in rows) for key in CONTEXTS},
               'per_process': sum(row['per_process'] for row in rows),
               'unbound': sum(row['unbound'] for row in rows),
               'approximate': sum(row['approximate'] for row in rows),
               'ir_definitions': sum(row['ir'] for row in rows),
               'context_combinations': dict(Counter('|'.join(key for key in CONTEXTS if row[key]) for row in rows)),
               'graph_nodes': len(nodes), 'graph_edges': len(edges)}
    return rows, summary


def recovered_global_paths(graph, native_edges):
    """Separate recovered global bypasses from uncertainty about an entry."""
    seeds = {row['function'] for row in graph.get('root_evidence', [])
             if row['global'] and (row['context'] & 31 or row['evidence'] == 'boot/idle entry')}
    forward = defaultdict(set)
    for source, target, cut, approximate in graph_edges(graph, native_edges):
        if not cut:
            forward[source].add(target)
        if source.startswith('asm_exc_'):
            seeds.add(source)
    queue = deque(seeds)
    while queue:
        for target in forward[queue.popleft()]:
            if target not in seeds:
                seeds.add(target)
                queue.append(target)
    return seeds




def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['ir', 'inventory', 'work', 'out', 'csv']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--image', type=Path)
    parser.add_argument('--extractor', type=Path)
    parser.add_argument('--resume', action='store_true', help='reuse saved disassembly; reuse graph unless --extractor is supplied')
    parser.add_argument('--cohort', action='append', default=[], help='LABEL=names.txt; check row coverage')
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    commands = json.loads(gzip.decompress((out/'commands.json.gz').read_bytes())) if args.resume else []

    def run(label, argv, output):
        argv = list(map(str, argv))
        with output.open('wb') as stream:
            process = subprocess.run(argv, stdout=stream, stderr=subprocess.PIPE)
        commands.append(dict(label=label, argv=argv, rc=process.returncode, stderr=process.stderr.decode(errors='replace')))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        process.check_returncode()
    run = partial(run_logged, stream=True, commands=commands, record_output='stderr', record_compressed=True, indent=None)

    extractor = args.extractor.resolve() if args.extractor else work/'binding-domains'
    if not args.extractor and not args.resume:
        run([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'binding-domains', '--output', extractor], work / 'build.stdout', record=out / 'commands.json.gz', label='build', stderr=subprocess.PIPE)
    graph_file = work/'graph.json'
    if not args.resume or args.extractor:
        run([extractor, args.ir.resolve()], graph_file, record=out / 'commands.json.gz', label='extract', stderr=subprocess.PIPE)
    graph = json.loads(graph_file.read_text())
    with gzip.open(out/'graph.json.gz', 'wb') as target, graph_file.open('rb') as source:
        import shutil
        shutil.copyfileobj(source, target)
    native = set()
    if args.image:
        machine = work/'machine.txt'
        if not args.resume:
            run(['llvm-objdump-18', '-d', '--no-show-raw-insn', args.image.resolve()], machine, record=out / 'commands.json.gz', label='machine', stderr=subprocess.PIPE)
        with machine.open() as stream:
            native = set(machine_edges(stream))
        (out/'machine-edges.json.gz').write_bytes(gzip.compress(json.dumps(sorted(native)).encode()))
    with args.inventory.open() as stream:
        inventory = list(csv.DictReader(stream, delimiter='\t'))
    rows, summary = measure(graph, inventory, native)
    # Keep recovered paths separate from signature-only fanout. Neither is a
    # dynamic observation; the latter must still constrain binding candidates.
    recovered_graph = dict(graph, edges=[edge for edge in graph['edges']
                           if edge['kind'] not in {'type', 'type-target', 'open-slot'}])
    recovered, recovered_summary = measure(recovered_graph, inventory, native)
    global_paths = recovered_global_paths(recovered_graph, native)
    object_targets = {item['function'] for item in graph['root_evidence']
                      if item['context'] == 2 and not item['global']}
    syscall_targets = {node['function'] for node in graph['nodes'] if node.get('syscall_target')}
    summary['possible_contexts'] = summary.pop('contexts')
    summary['contexts'] = recovered_summary['contexts']
    summary['possible_context_combinations'] = summary.pop('context_combinations')
    summary['context_combinations'] = recovered_summary['context_combinations']
    for row, known in zip(rows, recovered):
        row['possible'] = sum(bit for key, bit in CONTEXTS.items() if row[key])
        row['entry'] = int(row['function'] in syscall_targets) | (2 * int(row['function'] in object_targets))
        row.pop('ir')  # Every inventory function has a definition; preserve the count in summary.
        row['global_path'] = int(row['function'] in global_paths)
        assert not (row['global_path'] and row['per_process']), row['function']
        for key in CONTEXTS:
            row[key] = known[key]
    summary['recovered_global_bypass'] = sum(row['global_path'] for row in rows)
    summary['unresolved_binding_domain'] = len(rows) - summary['per_process'] - summary['recovered_global_bypass']
    summary['syscall_entry_targets'] = sum(bool(row['entry'] & 1) for row in rows)
    summary['object_entry_targets'] = sum(bool(row['entry'] & 2) for row in rows)
    summary['entry_targets'] = sum(bool(row['entry']) for row in rows)
    summary['exclusive_entry_candidates'] = sum(bool(row['entry']) and bool(row['per_process']) for row in rows)
    summary['unresolved_indirect_sites'] = sum(node['indirect_sites'] for node in graph['nodes'])
    summary['scope'] = ('Context columns use direct machine/IR calls and recovered callback slots; '
                        'possible is a bitmask after escaped-function signature fanout. '
                        'per_process requires binding reach and no unbound global path in that expanded model; '
                        'not a points-to, object-ownership or binding-admission proof.')
    assert len({row['function'] for row in rows}) == len(rows), 'duplicate inventory names'
    names = {row['function'] for row in rows}
    summary['frozen_name_coverage'] = {}
    for specification in args.cohort:
        label, path = specification.split('=', 1)
        frozen = set(Path(path).read_text().splitlines())
        summary['frozen_name_coverage'][label] = dict(names=len(frozen), missing=sorted(frozen - names))
        assert not frozen - names, (label, frozen - names)
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    with args.csv.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    assert args.csv.stat().st_size <= 1000000, 'extract exceeds report limit'
    summary['machine_edges'] = len(native)
    with ExitStack() as hash_inputs:
        summary['inputs'] = {name: dict(path=str(path.resolve()), sha256=hashlib.file_digest(
            hash_inputs.enter_context(path.open('rb')), 'sha256').hexdigest())
                             for name, path in [('ir', args.ir), ('inventory', args.inventory),
                                                *([('image', args.image)] if args.image else [])]}
        summary['extractor_sha256'] = hashlib.file_digest(
            hash_inputs.enter_context(extractor.open('rb')), 'sha256').hexdigest()
    summary['kvm_runs'] = 0
    (out/'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    for relative in ['tools/componentizer/discovery/binding_domains.py', 'tools/componentizer/binding_domains.cpp']:
        (out/(relative.replace('/', '-')+'.gz')).write_bytes(gzip.compress((ROOT/relative).read_bytes()))
    (out/'extractor.gz').write_bytes(gzip.compress(extractor.read_bytes()))
    print(json.dumps({key: summary[key] for key in ['functions', 'contexts', 'per_process', 'unbound', 'approximate']}))


if __name__ == '__main__':
    main()
