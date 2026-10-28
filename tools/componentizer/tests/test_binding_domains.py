"""Binding cuts must distinguish asynchronous object dispatch from direct bypass."""

import importlib.util

import json

from pathlib import Path

import subprocess

import sys

def check():
    names = ['sys', 'irq', 'method', 'helper', 'mixed', 'orphan', 'pretable', 'entry']
    nodes = [dict(function=name, definition='definition', roots=0, global_root=False) for name in names]
    for row in nodes:
        if row['function'] == 'sys': row['roots'] = 1
        if row['function'] == 'method': row['roots'] = 2
        if row['function'] == 'irq': row.update(roots=4, global_root=True)
        if row['function'] == 'entry': row.update(roots=1, global_root=True)
    edges = [dict(zip(('from', 'to', 'binding_cut', 'kind'), row)) for row in [
        ('sys', 'helper', False, 'direct'), ('irq', 'method', True, 'slot-target'),
        ('method', 'helper', False, 'direct'), ('irq', 'mixed', False, 'direct'),
        ('sys', 'mixed', False, 'direct'), ('entry', 'pretable', False, 'direct'),
        ('pretable', 'sys', True, 'direct')]]
    rows, summary = domains.measure(dict(nodes=nodes, edges=edges), [dict(function=name) for name in names])
    rows = {row['function']: row for row in rows}
    assert rows['method']['interrupt'] == rows['method']['per_process'] == 1
    assert rows['helper']['syscall'] == rows['helper']['interrupt'] == rows['helper']['per_process'] == 1
    assert rows['mixed']['syscall'] == rows['mixed']['interrupt'] == 1 and rows['mixed']['per_process'] == 0
    assert rows['orphan']['other'] == 1 and rows['orphan']['per_process'] == 0
    assert rows['pretable']['per_process'] == 0 and rows['sys']['per_process'] == 1
    # A direct machine call bypasses the operations slot and withdraws exclusivity.
    changed, _ = domains.measure(dict(nodes=nodes, edges=edges), [dict(function=name) for name in names], [('irq', 'method')])
    changed = {row['function']: row for row in changed}
    assert changed['method']['per_process'] == changed['helper']['per_process'] == 0
    text = ['00001000 <irq>:', ' 1000: callq 0x2000 <method>', ' 1005: jne 0x1000 <irq>',
            '00002000 <method>:', ' 2000: jmp 0x3004 <helper+0x4>']
    assert set(domains.machine_edges(text)) == {('irq', 'method'), ('method', 'helper')}
    recovered = dict(nodes=nodes, edges=edges, root_evidence=[
        {'function': 'irq', 'context': 4, 'global': True, 'evidence': 'test IRQ entry'}])
    paths = domains.recovered_global_paths(recovered, [])
    assert 'mixed' in paths and 'method' not in paths and 'helper' not in paths
    paths = domains.recovered_global_paths(recovered, [('irq', 'method')])
    assert 'method' in paths and 'helper' in paths
    if len(sys.argv) == 2:
        fixture = Path(__file__).parents[1]/'fixtures/binding_domains.ll'
        graph = json.loads(subprocess.check_output([sys.argv[1], str(fixture)]))
        extracted = {row['function']: row for row in graph['nodes']}
        assert extracted['method']['roots'] == 2
        assert extracted['work_callback']['roots'] == 8 and extracted['work_callback']['global_root']
        assert extracted['timer_callback']['roots'] == 16 and extracted['timer_callback']['global_root']
        assert extracted['__x64_sys_test']['roots'] == 1
        assert extracted['__x64_sys_test']['syscall_target']
        assert extracted['__x64_sys_unregistered']['roots'] == 0
        assert not extracted['__x64_sys_unregistered']['syscall_target']
        assert any(row['from'] == '@slot:file_operations:0' and row['to'] == 'method' and row['binding_cut'] for row in graph['edges'])
        assert any(row['kind'] == 'open-slot' and row['from'] == '@slot:file_operations:1' for row in graph['edges'])
        assert any(row['from'] == 'do_syscall_64' and row['to'] == '@slot:syscall_table:sys_call_table' for row in graph['edges'])
        assert any(row['from'] == '@slot:syscall_table:sys_call_table' and row['to'] == '__x64_sys_test' and row['binding_cut'] for row in graph['edges'])
        inventory = [dict(function=name) for name in extracted]
        recovered = dict(graph, edges=[row for row in graph['edges'] if row['kind'] not in {'type', 'type-target', 'open-slot'}])
        rows, _ = domains.measure(recovered, inventory)
        rows = {row['function']: row for row in rows}
        assert rows['method']['per_process'] == rows['object_helper']['per_process'] == 1
        assert rows['bypassed']['per_process'] == 0
        expanded, _ = domains.measure(graph, inventory)
        assert not next(row['per_process'] for row in expanded if row['function'] == 'method')
        assert rows['__x64_sys_unregistered']['per_process'] == 0
    print('binding domain controls passed; no KVM')


def main():
    global domains, spec
    spec = importlib.util.spec_from_file_location('domains', Path(__file__).parents[1]/'discovery/binding_domains.py')
    domains = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(domains)
    check()
