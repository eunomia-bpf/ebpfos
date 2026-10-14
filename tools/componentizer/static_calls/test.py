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
    def body(text, name):
        definition=next(line for line in text.splitlines()
                        if line.startswith('define ') and '@'+name+'(' in line)
        return text.split(definition,1)[1].split('\n}',1)[0]
    null_fixture = Path(__file__).with_name('null_fixture.c')
    run(['clang', '-O1', '-g', '-emit-llvm', '-c', null_fixture, '-o', out/'null.bc'])
    run(['clang', '-target', 'bpf', '-O1', '-g', '-c', null_fixture, '-o', out/'null.o'])
    null_env = {**os.environ, 'EBPFOS_STATIC_CALL_BTF': str(out/'null.o'),
                'EBPFOS_STATIC_BINDINGS_OUT': str(out/'null-bindings.json')}
    run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-static-call-lower,verify', out/'null.bc', '-o', out/'null-lowered.bc'], env=null_env)
    null_rows = {r['key']: r for r in json.loads((out/'null-bindings.json').read_text())['bindings']}
    assert null_rows['__SCK__null_void']['complete']
    assert null_rows['__SCK__null_void']['nullable'] and null_rows['__SCK__null_void']['null_target']
    assert not null_rows['__SCK__null_read']['complete'] and not null_rows['__SCK__null_read']['null_target']
    assert not null_rows['__SCK__null_open']['complete'] and 'parameter_flow' in null_rows['__SCK__null_open']['unknown']
    assert null_rows['__SCK__nonnull_void']['complete'] and not null_rows['__SCK__nonnull_void']['null_target']
    source_null = '__SCK__null_void = dso_local global %struct.static_call_key { ptr null,'
    for round_name, target in [('null-first', None), ('void-selected', 'void_target'), ('null-again', None)]:
        (out/'null-selection.json').write_text(json.dumps({'__SCK__null_void': target}))
        previous = out/('null-lowered.bc' if round_name=='null-first' else previous_name+'.bc')
        run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-static-call-bind,verify', previous, '-o', out/(round_name+'.bc')],
            env={**null_env, 'EBPFOS_STATIC_CALL_SELECTION': str(out/'null-selection.json')})
        run(['llvm-dis', out/(round_name+'.bc'), '-o', out/(round_name+'.ll')])
        text = (out/(round_name+'.ll')).read_text()
        selected = target or null_rows['__SCK__null_void']['null_target']
        assert 'call void @'+selected+'(' in body(text,'__ebpfos_bound_null_void')
        assert 'call i32 @argument_effect(' in body(text,'null_caller')
        assert 'ret ptr @__ebpfos_bound_null_void' in body(text,'null_reference')
        assert source_null in text
        assert '@__SCK__null_void' in body(text,'source_query')
        helper = body(text,null_rows['__SCK__null_void']['null_target'])
        assert 'ret void' in helper and 'call ' not in helper and 'store ' not in helper
        previous_name = round_name
    for key in ('__SCK__null_read', '__SCK__null_open', '__SCK__nonnull_void'):
        (out/'null-selection.json').write_text(json.dumps({key: None}))
        refused = subprocess.run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
            '-passes=ebpfos-static-call-bind,verify', str(out/'null-lowered.bc'), '-disable-output'],
            env={**null_env, 'EBPFOS_STATIC_CALL_SELECTION': str(out/'null-selection.json')},
            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert refused.returncode != 0, key
        (out/(key+'-null-rejection.log')).write_bytes(refused.stderr)
    # NULL publication must obey the same verified-set membership check as
    # named selections, even if another pass changes its state metadata.
    run(['llvm-dis', out/'null-lowered.bc', '-o', out/'null-lowered.ll'])
    text = (out/'null-lowered.ll').read_text()
    marker = '= !{ptr @'+null_rows['__SCK__null_void']['null_target']+'}'
    assert marker in text
    (out/'null-outside-set.ll').write_text(text.replace(marker, '= !{ptr @unused_void}'))
    (out/'null-selection.json').write_text(json.dumps({'__SCK__null_void': None}))
    refused = subprocess.run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=ebpfos-static-call-bind,verify', str(out/'null-outside-set.ll'), '-disable-output'],
        env={**null_env, 'EBPFOS_STATIC_CALL_SELECTION': str(out/'null-selection.json')},
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    (out/'null-outside-set-rejection.log').write_bytes(refused.stderr)
    assert refused.returncode != 0, 'NULL metadata selected a target outside the verified set'
    run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-indirect-discovery,verify', out/'null-lowered.bc', '-disable-output'],
        env={**null_env, 'EBPFOS_INDIRECT_OUT': str(out/'null-indirect.json')})
    print('Void static NULL compiles as a no-op state; arguments, source NULL and binding identity survive republishing; non-void/open/non-nullable NULL selections refuse: pass')
    run(['clang', '-O1', '-g', '-emit-llvm', '-c', fixture, '-o', out/'fixture.bc'])
    run(['clang', '-target', 'bpf', '-O1', '-g', '-c', fixture, '-o', out/'fixture.o'])
    flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags', '--libs', 'all'], text=True).split()
    run(['clang++', '-O1', Path(__file__).with_name('test_key_span_domains.cpp'),
         '-I', Path(__file__).resolve().parents[3]/'kernel/tools/lib',
         '-o', out/'key-span-domains', *flags, '-l:libbpf.so.1', '-lelf', '-lz'])
    run([out/'key-span-domains', out/'fixture.bc', out/'fixture.o'])
    run(['clang++', '-O1', Path(__file__).with_name('test_erased_producers.cpp'),
         '-I', Path(__file__).resolve().parents[3]/'kernel/tools/lib',
         '-o', out/'erased-producers', *flags, '-l:libbpf.so.1', '-lelf', '-lz'])
    run([out/'erased-producers', out/'erased-producers.btf'])
    run(['clang++', '-O1', Path(__file__).with_name('test_parent_effect_spans.cpp'),
         '-I', Path(__file__).resolve().parents[3]/'kernel/tools/lib',
         '-o', out/'parent-effect-spans', *flags, '-l:libbpf.so.1', '-lelf', '-lz'])
    run([out/'parent-effect-spans', out/'parent-effect-spans.btf'])
    run(['clang++', '-O1', Path(__file__).with_name('test_registry_references.cpp'),
         '-I', Path(__file__).resolve().parents[3]/'kernel/tools/lib',
         '-o', out/'registry-references', *flags, '-l:libbpf.so.1', '-lelf', '-lz'])
    run([out/'registry-references', out/'fixture.bc', out/'fixture.o'])
    run([out/'registry-references', out/'null.bc', out/'null.o'])
    run(['clang++', '-O1', Path(__file__).with_name('test_key_write_destinations.cpp'),
         '-I', Path(__file__).resolve().parents[3]/'kernel/tools/lib',
         '-o', out/'key-write-destinations', *flags, '-l:libbpf.so.1', '-lelf', '-lz'])
    run([out/'key-write-destinations', out/'fixture.bc', out/'fixture.o'])
    # A candidate may denote another binding; dictionary names must follow
    # the same replacement as the target metadata. Empty sets stay empty.
    (out/'reference-variants.c').write_text(fixture.read_text()+'''
void install_binding_reference(void) {
    __static_call_update(&__SCK__sample, __SCT__sample, __SCT__same);
}
extern long __SCT__empty(long);
struct static_call_key __SCK__empty = { 0, 1 };
long empty_caller(long value) { return __SCT__empty(value); }
''')
    run(['clang','-O1','-g','-emit-llvm','-c',out/'reference-variants.c','-o',out/'reference-variants.bc'])
    run(['clang','-target','bpf','-O1','-g','-c',out/'reference-variants.c','-o',out/'reference-variants.o'])
    run([out/'registry-references',out/'reference-variants.bc',out/'reference-variants.o'])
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
    # Every source mutation of a key's function cell is a producer. Atomic
    # success is conditional; partial/opaque writes cannot certify a set.
    mutations={
        'exchange': ('__atomic_exchange_n(&__SCK__same.func,(void *)target_add,__ATOMIC_SEQ_CST);',
                     {'target_add','target_xor'},False,True),
        'compare': ('void *old=(void *)target_xor; __atomic_compare_exchange_n(&__SCK__same.func,&old,(void *)target_add,0,__ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST);',
                    {'target_add','target_xor'},False,True),
        'partial': ('((unsigned char *)&__SCK__same.func)[4]=7;',{'target_xor'},False,False),
        'partial-zero': ('((unsigned char *)&__SCK__same.func)[4]=0;',{'target_xor'},False,False),
        'clear': ('__builtin_memset(&__SCK__same,0,sizeof(__SCK__same));',{'target_xor'},True,False),
        'partial-clear': ('__builtin_memset(&__SCK__same,0,4);',{'target_xor'},False,False),
        'copy': ('__builtin_memcpy(&__SCK__same,&fixed_key,sizeof(fixed_key));',
                 {'target_add','target_xor'},False,True),
        'mutable-copy': ('__builtin_memcpy(&__SCK__same,&__SCK__sample,sizeof(__SCK__sample));',
                         {'target_xor'},False,False),
        'metadata': ('__SCK__same.type=7;',{'target_xor'},False,True),
        'zero-copy': ('__builtin_memset(&__SCK__same,0,0);',{'target_xor'},False,True),
        'dynamic': ('((volatile unsigned char *)&__SCK__same)[index]=0;',{'target_xor'},False,False),
        'unknown-clear': ('__builtin_memset(&__SCK__same,0,index);',{'target_xor'},False,False),
        'formal-metadata': ('key->type=7;',{'target_xor'},False,False),
        'formal-target': ('key->func=(void *)target_add;',{'target_add','target_xor'},False,False),
        'arithmetic': ('__atomic_fetch_xor((unsigned long *)&__SCK__same.func,3,__ATOMIC_SEQ_CST);',
                       {'target_xor'},False,False),
        'crossing': ('*(volatile unsigned long *)((unsigned char *)&__SCK__same.func+4)=0;',
                     {'target_xor'},False,False),
        'encoded-dynamic': ('*(void **)((unsigned long)&__SCK__same+index)=(void *)target_add;',
                            {'target_add','target_xor'},False,False),
        'mixed': ('void **slot=index ? &__SCK__same.func : &__SCK__sample.func; *slot=(void *)target_add;',
                  {'target_add','target_xor'},False,False),
        'shifted': ('shifted((struct static_call_key *)((char *)&__SCK__same+8)); shifted((struct static_call_key *)((char *)&__SCK__sample+8));',
                    {'target_add','target_xor'},False,True),
        'metadata-overrun': ('__builtin_memset((char *)&__SCK__same+8,0,16);',
                             {'target_xor'},False,False),
    }
    for name,(mutation,targets,nullable,complete) in mutations.items():
        stem='key-mutation-'+name
        code=fixture.read_text()+'\nconst struct static_call_key fixed_key={target_add,1};\n'
        if name=='shifted':
            code+='static __attribute__((noinline)) void shifted(struct static_call_key *p){*(void **)((char *)p-8)=(void *)target_add;}\n'
        code+='void mutate(struct static_call_key *key,unsigned long index){'+mutation+'}\n'
        (out/(stem+'.c')).write_text(code)
        # Keep the immutable copy intrinsic intact rather than testing an
        # optimizer-folded pointer store as a byte-transfer producer.
        frontend=['-Xclang','-disable-llvm-passes'] if name=='copy' else []
        run(['clang','-O1','-g',*frontend,'-emit-llvm','-c',out/(stem+'.c'),'-o',out/(stem+'.bc')])
        descriptor=out/(stem+'.c')
        if name=='unknown-clear':
            # BPF codegen cannot expand a variable memset. Discovery needs
            # its real IR, while BTF describes the unchanged types/prototype.
            descriptor=out/(stem+'-types.c')
            descriptor.write_text(code.replace(mutation,'(void)key; (void)index;'))
        run(['clang','-target','bpf','-O1','-g','-c',descriptor,'-o',out/(stem+'.o')])
        mutation_env={**env,'EBPFOS_STATIC_CALL_BTF':str(out/(stem+'.o')),
                      'EBPFOS_STATIC_CALL_OUT':str(out/(stem+'-discovery.json')),
                      'EBPFOS_STATIC_BINDINGS_OUT':str(out/(stem+'-bindings.json'))}
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-static-call-discovery,verify',out/(stem+'.bc'),'-o',out/(stem+'-observed.bc')],env=mutation_env)
        direct={r['key']:r for r in json.loads((out/(stem+'-discovery.json')).read_text())['bindings']}['__SCK__same']
        assert {r['function'] for r in direct['known_targets']}==targets,(name,direct)
        assert direct['allows_null']==nullable,(name,direct)
        if name=='copy':assert any(r['kind']=='call' for r in direct['memory_writes']),direct
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-static-call-lower,verify',out/(stem+'.bc'),'-o',out/(stem+'-lowered.bc')],env=mutation_env)
        selected={r['key']:r for r in json.loads((out/(stem+'-bindings.json')).read_text())['bindings']}['__SCK__same']
        assert set(selected['targets'])==targets and selected['nullable']==nullable,(name,selected)
        assert selected['complete']==complete,(name,selected)
        # Non-void NULL is unavailable even though its source value is known.
        assert bool(direct['unknown'])==(not complete and not nullable),(name,direct)
    print('Key mutation producers: atomic targets, full clears/copies, partial/unknown refusals and disjoint metadata controls: pass')
    run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-static-call-lower,verify', out/'fixture.bc',
         '-o', out/'lowered.bc'], env=env)
    run(['llvm-dis', out/'lowered.bc', '-o', out/'lowered.ll'])
    lowered=(out/'lowered.ll').read_text()
    assert '@sample_reference = ' in lowered and 'ptr @__ebpfos_bound_sample' in lowered
    # Definitions and exclusion metadata retain the source symbol spelling;
    # executable calls, returned values and updater arguments use the entry.
    reference=body(lowered,'reference')
    assert 'ret ptr @__ebpfos_bound_sample' in reference
    assert 'ptr @__SCT__sample' not in lowered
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
        assert entry['declaration'] and not entry['indirect_sites']
        assert entry['callees'] == ['target_add', 'target_xor']
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[3]/'experiments/m2-busybox-set'))
        from closure_analysis import admitted_closures, configured_barriers
        pilot = {'compiled_source_functions': ['caller', 'target_add', 'target_xor'],
                 'admitted_source_functions': ['caller', 'target_add', 'target_xor'],
                 'external_native_dependencies': [], 'unresolved_indirect_calls': 0}
        # Candidate bodies do not prove a binding declaration's missing body.
        assert 'caller' not in admitted_closures(records, [pilot])
        pilot['admitted_source_functions'].remove('target_xor')
        assert 'caller' not in admitted_closures(records, [pilot])
        assert configured_barriers(records, ['caller', 'open_caller']) == {
            'caller': 'closure_reaches_unavailable_body',
            'open_caller': 'closure_reaches_unavailable_body'}
        assert records['__ebpfos_bound_open']['indirect_sites'] == 1
        if args.splitter:
            run([args.splitter.resolve(), '--input', out/'lowered.bc', '--out', out/'units', '--closure'])
            import csv
            rows = list(csv.DictReader((out/'units/functions.tsv').open(), delimiter='\t'))
            unit = next(r['unit'] for r in rows if r['function'] == 'caller')
            extracted = graph(unit)
            assert all(not extracted[f]['declaration'] for f in ('caller', 'target_add', 'target_xor'))
        print('M2 graph retains both dependencies and an open target edge; product closure extraction: pass')
    (out/'selection.json').write_text(json.dumps({'__SCK__sample': 'target_xor', '__SCK__same': 'target_xor'}))
    run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-static-call-bind,verify', out/'lowered.bc',
         '-o', out/'bound.bc'], env={**env, 'EBPFOS_STATIC_CALL_SELECTION': str(out/'selection.json')})
    run(['llvm-dis', out/'bound.bc', '-o', out/'bound.ll'])
    bound=(out/'bound.ll').read_text()
    entry=body(bound,'__ebpfos_bound_sample')
    assert 'call i64 @target_xor(' in entry
    assert 'ret ptr @__ebpfos_bound_sample' in bound
    assert 'call i64 @target_xor(' in body(bound,'__ebpfos_bound_same')
    assert 'ptr @__ebpfos_bound_same' in bound
    assert 'ptr @__SCT__same' not in bound
    if args.census:
        published=graph(out/'bound.bc')
        assert not published['__ebpfos_bound_sample']['declaration']
        published_proof={**pilot,'admitted_source_functions':pilot['compiled_source_functions']}
        assert 'caller' in admitted_closures(published,[published_proof])
    # An indirect analysis after lowering recovers the entry's source BTF
    # contract, rather than looking for a generated FUNC in native BTF.
    run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-indirect-discovery,verify', out/'lowered.bc',
         '-disable-output'], env={**env, 'EBPFOS_INDIRECT_OUT': str(out/'reference-fields.json')})
    fields=json.loads((out/'reference-fields.json').read_text())['fields']
    field=next(row for row in fields if row['name']=='struct binding_reference.call')
    assert {row['function'] for row in field['targets']} == {
        '__ebpfos_bound_sample','__ebpfos_bound_same'}
    assert all(row['btf_compatible'] for row in field['targets'])
    # Rebinding keeps the address-bearing entry and changes its direct body.
    (out/'selection.json').write_text(json.dumps({'__SCK__sample': 'target_add'}))
    run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-static-call-bind,verify', out/'bound.bc',
         '-o', out/'rebound.bc'], env={**env, 'EBPFOS_STATIC_CALL_SELECTION': str(out/'selection.json')})
    run(['llvm-dis', out/'rebound.bc', '-o', out/'rebound.ll'])
    rebound=(out/'rebound.ll').read_text()
    entry=body(rebound,'__ebpfos_bound_sample')
    assert 'call i64 @target_add(' in entry and 'call i64 @target_xor(' not in entry
    assert 'ret ptr @__ebpfos_bound_sample' in rebound
    caller=body(rebound,'caller')
    assert 'call i64 @target_add(' in caller and 'call i64 @target_xor(' not in caller
    assert '!ebpfos.binding ' in next(line for line in rebound.splitlines()
                                    if line.startswith('define ') and '@__ebpfos_bound_sample(' in line)
    (out/'selection.json').write_text(json.dumps({'__SCK__sample': 'target_xor'}))
    run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-static-call-bind,verify', out/'rebound.bc',
         '-o', out/'republished.bc'], env={**env, 'EBPFOS_STATIC_CALL_SELECTION': str(out/'selection.json')})
    run(['llvm-dis', out/'republished.bc', '-o', out/'republished.ll'])
    republished=(out/'republished.ll').read_text()
    assert 'call i64 @target_xor(' in body(republished,'__ebpfos_bound_sample')
    assert 'call i64 @target_xor(' in body(republished,'caller')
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
    assert {'parameter_flow', 'unattributed_memory_writes'} <= set(table['unknown'])
    origins = table['update_sites'][0]['value']['origins']
    assert {o['object'] for o in origins if o['kind'] == 'field_initializer'} == {'first', 'second'}
    assert {'store_field', 'store_argument', 'store_other_object'} <= {
        o['function'] for o in origins if o['kind'] == 'field_store'}
    assert any(o['kind'] == 'field_store' and o['value'] == '@field_argument'
               for o in origins), 'optimized field writer omitted'
    origins = table['update_effects'][0]['value']['origins']
    assert any(o['kind'] == 'field_effect' and o['name'] == 'struct operations.run'
               for o in origins), 'typed source effect missing'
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
    for flag in ('KEY_MIXED_CONTROL','KEY_STORE_CONTROL','KEY_PRIVATE_CONTROL','KEY_WEAK_CONTROL'):
        stem=flag.lower()
        run(['clang','-O1','-g','-D'+flag,'-emit-llvm','-c',effect_fixture,'-o',out/(stem+'.bc')])
        run(['clang','-target','bpf','-O1','-g','-D'+flag,'-c',effect_fixture,'-o',out/(stem+'.o')])
        key_env={**env,'EBPFOS_STATIC_CALL_BTF':str(out/(stem+'.o')),
                 'EBPFOS_STATIC_CALL_OUT':str(out/(stem+'.json')),
                 'EBPFOS_STATIC_BINDINGS_OUT':str(out/(stem+'-bindings.json'))}
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-static-call-discovery,verify',
             out/(stem+'.bc'),'-disable-output'],env=key_env)
        report=json.loads((out/(stem+'.json')).read_text())
        rows={r['key']:r for r in report['bindings']}
        if flag=='KEY_MIXED_CONTROL':
            unknown=report['unassociated_updates'][0]['destination']
            assert unknown['known_keys']==['__SCK__red'] and not unknown['closed']
            assert 'parameter_key_flow' in unknown['unknown']
        elif flag!='KEY_WEAK_CONTROL':
            assert {r['function'] for r in rows['__SCK__blue']['known_targets']}=={'blue_target','red_target'}
        if flag=='KEY_STORE_CONTROL':
            unknown=report['unassociated_updates'][0]['destination']
            assert set(unknown['known_keys'])=={'__SCK__red','__SCK__blue'}
            assert not unknown['closed'] and 'mutable_key_memory' in unknown['unknown']
        if flag=='KEY_WEAK_CONTROL':
            assert 'mutable_key_memory' in report['unassociated_updates'][0]['destination']['unknown']
        if flag=='KEY_PRIVATE_CONTROL':
            assert not report['unassociated_updates'] and all(not r['unknown'] for r in rows.values())
        else:
            assert all('unassociated_update_sites' in r['unknown'] for r in rows.values())
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-static-call-lower,verify',
             out/(stem+'.bc'),'-o',out/(stem+'-lowered.bc')],env=key_env)
        entries=json.loads((out/(stem+'-bindings.json')).read_text())['bindings']
        assert all(r['complete']==(flag=='KEY_PRIVATE_CONTROL') for r in entries)
        selection=out/(stem+'-selection.json')
        selection.write_text(json.dumps({'__SCK__blue':'red_target' if flag=='KEY_PRIVATE_CONTROL' else 'blue_target'}))
        result=subprocess.run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
            '-passes=ebpfos-static-call-bind,verify',str(out/(stem+'-lowered.bc')),'-disable-output'],
            env={**key_env,'EBPFOS_STATIC_CALL_SELECTION':str(selection)},stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        (out/(stem+'-selection.log')).write_bytes(result.stderr)
        assert (result.returncode==0)==(flag=='KEY_PRIVATE_CONTROL')
    print('Mixed/externally writable key destinations stay open; private nonescaping key slots include every stored key: pass')
    # Assembly can acquire a private slot by its source symbol without an
    # LLVM operand. Retain the known IR keys and the unindexed writer too.
    run(['clang','-O1','-g','-DKEY_HIDDEN_CONTROL','-emit-llvm','-c',effect_fixture,'-o',out/'hidden-key.bc'])
    run(['clang','-target','bpf','-O1','-g','-DKEY_HIDDEN_CONTROL','-c',effect_fixture,'-o',out/'hidden-key.o'])
    run(['llvm-dis',out/'hidden-key.bc','-o',out/'hidden-key.ll'])
    hidden_text=(out/'hidden-key.ll').read_text()
    assert '@destination_slot = internal' in hidden_text
    hidden_env={**env,'EBPFOS_STATIC_CALL_BTF':str(out/'hidden-key.o')}
    hidden_env.pop('EBPFOS_SOURCE_ELF',None)
    # Validate symbolic writes with the native assembler; these controls are
    # neither assembled for BPF nor executed as a fixture implementation.
    for kind in ('module','inline'):
        if kind=='module':
            triple=next(line for line in hidden_text.splitlines() if line.startswith('target triple'))
            text=hidden_text.replace(triple,triple+'\nmodule asm "movq $__SCK__outside, destination_slot(%rip)"')
        else:
            text=hidden_text
            definition=next(line for line in text.splitlines() if line.startswith('define ') and '@private_destination(' in line)
            text=text.replace(definition,definition+'\n  call void asm sideeffect "movq $$__SCK__outside, destination_slot(%rip)", "~{memory}"()')
        source=out/(kind+'-hidden-key.ll');source.write_text(text)
        run(['clang','-c',source,'-o',out/(kind+'-hidden-key-native.o')])
        report=out/(kind+'-hidden-key.json')
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-static-call-discovery,verify',
             source,'-disable-output'],env={**hidden_env,'EBPFOS_STATIC_CALL_OUT':str(report)})
        rows=json.loads(report.read_text())
        destination=next(r['destination'] for r in rows['unassociated_updates'] if r['function']=='private_destination')
        assert set(destination['known_keys'])=={'__SCK__red','__SCK__blue'}
        assert 'unindexed_assembly_key_write' in destination['unknown'] and not destination['closed']
        assert all('unassociated_update_sites' in r['unknown'] for r in rows['bindings'])
        lowered=out/(kind+'-hidden-key.bc');bindings=out/(kind+'-hidden-bindings.json')
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-static-call-lower,verify',
             source,'-o',lowered],env={**hidden_env,'EBPFOS_STATIC_BINDINGS_OUT':str(bindings)})
        assert all(not r['complete'] for r in json.loads(bindings.read_text())['bindings'])
        selection=out/(kind+'-hidden-selection.json');selection.write_text(json.dumps({'__SCK__outside':'blue_target'}))
        rejected=subprocess.run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
            '-passes=ebpfos-static-call-bind,verify',str(lowered),'-disable-output'],
            env={**hidden_env,'EBPFOS_STATIC_CALL_SELECTION':str(selection)},stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        (out/(kind+'-hidden-selection.log')).write_bytes(rejected.stderr)
        assert rejected.returncode!=0
    print('Symbolic module/inline assembly writers keep private update destinations open without dropping known keys: pass')
    for stem in ('constant_effect_fixture','mutable_effect_fixture'):
        fixture=Path(__file__).with_name(stem+'.c')
        run(['clang','-O1','-g','-emit-llvm','-c',fixture,'-o',out/(stem+'.bc')])
        run(['clang','-target','bpf','-O1','-g','-c',fixture,'-o',out/(stem+'.o')])
        new_env={**env,'EBPFOS_STATIC_CALL_BTF':str(out/(stem+'.o')),
                 'EBPFOS_STATIC_CALL_OUT':str(out/(stem+'.json'))}
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-static-call-discovery,verify',
             out/(stem+'.bc'),'-disable-output'],env=new_env)
        report=json.loads((out/(stem+'.json')).read_text())
        rows={r['key']:r for r in report['bindings']}
        if stem=='constant_effect_fixture':
            assert all(r['destination_closed'] and not r['effect_ledger_closed'] for r in report['registration_effects'])
            assert {r['tracepoint'] for r in report['registration_effects']}=={'red_tracepoint','blue_tracepoint'}
            for row in rows.values():
                assert all(r['btf_prototype_matches'] and r['ir_prototype_matches'] for r in row['known_targets'])
                for site in row['probe_registration_sites']:
                    shared=report['registration_effects'][site['registration_effect']]
                    assert shared['probe']['known_functions']==site['probe']['known_functions']
        else:
            assert all(not r['destination_closed'] for r in report['registration_effects'])
        for key,target in [('__SCK__red','red_target'),('__SCK__blue','blue_target')]:
            if stem=='constant_effect_fixture':
                assert not rows[key]['unknown']
                assert {r['function'] for r in rows[key]['known_targets']}=={target}
                assert rows[key]['probe_registration_sites']
                assert all(r['probe']['known_functions']==[target] for r in rows[key]['probe_registration_sites'])
                assert any(r['interface']=='tracepoint_probe_register_prio_may_exist' for r in rows[key]['probe_registration_sites'])
            else:
                assert 'dynamic_tracepoint_registration' in rows[key]['unknown']
        if stem=='constant_effect_fixture':
            run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-static-call-lower,verify',
                 out/(stem+'.bc'),'-o',out/(stem+'-lowered.bc')],env=new_env)
            if args.census:
                new_graph=graph(out/(stem+'-lowered.bc'))
                assert new_graph['__ebpfos_bound_red']['callees']==['red_target']
                assert new_graph['__ebpfos_bound_blue']['callees']==['blue_target']
    print('Constant descriptor projections preserve paired tracepoints/probes; mutable descriptors stay open: pass')
    fixture=Path(__file__).with_name('paired_field_fixture.c')
    run(['clang','-O1','-g','-emit-llvm','-c',fixture,'-o',out/'paired.bc'])
    run(['clang','-target','bpf','-O1','-g','-c',fixture,'-o',out/'paired.o'])
    paired_env={**env,'EBPFOS_STATIC_CALL_BTF':str(out/'paired.o'),
                'EBPFOS_STATIC_CALL_OUT':str(out/'paired.json')}
    run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-static-call-discovery,verify',
         out/'paired.bc','-disable-output'],env=paired_env)
    rows={r['key']:r for r in json.loads((out/'paired.json').read_text())['bindings']}
    for key,expected in [('__SCK__red',{'red_target','red_stored'}),('__SCK__blue',{'blue_target','blue_stored'})]:
        assert {r['function'] for r in rows[key]['known_targets']}==expected
        assert 'unattributed_memory_writes' in rows[key]['unknown']
        assert {e['function'] for e in rows[key]['update_effects']}=={'update_from','update_described','update_given'}
    print('Mutable callback initializers/stores remain paired to actual objects; binding stays open: pass')
    for flag in ('DESCRIPTOR_KEY_STORE','DESCRIPTOR_UNKNOWN_STORE','DESCRIPTOR_KEY_COPY',
                 'DESCRIPTOR_PARTIAL_KEY_WRITE','DESCRIPTOR_ATOMIC_KEY_WRITE','DESCRIPTOR_OTHER_FIELD_WRITE'):
        stem=flag.lower()
        run(['clang','-O1','-g','-D'+flag,'-emit-llvm','-c',fixture,'-o',out/(stem+'.bc')])
        run(['clang','-target','bpf','-O1','-g','-D'+flag,'-c',fixture,'-o',out/(stem+'.o')])
        stored_env={**paired_env,'EBPFOS_STATIC_CALL_BTF':str(out/(stem+'.o')),
                    'EBPFOS_STATIC_CALL_OUT':str(out/(stem+'.json'))}
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-static-call-discovery,verify',out/(stem+'.bc'),'-disable-output'],env=stored_env)
        stored={r['key']:r for r in json.loads((out/(stem+'.json')).read_text())['bindings']}
        red={r['function'] for r in stored['__SCK__red']['known_targets']}
        assert {'red_target','red_stored'}<=red
        if flag in ('DESCRIPTOR_KEY_STORE','DESCRIPTOR_KEY_COPY',
                 'DESCRIPTOR_PARTIAL_KEY_WRITE','DESCRIPTOR_ATOMIC_KEY_WRITE'):
            assert 'blue_target' in red, 'a key store lost its residual callback domain'
        for key in ('__SCK__red','__SCK__blue'):
            assert 'unassociated_update_sites' in stored[key]['unknown']
            assert 'unattributed_memory_writes' in stored[key]['unknown']
        if flag=='DESCRIPTOR_OTHER_FIELD_WRITE':
            assert 'blue_target' not in red, 'a write to another field destroyed the key/value pairing'
            assert 'red_stored' in {r['function'] for r in stored['__SCK__blue']['known_targets']}
        if flag=='DESCRIPTOR_UNKNOWN_STORE':
            assert 'parameter_flow' in stored['__SCK__red']['unknown']
    print('Initialized key/value reads stay paired; key stores and unknown public inputs remain open: pass')
    for flag in ('BASE','REGISTRATION_ERASED_PROBE','REGISTRATION_ERASED_PROBE_STORE',
                 'REGISTRATION_CONST_OBJECTS','REGISTRATION_TP_STORE','REGISTRATION_CLASS_STORE',
                 'REGISTRATION_CLASS_COPY','REGISTRATION_UNKNOWN_STORE',
                 'REGISTRATION_TP_COPY','REGISTRATION_PARTIAL_TP','REGISTRATION_ATOMIC_TP'):
        stem='registration-'+flag.lower()
        flags=['-DREGISTRATION_PAIR_CONTROL']+([] if flag=='BASE' else ['-D'+flag])
        run(['clang','-O1','-g',*flags,'-emit-llvm','-c',fixture,'-o',out/(stem+'.bc')])
        run(['clang','-target','bpf','-O1','-g',*flags,'-c',fixture,'-o',out/(stem+'.o')])
        registration_env={**paired_env,'EBPFOS_STATIC_CALL_BTF':str(out/(stem+'.o')),
                          'EBPFOS_STATIC_CALL_OUT':str(out/(stem+'.json')),
                          'EBPFOS_STATIC_BINDINGS_OUT':str(out/(stem+'-bindings.json'))}
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-static-call-discovery,ebpfos-static-call-lower,verify',
             out/(stem+'.bc'),'-o',out/(stem+'-lowered.bc')],env=registration_env)
        report=json.loads((out/(stem+'.json')).read_text())
        rows={r['key']:r for r in report['bindings']}
        probes={key:{r['function'] for r in row['known_targets']}&{'red_probe','blue_probe'}
                for key,row in rows.items()}
        assert 'red_probe' in probes['__SCK__red'] and 'blue_probe' in probes['__SCK__blue']
        if flag in ('BASE','REGISTRATION_ERASED_PROBE','REGISTRATION_CONST_OBJECTS'):
            assert probes=={'__SCK__red':{'red_probe'},'__SCK__blue':{'blue_probe'}}
        if flag in ('REGISTRATION_ERASED_PROBE_STORE','REGISTRATION_TP_STORE','REGISTRATION_CLASS_STORE',
                    'REGISTRATION_CLASS_COPY','REGISTRATION_TP_COPY',
                    'REGISTRATION_PARTIAL_TP','REGISTRATION_ATOMIC_TP'):
            assert 'blue_probe' in probes['__SCK__red'], 'a destination or class write lost its callback domain'
        if flag=='REGISTRATION_ERASED_PROBE_STORE':
            assert any(origin.get('kind')=='field_store' and origin.get('function')=='change_erased_probe'
                       for registration in report['registration_effects']
                       if registration.get('source_object')=='red_event'
                       for origin in registration['probe']['origins'])
        for row in rows.values():
            assert 'dynamic_tracepoint_registration' in row['unknown']
            assert all(t['btf_prototype_matches'] and t['ir_prototype_matches'] for t in row['known_targets'])
        assert all(not r['destination_closed'] and not r['effect_ledger_closed']
                   for r in report['registration_effects'])
        bindings=json.loads((out/(stem+'-bindings.json')).read_text())['bindings']
        assert all(not r['complete'] for r in bindings)
        selection=out/(stem+'-selection.json');selection.write_text(json.dumps({'__SCK__red':'red_probe'}))
        result=subprocess.run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
            '-passes=ebpfos-static-call-bind,verify',str(out/(stem+'-lowered.bc')),'-disable-output'],
            env={**registration_env,'EBPFOS_STATIC_CALL_SELECTION':str(selection)},
            stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        (out/(stem+'-selection.log')).write_bytes(result.stderr)
        assert result.returncode!=0, 'an incomplete registration set became selectable'
    print('Registration descriptor/object reads retain paired probes and residual writes; all mutable sets stay open: pass')
    # Reuse the source image and its BTF: a complete native record copy must
    # contribute to static updates just as it contributes to indirect calls.
    ir=subprocess.check_output(['llvm-dis',str(out/'paired.bc'),'-o','-']).decode()
    ir+='''
declare void @llvm.memcpy.p0.p0.i64(ptr nocapture writeonly, ptr nocapture readonly, i64, i1 immarg)
define void @copy_records() {
  call void @llvm.memcpy.p0.p0.i64(ptr @blue, ptr @red, i64 8, i1 false)
  ret void
}
'''
    (out/'paired-copy.ll').write_text(ir)
    run(['llvm-as',out/'paired-copy.ll','-o',out/'paired-copy.bc'])
    copy_env={**paired_env,'EBPFOS_STATIC_CALL_OUT':str(out/'paired-copy.json'),
              'EBPFOS_STATIC_BINDINGS_OUT':str(out/'paired-copy-bindings.json')}
    run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-static-call-discovery,ebpfos-static-call-lower,verify',
         out/'paired-copy.bc','-o',out/'paired-copy-lowered.bc'],env=copy_env)
    copied={r['key']:r for r in json.loads((out/'paired-copy.json').read_text())['bindings']}
    assert {r['function'] for r in copied['__SCK__red']['known_targets']}=={'red_target','red_stored'}
    assert {r['function'] for r in copied['__SCK__blue']['known_targets']}=={
        'blue_target','blue_stored','red_target','red_stored'}
    bindings={r['key']:r for r in json.loads((out/'paired-copy-bindings.json').read_text())['bindings']}
    assert set(bindings['__SCK__blue']['targets'])=={'blue_target','blue_stored','red_target','red_stored'}
    assert not bindings['__SCK__blue']['complete']
    assert 'unattributed_memory_writes' in copied['__SCK__blue']['unknown']
    print('Static update uses copied source field effects; unknown writers remain open: pass')
    fixture=Path(__file__).with_name('subobject_fixture.c')
    run(['clang','-O1','-g','-emit-llvm','-c',fixture,'-o',out/'subobjects.bc'])
    run(['clang','-target','bpf','-O1','-g','-c',fixture,'-o',out/'subobjects.o'])
    sub_env={**env,'EBPFOS_STATIC_CALL_BTF':str(out/'subobjects.o'),
             'EBPFOS_STATIC_CALL_OUT':str(out/'subobjects.json')}
    run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-static-call-discovery,verify',
         out/'subobjects.bc','-disable-output'],env=sub_env)
    row=json.loads((out/'subobjects.json').read_text())['bindings'][0]
    assert {r['function'] for r in row['known_targets']}=={'first_target','second_target','stored_target'}
    assert 'unattributed_memory_writes' in row['unknown']
    print('Nested record/union initializer leaves and nested source stores retained: pass')

if __name__ == '__main__':
    main()
