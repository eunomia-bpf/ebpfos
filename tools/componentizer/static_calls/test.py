#!/usr/bin/env python3
"""Structured compiler controls; does not claim KVM execution."""
import argparse
import json
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--census', type=Path)
    parser.add_argument('--splitter', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    fixture = Path(__file__).with_name('fixture.c')
    def run(argv, **kwargs):
        subprocess.run(list(map(str, argv)), check=True, **kwargs)
    run(['clang', '-O1', '-g', '-emit-llvm', '-c', fixture, '-o', out/'fixture.bc'])
    run(['clang', '-target', 'bpf', '-O1', '-g', '-c', fixture, '-o', out/'fixture.o'])
    env = {**os.environ, 'EBPFOS_STATIC_CALL_BTF': str(out/'fixture.o'),
           'EBPFOS_STATIC_CALL_OUT': str(out/'discovery.json')}
    run(['opt', '-passes=verify', out/'fixture.bc', '-o', out/'before.bc'])
    run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-static-call-discovery,verify', out/'fixture.bc',
         '-o', out/'after.bc'], env=env)
    assert (out/'before.bc').read_bytes() == (out/'after.bc').read_bytes()
    records = {r['key']: r for r in json.loads((out/'discovery.json').read_text())['bindings']}
    known, unknown = records['__SCK__sample'], records['__SCK__open']
    assert {r['function'] for r in known['known_targets']} == {'target_add', 'target_xor'}
    assert known['btf_prototype'] and not known['unknown']
    assert len(known['call_sites']) == len(known['update_sites']) == 1
    assert 'parameter_flow' in unknown['unknown']
    assert unknown['update_sites'][0]['value']['origins'][0]['kind'] == 'argument'
    run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-static-call-lower,verify', out/'fixture.bc',
         '-o', out/'lowered.bc'], env=env)
    if args.census:
        (out/'cohort').write_text('caller\nopen_caller\n')
        (out/'symbols').write_text('')
        census_env = {**env, 'EBPFOS_IDIOM_COHORT': str(out/'cohort'),
                      'EBPFOS_IDIOM_NATIVE_SYMBOLS': str(out/'symbols'),
                      'EBPFOS_IDIOM_OUT': str(out/'graph.json')}
        def graph(path):
            run(['opt', '-load-pass-plugin='+str(args.census.resolve()),
                 '-passes=ebpfos-idiom-census,verify', path, '-disable-output'], env=census_env)
            return {r['function']: r for r in json.loads((out/'graph.json').read_text())['call_graph']}
        records = graph(out/'lowered.bc')
        assert records['caller']['callees'] == ['__ebpfos_bound_sample']
        entry = records['__ebpfos_bound_sample']
        assert not entry['declaration'] and not entry['indirect_sites']
        assert entry['callees'] == ['target_add', 'target_xor']
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[3]/'experiments/m2-busybox-set'))
        from closure_analysis import admitted_closures, configured_barriers
        pilot = {'compiled_source_functions': ['caller', 'target_add', 'target_xor'],
                 'admitted_source_functions': ['caller', 'target_add', 'target_xor'],
                 'external_native_dependencies': [], 'unresolved_indirect_calls': 0}
        assert 'caller' in admitted_closures(records, [pilot])
        pilot['admitted_source_functions'].remove('target_xor')
        assert 'caller' not in admitted_closures(records, [pilot])
        assert configured_barriers(records, ['caller', 'open_caller']) == {
            'caller': 'closed_direct_graph_unverified',
            'open_caller': 'closure_reaches_unresolved_indirect_call'}
        assert records['__ebpfos_bound_open']['indirect_sites'] == 1
        if args.splitter:
            run([args.splitter.resolve(), '--input', out/'lowered.bc', '--out', out/'units', '--closure'])
            import csv
            rows = list(csv.DictReader((out/'units/functions.tsv').open(), delimiter='\t'))
            unit = next(r['unit'] for r in rows if r['function'] == 'caller')
            extracted = graph(unit)
            assert all(not extracted[f]['declaration'] for f in ('caller', 'target_add', 'target_xor'))
        print('M2 graph retains both dependencies and an open target edge; product closure extraction: pass')
    (out/'selection.json').write_text(json.dumps({'__SCK__sample': 'target_xor'}))
    run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-static-call-bind,verify', out/'lowered.bc',
         '-o', out/'bound.bc'], env={**env, 'EBPFOS_STATIC_CALL_SELECTION': str(out/'selection.json')})
    if args.census:
        published = graph(out/'bound.bc')
        assert published['caller']['callees'] == ['target_add', 'target_xor']
        if args.splitter:
            run([args.splitter.resolve(), '--input', out/'bound.bc', '--out', out/'published-units', '--closure'])
            rows = list(csv.DictReader((out/'published-units/functions.tsv').open(), delimiter='\t'))
            unit = next(r['unit'] for r in rows if r['function'] == 'caller')
            extracted = graph(unit)
            assert all(not extracted[f]['declaration'] for f in ('caller', 'target_add', 'target_xor'))
    for key, target in [('__SCK__sample', 'open_caller'), ('__SCK__open', 'target_add')]:
        (out/'selection.json').write_text(json.dumps({key: target}))
        result = subprocess.run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
            '-passes=ebpfos-static-call-bind,verify', str(out/'lowered.bc'), '-disable-output'],
            env={**env, 'EBPFOS_STATIC_CALL_SELECTION': str(out/'selection.json')},
            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert result.returncode != 0, 'unpermitted/open selection accepted'
        (out/(key+'-rejection.log')).write_bytes(result.stderr)
    print('Typed lowering, permitted target selection, unpermitted/open refusals: pass')
    print('Read-only discovery, both select targets, prototype, callers, updates, open parameter: pass')
    field_fixture = Path(__file__).with_name('field_fixture.c')
    run(['clang', '-O1', '-g', '-emit-llvm', '-c', field_fixture, '-o', out/'fields.bc'])
    run(['clang', '-target', 'bpf', '-O1', '-g', '-c', field_fixture, '-o', out/'fields.o'])
    field_env = {**env, 'EBPFOS_STATIC_CALL_BTF': str(out/'fields.o'),
                 'EBPFOS_STATIC_CALL_OUT': str(out/'fields.json')}
    run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-static-call-discovery,verify', out/'fields.bc',
         '-disable-output'], env=field_env)
    fields = {r['key']: r for r in json.loads((out/'fields.json').read_text())['bindings']}
    table, specific = fields['__SCK__table'], fields['__SCK__specific']
    assert {t['function'] for t in table['known_targets']} == {
        'field_add', 'field_xor', 'field_stored', 'field_argument', 'other_object'}
    assert {t['function'] for t in specific['known_targets']} == {
        'field_add', 'field_stored', 'field_argument'}
    assert {'memory_flow', 'mutable_memory', 'parameter_flow'} <= set(table['unknown'])
    origins = table['update_sites'][0]['value']['origins']
    assert {o['object'] for o in origins if o['kind'] == 'field_initializer'} == {'first', 'second'}
    assert {'store_field', 'store_argument', 'store_other_object'} <= {
        o['function'] for o in origins if o['kind'] == 'field_store'}
    assert any(o['kind'] == 'field_store' and o['value'] == '@field_argument'
               for o in origins), 'optimized field writer omitted'
    run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-static-call-lower,verify', out/'fields.bc',
         '-o', out/'fields-lowered.bc'], env=field_env)
    (out/'selection.json').write_text(json.dumps({'__SCK__table': 'field_xor'}))
    rejected = subprocess.run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=ebpfos-static-call-bind,verify', str(out/'fields-lowered.bc'), '-disable-output'],
        env={**field_env, 'EBPFOS_STATIC_CALL_SELECTION': str(out/'selection.json')},
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert rejected.returncode != 0, 'observed mutable field candidates treated as complete'
    (out/'field-selection-rejection.log').write_bytes(rejected.stderr)
    if args.census:
        (out/'cohort').write_text('table_caller\nspecific_caller\n')
        census_env.update(field_env)
        fields_graph = graph(out/'fields-lowered.bc')
        assert fields_graph['__ebpfos_bound_table']['callees'] == sorted(
            t['function'] for t in table['known_targets'])
        assert fields_graph['__ebpfos_bound_table']['indirect_sites'] == 1
    print('Field initializers/stores/arguments retained; distinct fields/objects separated; mutable selection refused: pass')
    effect_fixture=Path(__file__).with_name('effect_fixture.c')
    run(['clang','-O1','-g','-emit-llvm','-c',effect_fixture,'-o',out/'effects.bc'])
    run(['clang','-target','bpf','-O1','-g','-c',effect_fixture,'-o',out/'effects.o'])
    effect_env={**env,'EBPFOS_STATIC_CALL_BTF':str(out/'effects.o'),'EBPFOS_STATIC_CALL_OUT':str(out/'effects.json')}
    run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-static-call-discovery,verify',
         out/'effects.bc','-disable-output'],env=effect_env)
    effects={r['key']:r for r in json.loads((out/'effects.json').read_text())['bindings']}
    for key,target in [('__SCK__red','red_target'),('__SCK__blue','blue_target')]:
        assert not effects[key]['unknown']
        assert {r['function'] for r in effects[key]['known_targets']}=={target}
        assert any(o['kind']=='return_value' for s in effects[key]['update_sites'] for o in s['value']['origins'])
        assert any(s['function']=='update_pair' and s['value']['known_functions']==[target]
                   for s in effects[key]['update_effects'])
        assert effects[key]['probe_registration_sites']
        assert all(s['probe']['known_functions']==[target] for s in effects[key]['probe_registration_sites'])
    print('Actual argument/return effects preserve paired keys, probes and targets through private wrappers: pass')

if __name__ == '__main__':
    main()
