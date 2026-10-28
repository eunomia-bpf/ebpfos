from tests.compiler.ir import assert_same_ir
from tests.compiler.run_case import helper_command
#!/usr/bin/env python3
"""Compiler controls; execution is separately recorded by the KVM runner."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--census', type=Path)
    p.add_argument('--subprograms', type=Path)
    p.add_argument('--splitter', type=Path)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    out = args.out.resolve()
    here = Path(__file__).resolve().parent
    def run(argv, **kwargs):
        subprocess.run(helper_command(list(map(str, argv))), check=True, **kwargs)
    run(['python3', here/'test_callback_assembly.py', '--plugin', args.plugin,
         '--out', out/'callback-assembly'])
    def discover(stem):
        # Exercise this pass before LLVM's own callback specialization.
        flags=['-mllvm','-funcspec-max-iters=0']
        run(['clang', '-O1', '-g', *flags, '-emit-llvm', '-c', here/(stem+'.c'), '-o', out/(stem+'.bc')])
        run(['clang', '-target', 'bpf', '-O1', '-g', *flags, '-c', here/(stem+'.c'), '-o', out/(stem+'.o')])
        env = {**os.environ, 'EBPFOS_STATIC_CALL_BTF': str(out/(stem+'.o')),
               'EBPFOS_INDIRECT_OUT': str(out/(stem+'.json'))}
        run(['opt', '-passes=verify', out/(stem+'.bc'), '-o', out/'before.bc'])
        run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-indirect-discovery,verify', out/(stem+'.bc'), '-o', out/'after.bc'], env=env)
        assert assert_same_ir(out/'before.bc', out/'after.bc') is None
        return json.loads((out/(stem+'.json')).read_text())
    guarded = discover('guarded_copy_fixture')
    guarded_fields = {r['name']: r for r in guarded['fields']}
    for record, nullable in [('input_ops', True), ('guarded_ops', False),
                             ('unguarded_ops', True), ('mixed_ops', True),
                             ('wrong_guard_ops', True), ('reloaded_ops', True)]:
        field = guarded_fields['struct '+record+'.run']
        assert field['closed'] and field['nullable'] == nullable, (record, field)
        expected = {'guarded_add'} if record == 'input_ops' else {'guarded_add', 'guarded_xor'}
        assert {r['function'] for r in field['targets']} == expected
    unknown = guarded_fields['struct unknown_guarded_ops.run']
    assert not unknown['nullable'] and 'parameter_flow' in unknown['unknown']
    assert {r['function'] for r in unknown['targets']} == {'guarded_add', 'guarded_xor'}
    data = discover('fixture')
    # A sixth callback argument remains a refusal; five must retain both real
    # targets without introducing a six-formal dispatcher into the object.
    run(['clang','-O1','-g','-DOPS_SIX_ARGUMENTS','-mllvm','-funcspec-max-iters=0','-emit-llvm','-c',here/'argument_fixture.c',
         '-o',out/'six-argument.bc'])
    # Host DWARF/BTF retains this source prototype without asking the BPF
    # backend to emit the intentionally unsupported six-register call first.
    run(['clang','-O1','-g','-DOPS_SIX_ARGUMENTS','-mllvm','-funcspec-max-iters=0','-c',here/'argument_fixture.c',
         '-o',out/'six-argument.o'])
    run(['pahole','-J',out/'six-argument.o'])
    run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-indirect-lower,verify',
         out/'six-argument.bc','-disable-output'],env={**os.environ,
         'EBPFOS_STATIC_CALL_BTF':str(out/'six-argument.o'),
         'EBPFOS_FIELD_BINDINGS_OUT':str(out/'six-argument.json')})
    six=json.loads((out/'six-argument.json').read_text())
    refusal=next(row for row in six['unresolved_calls'] if row['function']=='invoke')
    assert refusal['unknown']==['unsupported_dispatch_abi_or_representation']
    assert not six['fields']
    flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags', '--libs',
        'core', 'analysis', 'passes', 'transformutils', 'irreader', 'mc', 'mcparser', 'x86'], text=True).split()
    run(['clang++', '-O1', here/'test_asm_memory_effects.cpp', '-o', out/'asm-memory-effects', *flags])
    run([out/'asm-memory-effects'])
    # Use the same source tables to check an assembly observer, writer and
    # undecoded bytes. No assembly is removed or translated by this pass.
    for kind,assembly in [('read','movq (%rax), %rbx'),
                          ('write','movq %rax, (%rbx)'),('bytes','.byte 0x90'),
                          ('bound-read','movq ($0), %rbx'),
                          ('bound-write','movq %rbx, ($0)'),
                          ('unclobbered-write','movq %rbx, ($0)'),('register','testq $0, $0')]:
        bound=kind in {'bound-read','bound-write','unclobbered-write','register'}
        (out/(kind+'-effect.ll')).write_text(
            'target triple = "x86_64-pc-linux-gnu"\n'
            'define void @assembly_effect(ptr %address) {\n'
            '  call void asm sideeffect "'+assembly+'", "'+
            ('r,' if bound else '')+'~{rbx},'+('' if kind=='unclobbered-write' else '~{memory},')+
            '~{cc}"('+('ptr %address' if bound else '')+')\n'
            '  ret void\n}\n')
        run(['llvm-as',out/(kind+'-effect.ll'),'-o',out/(kind+'-effect.bc')])
        run(['llvm-link',out/'fixture.bc',out/(kind+'-effect.bc'),'-o',out/(kind+'-tables.bc')])
        env={**os.environ,'EBPFOS_STATIC_CALL_BTF':str(out/'fixture.o'),
             'EBPFOS_FIELD_BINDINGS_OUT':str(out/(kind+'-tables.json'))}
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-indirect-lower,verify',out/(kind+'-tables.bc'),'-disable-output'],env=env)
        effects=json.loads((out/(kind+'-tables.json')).read_text())
        entry=next(r for r in effects['fields'] if r['field']=='struct operations.run')
        assert entry['closed']==(kind in {'read','bound-read','register'})
        assert entry['encoded']==(kind=='register')
        assert bool(entry['unknown']) != entry['closed']
        assert isinstance(entry['nullable'], bool)
        counts=effects['write_effects']
        writes=counts['unattributed_write_sites']
        assert len(writes)==counts['unattributed_writes']
        assert dict(Counter(r['reason'] for r in writes))==counts['unattributed_by_reason']
        assert all(r['function'] and isinstance(r['instruction'], int) for r in writes)
        if kind in {'read','bound-read'}:
            assert counts['mc_assembly_read_only']==1
        elif kind in {'write','bound-write','unclobbered-write'}:
            assert counts['mc_assembly_writes']==1 and counts['unattributed_writes']
        elif kind=='bytes':
            assert not counts['mc_assembly_writes'] and counts['unattributed_writes']
        else:
            assert counts['mc_assembly_no_memory'] and not counts['unattributed_writes']
    # LLVM keeps conservative memory effects on named-register intrinsics for
    # ordering. These calls do not observe or overwrite callback slots. The
    # register value itself remains unknown as a call target, and ordinary
    # unavailable code still has its ordinary opaque memory effects.
    for kind in ('register-only','opaque-writer','register-target','register-store','register-observer'):
        declarations=('declare i64 @llvm.read_register.i64(metadata)\n'
                      'declare void @llvm.write_register.i64(metadata, i64)\n'
                      'declare i64 @llvm.read_volatile_register.i64(metadata)\n')
        extra=''
        if kind=='opaque-writer':
            declarations+='declare void @write_physical_register(i64)\n'
            extra='  call void @write_physical_register(i64 %value)\n'
        elif kind=='register-target':
            extra='  %callback = inttoptr i64 %value to ptr\n  %result = call i64 %callback(i64 1)\n'
        elif kind in {'register-store','register-observer'}:
            declarations+='@add_operations = external global {ptr}\n'
            if kind=='register-store':
                extra='  %callback = inttoptr i64 %value to ptr\n  store ptr %callback, ptr @add_operations\n'
            else:
                extra=('  %callback = load ptr, ptr @add_operations\n'
                       '  %address = ptrtoint ptr %callback to i64\n'
                       '  call void @llvm.write_register.i64(metadata !0, i64 %address)\n')
        (out/(kind+'.ll')).write_text(
            'target triple = "x86_64-pc-linux-gnu"\n'+declarations+
            'define void @register_effects() {\n'
            '  %value = call i64 @llvm.read_register.i64(metadata !0)\n'
            '  call void @llvm.write_register.i64(metadata !0, i64 %value)\n'
            '  %volatile = call i64 @llvm.read_volatile_register.i64(metadata !0)\n'+extra+
            '  ret void\n}\n!0 = !{!"rsp"}\n')
        run(['llvm-link',out/'fixture.bc',out/(kind+'.ll'),'-o',out/(kind+'.bc')])
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-indirect-lower,verify',out/(kind+'.bc'),'-S','-o',out/(kind+'-lowered.ll')],
            env={**os.environ,'EBPFOS_STATIC_CALL_BTF':str(out/'fixture.o'),
                 'EBPFOS_FIELD_BINDINGS_OUT':str(out/(kind+'.json'))})
        registered=json.loads((out/(kind+'.json')).read_text())
        field=next(r for r in registered['fields'] if r['field']=='struct operations.run')
        assert field['closed']==(kind in {'register-only','register-observer'}) and field['encoded']==(kind=='register-only')
        counts=registered['write_effects']
        assert counts['register_state_reads']==counts['register_state_volatile_reads']==1
        assert counts['register_state_writes']==(2 if kind=='register-observer' else 1)
        text=(out/(kind+'-lowered.ll')).read_text()
        assert 'call i64 @llvm.read_register.i64(metadata' in text
        assert 'call void @llvm.write_register.i64(metadata' in text and ', i64 %value)' in text
        assert 'call i64 @llvm.read_volatile_register.i64(metadata' in text
        if kind=='register-target':
            assert any(r['function']=='register_effects' and not r['targets'] for r in registered['unresolved_calls'])
        if kind=='register-store':
            assert any('struct operations.run' in r['fields'] and r['unknown'] for r in registered['unresolved_calls'])
    # A uniqued InlineAsm template with two immediate values must not share a
    # summary. The first call assembles a nop; the second stores to memory.
    (out/'constant-effects.ll').write_text(
        'target triple = "x86_64-pc-linux-gnu"\n'
        'define void @constant_effects() {\n'+''.join(
            '  call void asm sideeffect ".if ${0:c}\\0Amovq %rax, (%rbx)\\0A.else\\0Anop\\0A.endif", '
            '"i,~{memory}"(i64 '+str(value)+')\n' for value in (0,1))+'  ret void\n}\n')
    run(['llvm-link',out/'fixture.bc',out/'constant-effects.ll','-o',out/'constant-tables.bc'])
    run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-indirect-lower,verify',out/'constant-tables.bc','-disable-output'],
        env={**os.environ,'EBPFOS_STATIC_CALL_BTF':str(out/'fixture.o'),
             'EBPFOS_FIELD_BINDINGS_OUT':str(out/'constant-tables.json')})
    constant_effects=json.loads((out/'constant-tables.json').read_text())
    assert not next(r for r in constant_effects['fields'] if r['field']=='struct operations.run')['closed']
    assert constant_effects['write_effects']['mc_assembly_writes']==1
    run(['clang++', '-O1', here.parent/'static_calls/test_object_types.cpp',
         '-I', here.parents[2]/'kernel/tools/lib', '-o', out/'object-types', *flags,
         '-l:libbpf.so.1', '-lelf', '-lz'])
    run([out/'object-types', out/'fixture.bc', out/'fixture.o'])
    run(['clang++', '-O1', here/'test_registry_references.cpp',
         '-I', here.parents[2]/'kernel/tools/lib', '-o', out/'registry-references', *flags,
         '-l:libbpf.so.1', '-lelf', '-lz'])
    run([out/'registry-references', out/'fixture.bc', out/'fixture.o'])
    calls = {c['function']: c for c in data['calls']}
    field = calls['ops_caller']
    assert field['closed'] and field['fields'][0]['name'] == 'struct operations.run'
    assert {t['function'] for t in field['targets']} == {'target_add', 'target_xor'}
    assert field['nullable'] and all(t['btf_compatible'] and t['ir_compatible'] for t in field['targets'])
    erased=calls['erased_ops_caller']
    assert erased['closed'] and erased['fields']==field['fields']
    assert erased['targets']==field['targets'] and erased['nullable']
    record = next(r for r in data['fields'] if r['name']=='struct operations.run')
    assert not any(r['function']=='private_count' for r in data['unattributed_writes'])
    assert not any(r['function']=='compiler_barrier' for r in data['unattributed_writes'])
    assert set(record['writers']) == {'store_callback', 'stack_ops_caller'}
    constructor=next(r for r in data['callback_arguments'] if r['interface']=='store_callback')
    assert constructor['argument']==0 and constructor['source_argument']==1
    assert constructor['prototype']['id']==record['prototype']['id']
    assert set(constructor['value']['known_functions'])=={'target_add','target_xor'}
    assert all(r['btf_compatible'] for r in constructor['targets'])
    mapped=discover('mapping_fixture')
    mapped_constructor=next(r for r in mapped['callback_arguments'] if r['interface']=='constructor')
    assert mapped_constructor['argument']==0 and mapped_constructor['source_argument']==1
    assert set(mapped_constructor['value']['known_functions'])=={'add','xor_value'}
    assert mapped['calls'][0]['closed']
    stack = next(s for s in record['sources'] if s.get('function')=='stack_ops_caller')
    assert stack['value']['known_functions'] == ['target_xor'] and not stack['value']['unknown']
    assert calls['singleton_caller']['closed'] and len(calls['singleton_caller']['targets']) == 1
    linked=calls['linked_reader']
    assert linked['closed'] and linked['fields'][0]['name']=='struct linked_methods.run'
    assert {r['function'] for r in linked['targets']}=={'target_add'}
    assert calls['table_caller']['closed'] and not calls['table_caller']['fields']
    assert {r['function'] for r in calls['table_caller']['targets']}=={'target_add','target_xor'}
    assert any(r['kind']=='readonly_callback_table' for r in calls['table_caller']['value_flow']['origins'])
    for name in ('slot_caller','mutable_table_caller'):
        assert calls[name]['closed'] and not calls[name]['fields']
        assert {r['function'] for r in calls[name]['targets']}=={'target_add','target_xor'}
        assert any(r['kind']=='private_callback_storage' for r in calls[name]['value_flow']['origins'])
    copies={r['name']:r for r in data['fields'] if r['name'] in ('struct copied_operations.run','struct relay_operations.invoke')}
    assert len(copies)==2
    assert all(r['closed'] and {t['function'] for t in r['targets']}=={'target_add','target_xor'} for r in copies.values())
    assert copies['struct copied_operations.run']['dependencies'][0]['name']=='struct relay_operations.invoke'
    assert copies['struct relay_operations.invoke']['dependencies'][0]['name']=='struct copied_operations.run'
    assert calls['object_copy_caller']['closed']
    assert {r['function'] for r in calls['object_copy_caller']['targets']}=={'target_add'}
    object_source=next(r for r in data['fields'] if r['name']=='struct object_methods.run')
    assert {r['function'] for r in object_source['targets']}=={'target_add','target_xor'}
    copied_open=discover('copy_open_fixture')
    assert all(not r['closed'] and 'parameter_flow' in r['unknown'] for r in copied_open['fields'])
    objects=discover('object_copy_fixture')
    object_fields={r['name']:r for r in objects['fields']}
    assert {r['function'] for r in object_fields['struct source_methods.run']['targets']}=={'add','xor_value'}
    copied=object_fields['struct destination_methods.invoke']
    assert copied['closed'] and {r['function'] for r in copied['targets']}=={'add'}
    assert copied['dependencies'][0]['name']=='struct source_methods.run'
    copied_store=next(r for r in copied['sources'] if r['kind']=='store')
    assert copied_store['value']['known_functions']==['add']
    assert any(r.get('source_object')=='source_add' for r in copied_store['value']['origins'])
    scoped=next(r for r in objects['object_effects'] if r['source_object']=='source_add')
    assert scoped['closed'] and {r['function'] for r in scoped['targets']}=={'add'}
    assert {r['function'] for r in next(c for c in objects['calls'] if c['function']=='source_caller')['targets']}=={'add','xor_value'}
    # Bulk source assignments contribute the actual copied object's values.
    # Keep the memory operation intact and encode both callback slots together.
    for kind,intrinsic,length in [('copy','memcpy',8),('move','memmove',8),('observed','memcpy',8),
                                  ('partial','memcpy',4),('overrun','memcpy',9)]:
        (out/(kind+'-callback-copy.ll')).write_text(
            'target triple = "x86_64-pc-linux-gnu"\n'
            '@source_xor = external global {ptr}\n@destination = external global {ptr}\n'
            'declare void @llvm.'+intrinsic+'.p0.p0.i64(ptr, ptr, i64, i1 immarg)\n'
            'define void @bulk_assignment() {\n  call void @llvm.'+intrinsic+
            '.p0.p0.i64(ptr @destination, ptr @source_xor, i64 '+str(length)+', i1 false)\n  ret void\n}\n'+
            ('define ptr @observe_copy() { %value = load ptr, ptr @destination\n ret ptr %value\n}\n' if kind=='observed' else ''))
        run(['llvm-link',out/'object_copy_fixture.bc',out/(kind+'-callback-copy.ll'),
             '-o',out/(kind+'-callback-copy.bc')])
        env={**os.environ,'EBPFOS_STATIC_CALL_BTF':str(out/'object_copy_fixture.o'),
             'EBPFOS_INDIRECT_OUT':str(out/(kind+'-callback-discovery.json'))}
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-indirect-discovery,verify',out/(kind+'-callback-copy.bc'),'-disable-output'],env=env)
        copied=json.loads((out/(kind+'-callback-discovery.json')).read_text())
        entry=next(r for r in copied['fields'] if r['name']=='struct destination_methods.invoke')
        assert entry['closed']==(length==8)
        if length==8:
            assert {r['function'] for r in entry['targets']}=={'add','xor_value'}
            produced=next(r for r in entry['sources'] if r['kind']=='memory_transfer')
            assert produced['value']['known_functions']==['xor_value']
            assert any(r.get('source_object')=='source_xor' for r in produced['value']['origins'])
            env['EBPFOS_FIELD_BINDINGS_OUT']=str(out/(kind+'-callback-bindings.json'))
            run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
                 '-passes=ebpfos-indirect-lower,verify',out/(kind+'-callback-copy.bc'),
                 '-S','-o',out/(kind+'-callback-lowered.ll')],env=env)
            lowered=json.loads((out/(kind+'-callback-bindings.json')).read_text())
            entry=next(r for r in lowered['fields'] if r['field']=='struct destination_methods.invoke')
            assert entry['closed'] and entry['encoded']==(kind!='observed') and 'bulk_assignment' in entry['writers']
            source=next(r for r in lowered['fields'] if r['field']=='struct source_methods.run')
            assert source['encoded']==entry['encoded'] and 'bulk_assignment' in source['readers']
            assert lowered['write_effects']['callback_memory_transfers']==1
            text=(out/(kind+'-callback-lowered.ll')).read_text()
            assert '@llvm.'+intrinsic+'.p0.p0.i64(ptr @destination, ptr @source_xor, i64 8, i1 false)' in text
        else:
            if length<8:
                effect=next(r for r in copied['scoped_unknown_writes'] if r['reason']=='memory_intrinsic')
                assert effect['bytes']==length and {f['name'] for f in effect['fields']}=={'struct destination_methods.invoke'}
                assert 'unresolved_field_write' in entry['unknown']
            else:
                assert any(r['reason']=='memory_intrinsic' for r in copied['unattributed_writes'])
    # Zero initialization is another actual field producer. A complete clear
    # is NULL in both source-pointer and encoded-identity representations.
    for kind,length,value in [('clear',8,0),('clear-observed',8,0),
                              ('clear-partial',4,0),('clear-overrun',9,0),('clear-bits',8,1)]:
        (out/(kind+'-callback.ll')).write_text(
            'target triple = "x86_64-pc-linux-gnu"\n'
            '@destination = external global {ptr}\n'
            'declare void @llvm.memset.p0.i64(ptr, i8, i64, i1 immarg)\n'
            'define void @bulk_clear() {\n'
            '  call void @llvm.memset.p0.i64(ptr @destination, i8 '+str(value)+', i64 '+str(length)+', i1 false)\n'
            '  ret void\n}\n'+
            ('define ptr @observe_clear() { %value = load ptr, ptr @destination\n ret ptr %value\n}\n' if kind=='clear-observed' else ''))
        run(['llvm-link',out/'object_copy_fixture.bc',out/(kind+'-callback.ll'),'-o',out/(kind+'-callback.bc')])
        env={**os.environ,'EBPFOS_STATIC_CALL_BTF':str(out/'object_copy_fixture.o'),
             'EBPFOS_INDIRECT_OUT':str(out/(kind+'-callback-discovery.json'))}
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-indirect-discovery,verify',out/(kind+'-callback.bc'),'-disable-output'],env=env)
        cleared=json.loads((out/(kind+'-callback-discovery.json')).read_text())
        entry=next(r for r in cleared['fields'] if r['name']=='struct destination_methods.invoke')
        complete=length==8 and value==0
        assert entry['closed']==complete
        if complete:
            produced=next(r for r in entry['sources'] if r['kind']=='memory_clear')
            assert produced['value']['allows_null'] and not produced['value']['unknown']
            assert entry['nullable'] and 'bulk_clear' in entry['writers']
        else:
            assert not any(r['kind']=='memory_clear' for r in entry['sources'])
            if length<=8:
                effect=next(r for r in cleared['scoped_unknown_writes'] if r['reason']=='memory_intrinsic')
                assert effect['bytes']==length and {f['name'] for f in effect['fields']}=={'struct destination_methods.invoke'}
                assert 'unresolved_field_write' in entry['unknown']
            else:
                assert any(r['reason']=='memory_intrinsic' for r in cleared['unattributed_writes'])
        env['EBPFOS_FIELD_BINDINGS_OUT']=str(out/(kind+'-callback-bindings.json'))
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-indirect-lower,verify',out/(kind+'-callback.bc'),'-S','-o',out/(kind+'-callback-lowered.ll')],env=env)
        lowered=json.loads((out/(kind+'-callback-bindings.json')).read_text())
        entry=next(r for r in lowered['fields'] if r['field']=='struct destination_methods.invoke')
        assert entry['closed']==complete and entry['encoded']==(kind=='clear')
        assert lowered['write_effects']['callback_memory_clears']==int(complete)
        text=(out/(kind+'-callback-lowered.ll')).read_text()
        assert '@llvm.memset.p0.i64(ptr @destination, i8 '+str(value)+', i64 '+str(length)+', i1 false)' in text
    # Clearing one object must not add NULL to a copy of another object with
    # the same nominal field. This also exercises the source load hook used
    # by static-call update and registration summaries.
    for name,nullable in [('source_add',True),('source_xor',False)]:
        stem='clear-'+name
        (out/(stem+'.ll')).write_text(
            'target triple = "x86_64-pc-linux-gnu"\n'
            '@'+name+' = external global {ptr}\n'
            'declare void @llvm.memset.p0.i64(ptr, i8, i64, i1 immarg)\n'
            'define void @clear_source() {\n'
            '  call void @llvm.memset.p0.i64(ptr @'+name+', i8 0, i64 8, i1 false)\n  ret void\n}\n')
        run(['llvm-link',out/'object_copy_fixture.bc',out/(stem+'.ll'),'-o',out/(stem+'.bc')])
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-indirect-discovery,verify',out/(stem+'.bc'),'-disable-output'],
            env={**os.environ,'EBPFOS_STATIC_CALL_BTF':str(out/'object_copy_fixture.o'),
                 'EBPFOS_INDIRECT_OUT':str(out/(stem+'.json'))})
        scoped=json.loads((out/(stem+'.json')).read_text())
        destination=next(r for r in scoped['fields'] if r['name']=='struct destination_methods.invoke')
        assert destination['closed'] and destination['nullable']==nullable
        objects={r['source_object']:r for r in scoped['object_effects'] if r['name']=='struct source_methods.run'}
        assert objects[name]['nullable']
        assert not objects['source_xor' if name=='source_add' else 'source_add']['nullable']
    object_open=discover('object_copy_open_fixture')
    assert all(not r['closed'] and 'parameter_flow' in r['unknown'] for r in object_open['fields'])
    object_prototype=discover('object_copy_prototype_fixture')
    assert all(not r['closed'] and 'btf_prototype_mismatch' in r['unknown'] for r in object_prototype['fields'])
    run(['clang++', '-O1', here/'test_read_residences.cpp', '-o', out/'read-residences',
         '-I'+str(here.parents[2]/'kernel/tools/lib'), *flags, '-l:libbpf.so.1', '-lelf', '-lz'])
    run([out/'read-residences', out/'fixture.bc', out/'fixture.o', 'control'])
    run([out/'read-residences', out/'fixture.bc', out/'fixture.o', 'observer'])
    run([out/'read-residences', out/'object_copy_prototype_fixture.bc',
         out/'object_copy_prototype_fixture.o', 'mismatch'])
    indexed=discover('indexed_fixture')
    assert indexed['calls'] and indexed['calls'][0]['closed']
    assert indexed['calls'][0]['fields'][0]['name']=='struct methods.second'
    assert {r['function'] for r in indexed['calls'][0]['targets']}=={'second_target'}
    opened = discover('open_fixture')
    assert not opened['calls'][0]['closed'] and 'parameter_flow' in opened['calls'][0]['unknown']
    assert not next(c for c in opened['calls'] if c['function']=='table_caller')['closed']
    erased = discover('clobber_fixture')
    assert not erased['calls'][0]['closed']
    assert 'unattributed_memory_writes' in erased['calls'][0]['unknown']
    assert erased['unattributed_writes']
    # Its address escapes, but this store still names the complete native
    # scalar global. Stores through erased parameters stay unknown.
    assert not any(r['function']=='escaped_data_store' for r in erased['unattributed_writes'])
    assert any(r['function']=='erased_store' for r in erased['unattributed_writes'])
    bits = discover('integer_fixture')
    assert not bits['calls'][0]['closed']
    assert 'unattributed_memory_writes' in bits['calls'][0]['unknown']
    opaque = discover('opaque_fixture')
    assert not opaque['calls'][0]['closed']
    assert 'unattributed_memory_writes' in opaque['calls'][0]['unknown']
    assert any(r['reason']=='opaque_call_memory_effect' for r in opaque['unattributed_writes'])
    effects = discover('indirect_effect_fixture')
    assert all(not c['closed'] for c in effects['calls'])
    assert any(r['reason']=='opaque_indirect_memory_effect' for r in effects['unattributed_writes'])
    run(['llvm-as', here/'masked_store.ll', '-o', out/'masked_store.bc'])
    run(['llvm-link', out/'fixture.bc', out/'masked_store.bc', '-o', out/'masked_fixture.bc'])
    env = {**os.environ, 'EBPFOS_STATIC_CALL_BTF': str(out/'fixture.o'),
           'EBPFOS_INDIRECT_OUT': str(out/'masked_fixture.json')}
    run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-indirect-discovery,verify', out/'masked_fixture.bc', '-disable-output'], env=env)
    masked = json.loads((out/'masked_fixture.json').read_text())
    assert all(not c['closed'] for c in masked['calls'] if c['fields'])
    assert any(r['reason']=='opaque_call_memory_effect' for r in masked['unattributed_writes'])
    run(['llvm-as',here/'cross_field_store.ll','-o',out/'cross_field_store.bc'])
    run(['llvm-link',out/'fixture.bc',out/'cross_field_store.bc','-o',out/'cross_field_fixture.bc'])
    env['EBPFOS_INDIRECT_OUT']=str(out/'cross_field_fixture.json')
    run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-indirect-discovery,verify',out/'cross_field_fixture.bc','-disable-output'],env=env)
    crossing=json.loads((out/'cross_field_fixture.json').read_text())
    crossing_call=next(r for r in crossing['calls'] if r['function']=='linked_reader')
    assert not crossing_call['closed'] and 'unattributed_memory_writes' in crossing_call['unknown']
    effect=next(r for r in crossing['scoped_unknown_writes'] if r['function']=='cross_field_write')
    assert {f['name'] for f in effect['fields']}=={'struct linked_methods.run'}
    assert 'unresolved_field_write' in crossing_call['unknown']
    run(['llvm-extract','--func=cross_field_read',out/'cross_field_store.bc','-o',out/'cross_field_read.bc'])
    run(['llvm-link',out/'fixture.bc',out/'cross_field_read.bc','-o',out/'cross_field_read_fixture.bc'])
    env['EBPFOS_FIELD_BINDINGS_OUT']=str(out/'cross_field_read-bindings.json')
    run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-indirect-lower,verify',out/'cross_field_read_fixture.bc','-disable-output'],env=env)
    observed=json.loads((out/'cross_field_read-bindings.json').read_text())
    entry=next(r for r in observed['fields'] if r['field']=='struct linked_methods.run')
    assert entry['closed'] and not entry['encoded']
    for stem,functions,encoded in [
        ('data-spans',['data_record_write','data_record_read','data_record_copy'],True),
        ('data-unknown-read',['data_record_unknown_read'],False)]:
        run(['llvm-extract',*['--func='+f for f in functions],out/'cross_field_store.bc','-o',out/(stem+'.bc')])
        run(['llvm-link',out/'fixture.bc',out/(stem+'.bc'),'-o',out/(stem+'-fixture.bc')])
        env['EBPFOS_FIELD_BINDINGS_OUT']=str(out/(stem+'-bindings.json'))
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-indirect-lower,verify',out/(stem+'-fixture.bc'),'-disable-output'],env=env)
        spans=json.loads((out/(stem+'-bindings.json')).read_text())
        entry=next(r for r in spans['fields'] if r['field']=='struct linked_methods.run')
        assert entry['closed'] and entry['encoded']==encoded
        assert not spans['write_effects']['unattributed_writes']
        assert spans['write_effects']['data_intrinsic_writes']==(2 if encoded else 1)
    for stem,functions,closed in [
        ('bounded-data',['bounded_data_write','bounded_data_read','bounded_data_copy'],True),
        ('bounded-code',['bounded_cross_field_write'],False),
        ('bounded-overrun',['bounded_overrun_write'],False)]:
        run(['llvm-extract',*['--func='+f for f in functions],out/'cross_field_store.bc','-o',out/(stem+'.bc')])
        run(['llvm-link',out/'fixture.bc',out/(stem+'.bc'),'-o',out/(stem+'-fixture.bc')])
        env['EBPFOS_FIELD_BINDINGS_OUT']=str(out/(stem+'-bindings.json'))
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-indirect-lower,verify',out/(stem+'-fixture.bc'),'-S','-o',out/(stem+'-lowered.ll')],env=env)
        spans=json.loads((out/(stem+'-bindings.json')).read_text())
        entry=next(r for r in spans['fields'] if r['field']=='struct linked_methods.run')
        assert entry['closed']==closed and entry['encoded']==closed
        assert bool(spans['write_effects']['unattributed_writes']) != closed
        if closed:
            text=(out/(stem+'-lowered.ll')).read_text()
            assert 'store i64 %bits, ptr %slot' in text and 'load i64, ptr %slot' in text
            assert '@llvm.memcpy.p0.p0.i64(ptr %data, ptr %slot, i64 8, i1 false)' in text
            assert spans['write_effects']['data_intrinsic_writes']==1
    for stem,functions,closed in [
        ('assembly-data',['assembly_data_write','assembly_data_read'],True),
        ('assembly-code',['assembly_cross_field_write'],False),
        ('assembly-overrun',['assembly_overrun_write'],False),
        ('assembly-changed',['assembly_changed_address'],False)]:
        run(['llvm-extract',*['--func='+f for f in functions],out/'cross_field_store.bc','-o',out/(stem+'.bc')])
        run(['llvm-link',out/'fixture.bc',out/(stem+'.bc'),'-o',out/(stem+'-fixture.bc')])
        env['EBPFOS_FIELD_BINDINGS_OUT']=str(out/(stem+'-bindings.json'))
        run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-indirect-lower,verify',out/(stem+'-fixture.bc'),'-S','-o',out/(stem+'-lowered.ll')],env=env)
        spans=json.loads((out/(stem+'-bindings.json')).read_text())
        entry=next(r for r in spans['fields'] if r['field']=='struct linked_methods.run')
        assert entry['closed']==closed and entry['encoded']==closed
        assert bool(spans['write_effects']['unattributed_writes']) != closed
        if closed:
            text=(out/(stem+'-lowered.ll')).read_text()
            assert 'asm sideeffect "movq %rax, $0", "=*m,~{memory}"(ptr elementtype(i64) %data)' in text
            assert 'asm sideeffect "movq $0, %rax", "*m,~{rax},~{memory}"(ptr elementtype(i64) %data)' in text
            assert sum(r['writes'] for r in spans['write_effects']['mc_assembly_data_owners'])==1
            assert sum(r['reads'] for r in spans['write_effects']['mc_assembly_data_owners'])==1
    env['EBPFOS_INDIRECT_OUT']=str(out/'masked_fixture.json')
    run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-indirect-lower,verify', out/'masked_fixture.bc', '-o',
         out/'masked_fixture-lowered.bc'], env=env)
    run(['llvm-as',here/'partial_store.ll','-o',out/'partial_store.bc'])
    run(['llvm-link',out/'fixture.bc',out/'partial_store.bc','-o',out/'partial_fixture.bc'])
    env['EBPFOS_INDIRECT_OUT']=str(out/'partial_fixture.json')
    run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-indirect-discovery,verify',
         out/'partial_fixture.bc','-disable-output'],env=env)
    partial=json.loads((out/'partial_fixture.json').read_text())
    r=next(r for r in partial['fields'] if r['name']=='struct operations.run')
    # This IR-only helper has no native parameter contract. Its LLVM record
    # name cannot assign a partial write to a nominal callback field; the
    # unknown write must still keep the field's target set open.
    assert not r['closed'] and 'unattributed_memory_writes' in r['unknown']
    assert 'partial_callback_write' not in r['writers']
    run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-indirect-lower,verify',
         out/'partial_fixture.bc','-o',out/'partial_fixture-lowered.bc'],env=env)
    arguments=discover('argument_fixture')
    assert len(arguments['calls'])==1 and arguments['calls'][0]['closed']
    assert {r['function'] for r in arguments['calls'][0]['targets']}=={'target_add','target_xor'}
    assert any(o.get('closed_caller_set') for o in arguments['calls'][0]['value_flow']['origins'])
    taken=discover('argument_taken_fixture')
    assert taken['calls'] and not taken['calls'][0]['closed']
    escaping=discover('argument_escape_fixture')
    assert escaping['calls'] and not escaping['calls'][0]['closed']
    assert 'parameter_flow' in escaping['calls'][0]['unknown']
    print('Read-only discovery; nominal fields; two/single target sets; null; open parameter and erased-store refusals: pass')
    for stem in ('fixture', 'open_fixture', 'clobber_fixture', 'integer_fixture', 'escape_fixture',
                 'opaque_fixture', 'indirect_effect_fixture','argument_fixture','argument_taken_fixture',
                 'argument_escape_fixture','copy_open_fixture','indexed_fixture',
                 'object_copy_fixture','object_copy_open_fixture','object_copy_prototype_fixture'):
        if stem == 'escape_fixture':
            escape = discover(stem)
            assert escape['calls'][0]['closed']
        env = {**os.environ, 'EBPFOS_STATIC_CALL_BTF': str(out/(stem+'.o')),
               'EBPFOS_FIELD_BINDINGS_OUT': str(out/(stem+'-bindings.json'))}
        run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-indirect-lower,verify', out/(stem+'.bc'), '-o', out/(stem+'-lowered.bc')], env=env)
    entries = json.loads((out/'fixture-bindings.json').read_text())['fields']
    wide=next(row for row in entries if row['field']=='struct five_operations.run')
    assert wide['closed'] and wide['encoded']
    assert wide['targets']==['five_target_add','five_target_xor']
    assert wide['dispatchers']==['five_ops_caller']
    tables=json.loads((out/'fixture-bindings.json').read_text())['globals']
    table=next(r for r in tables if r['object']=='callback_table')
    assert table['closed'] and table['encoded'] and table['btf_variable'] and table['prototype']
    assert set(table['targets'])=={'target_add','target_xor'} and table['readers']==['table_caller']
    for name,writer in [('callback_slot','store_slot'),('mutable_callback_table','update_mutable_table')]:
        storage=next(r for r in tables if r['object']==name)
        assert storage['closed'] and storage['encoded'] and not storage['readonly']
        assert set(storage['targets'])=={'target_add','target_xor'} and storage['writers']==[writer]
    opened_table=next(r for r in json.loads((out/'open_fixture-bindings.json').read_text())['globals']
                     if r['object']=='callback_table')
    assert not opened_table['closed'] and not opened_table['encoded']
    assert 'parameter_flow' in opened_table['unknown']
    copied_table=next(r for r in json.loads((out/'open_fixture-bindings.json').read_text())['globals']
                     if r['object']=='copied_callback')
    assert not copied_table['closed'] and not copied_table['encoded']
    assert 'callback_store_memory_source' in copied_table['unknown']
    escaped_table=next(r for r in json.loads((out/'escape_fixture-bindings.json').read_text())['globals']
                       if r['object']=='callback_table')
    assert escaped_table['closed'] and not escaped_table['encoded']
    entry = next(r for r in entries if r['field']=='struct operations.run')
    assert entry['closed'] and entry['encoded']
    assert set(entry['targets'])=={'target_add','target_xor'}
    assert set(entry['writers'])=={'store_callback','stack_ops_caller'}
    assert set(entry['initializer_objects'])=={'add_operations','xor_operations','null_operations','mutable_operations'}
    assert entry['readers']==['erased_ops_caller','ops_caller']
    assert len(entry['dispatchers'])==2
    assert all(name.startswith('__ebpfos_dispatch_') for name in entry['dispatchers'])
    copy_entries={r['field']:r for r in entries if r['field'] in copies}
    assert all(r['encoded'] and r['source_fields'] for r in copy_entries.values())
    assert set(copy_entries['struct relay_operations.invoke']['readers'])=={'copy_back'}
    assert set(copy_entries['struct copied_operations.run']['readers'])=={'copy_forward','copy_ops_caller'}
    object_entries={r['field']:r for r in entries if r['field'] in ('struct object_methods.run','struct object_destination.invoke')}
    assert all(r['encoded'] for r in object_entries.values())
    assert object_entries['struct object_destination.invoke']['targets']==['target_add']
    assert object_entries['struct object_destination.invoke']['source_fields'][0]['field']=='struct object_methods.run'
    channels=json.loads((out/'fixture-bindings.json').read_text())['parameters']
    assert {r['function'] for r in channels}=={'store_callback','callback_relay','callback_invoke','store_slot'}
    assert all(set(r['targets'])=={'target_add','target_xor'} for r in channels)
    parameters=json.loads((out/'argument_fixture-bindings.json').read_text())['parameters']
    assert {r['function'] for r in parameters}=={'invoke','relay'}
    assert all(set(r['targets'])=={'target_add','target_xor'} for r in parameters)
    specialized=json.loads((out/'argument_taken_fixture-bindings.json').read_text())
    assert specialized['specialized_calls']==21 and len(specialized['specializations'])==17
    assert specialized['constant_record_calls']==7 and specialized['constant_record_specializations']==6
    assert specialized['finite_callback_calls']==4 and specialized['finite_callback_specializations']==3
    public={r['bound_arguments'][0]['target']:r['function'] for r in specialized['specializations']
            if r['source']=='public_invoke' and r['bound_arguments']}
    assert set(public)=={'target','other'}
    sites={r['caller']:r for r in specialized['specialized_call_sites']}
    assert sites['public_caller']['specialization']==sites['public_again']['specialization']==public['target']
    assert 'incompatible_caller' not in sites
    assert sites['record_caller']['specialization']==sites['record_again']['specialization']
    assert 'record_wrong' not in sites and 'record_mutable' not in sites
    assert sites['selected_caller']['specialization']==sites['selected_again']['specialization']
    assert 'selected_wrong' not in sites and 'selected_open' not in sites
    assert {'array_caller','array_again','array_singleton','array_observed'}<=set(sites)
    assert not {'array_wrong','array_mutable','array_null','array_erased'} & set(sites)
    array_entries={r['object']:r for r in specialized['globals']}
    for name in ('array_caller.ops','array_again.ops'):
        assert array_entries[name]['closed'] and array_entries[name]['encoded']
        assert set(array_entries[name]['targets'])=={'target','other'}
    assert array_entries['array_singleton.ops']['targets']==['target']
    assert not array_entries['observed_array']['encoded']
    assert set(array_entries['observed_array']['readers'])=={'array_observe',sites['array_observed']['specialization']}
    fallback=next(r for r in specialized['specializations'] if r['source']=='public_unused_record')
    assert fallback['bound_arguments']==[{'argument':1,'kind':'function','target':'target'}]
    record=next(r for r in specialized['fields'] if r['field']=='struct immutable_operations.run')
    assert {sites['record_caller']['specialization'],sites['record_other']['specialization']}<=set(record['readers'])
    observed=json.loads((out/'argument_escape_fixture-bindings.json').read_text())
    observed_sites={r['caller']:r for r in observed['specialized_call_sites']}
    assert {'constant_caller','forwarded_caller','stored_caller','null_condition','dynamic_condition','singleton_flow'}<=set(observed_sites)
    assert 'caller' not in observed_sites
    assert 'nullable_flow' not in observed_sites
    assert observed_sites['singleton_flow']['specialization']==observed_sites['stored_caller']['specialization']
    saved=next(r for r in observed['fields'] if r['field']=='struct saved_callback.fn')
    assert not saved['closed'] and not saved['encoded']
    optional={r['function']:r for r in observed['specializations']}
    assert {'argument':1,'kind':'null','target':None} in optional[observed_sites['null_condition']['specialization']]['bound_arguments']
    assert all(r['kind']!='null' for r in optional[observed_sites['dynamic_condition']['specialization']]['bound_arguments'])
    run(['clang++', '-O1', here/'test_callback_values.cpp',
         '-I', here.parents[2]/'kernel/tools/lib', '-o', out/'callback-values', *flags,
         '-l:libbpf.so.1', '-lelf', '-lz'])
    run([out/'callback-values',out/'argument_escape_fixture-lowered.bc',
         out/'argument_escape_fixture.bc',out/'argument_escape_fixture.o',
         out/'argument_taken_fixture.bc',out/'argument_taken_fixture.o',out/'fixture.bc',out/'fixture.o'])
    if args.subprograms:
        # Exercise the actual final BPF compiler path on both resolved
        # dispatches and an open source field; native diagnostics still work.
        final=['opt','-load-pass-plugin='+str(args.subprograms.resolve()),
               '-passes=ebpfos-component-subprograms,verify','-disable-output']
        for stem in ('fixture','indexed_fixture'):
            run([*final,'-mtriple=bpf',out/(stem+'-lowered.bc')])
        run([*final,out/'open_fixture-lowered.bc'])
        rejected=subprocess.run(helper_command([*final,'-mtriple=bpf',out/'open_fixture-lowered.bc']),
                                stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        assert rejected.returncode and 'unresolved indirect call target set before BPF code generation' in rejected.stderr
        assert 'unattributed_memory_writes' in rejected.stderr
        assert json.loads((out/'open_fixture-bindings.json').read_text())['unresolved_calls']
        (out/'open-final-diagnostic.log').write_text(rejected.stderr)
    # Reduced signatures retain the real debug ABI and the original BTF
    # positions. Rediscovery must still identify the typed record argument.
    env={**os.environ,'EBPFOS_STATIC_CALL_BTF':str(out/'argument_taken_fixture.o'),
         'EBPFOS_INDIRECT_OUT':str(out/'argument_taken-specialized.json')}
    run(['opt','-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-indirect-discovery,verify',out/'argument_taken_fixture-lowered.bc','-disable-output'],env=env)
    rediscovered=json.loads((out/'argument_taken-specialized.json').read_text())
    cloned={r['function'] for r in specialized['specializations']}
    assert not any(r['function'] in cloned and r['reason']=='erased_pointer_store'
                   for r in rediscovered['unattributed_writes'])
    ir=subprocess.check_output(['llvm-dis',str(out/'argument_taken_fixture-lowered.bc'),'-o','-'],text=True)
    assert '!ebpfos.source.parameters' in ir
    if args.census:
        (out/'cohort').write_text('ops_caller\nsingleton_caller\nopen_caller\ncaller\n')
        (out/'symbols').write_text('')
        env = {**os.environ, 'EBPFOS_IDIOM_COHORT': str(out/'cohort'),
               'EBPFOS_IDIOM_NATIVE_SYMBOLS': str(out/'symbols'), 'EBPFOS_IDIOM_OUT': str(out/'graph.json')}
        def graph(path):
            run(['opt', '-load-pass-plugin='+str(args.census.resolve()),
                 '-passes=ebpfos-idiom-census,verify', path, '-disable-output'], env=env)
            return {r['function']: r for r in json.loads((out/'graph.json').read_text())['call_graph']}
        g = graph(out/'fixture-lowered.bc')
        assert not g['ops_caller']['indirect_sites'] and not g['singleton_caller']['indirect_sites']
        assert not g['table_caller']['indirect_sites']
        assert not g['slot_caller']['indirect_sites'] and not g['mutable_table_caller']['indirect_sites']
        # Every stored producer and the equality observer must use the same
        # entry identity, while the escaped cell retains its source pointer.
        ir=subprocess.check_output(['llvm-dis',str(out/'fixture-lowered.bc'),'-o','-'],text=True)
        body=ir.split('define internal fastcc void @store_slot(',1)[1].split('\n}',1)[0]
        assert 'entry.identity' in body and 'store ptr' in body
        body=ir.split('@slot_is_add(',1)[1].split('\n}',1)[0]
        assert 'icmp eq ptr' in body and 'inttoptr (i64' in body
        body=ir.split('@slot_compare_loop(',1)[1].split('\n}',1)[0]
        assert 'phi ptr' in body and 'inttoptr (i64' in body
        comparisons=[r for r in body.splitlines() if 'icmp eq ptr' in r]
        assert comparisons and all('@target_add' not in r and '@target_xor' not in r for r in comparisons)
        body=ir.split('@slot_compare_choices(',1)[1].split('\n}',1)[0]
        assert 'inttoptr (i64' in body and '@target_add' not in body and '@target_xor' not in body
        assert graph(out/'open_fixture-lowered.bc')['escaped_storage_caller']['indirect_sites']==1
        assert graph(out/'escape_fixture-lowered.bc')['table_caller']['indirect_sites']==1
        assert graph(out/'open_fixture-lowered.bc')['open_caller']['indirect_sites'] == 1
        dispatchers=[name for name in g['ops_caller']['callees'] if name.startswith('__ebpfos_dispatch_')]
        assert len(dispatchers)==1
        dispatcher=dispatchers[0]
        assert set(g[dispatcher]['callees']) == {'target_add', 'target_xor'}
        assert not g[dispatcher]['declaration']
        import sys
        sys.path.insert(0, str(here.parents[2]/'experiments/m2-busybox-set'))
        from closure_analysis import admitted_closures
        bodies = ['ops_caller', dispatcher, 'target_add', 'target_xor']
        evidence = {'compiled_source_functions': bodies, 'admitted_source_functions': bodies[:],
                    'external_native_dependencies': [], 'unresolved_indirect_calls': 0}
        assert 'ops_caller' in admitted_closures(g, [evidence])
        evidence['admitted_source_functions'].remove('target_xor')
        assert 'ops_caller' not in admitted_closures(g, [evidence])
        if args.splitter:
            run([args.splitter.resolve(), '--input', out/'fixture-lowered.bc', '--out', out/'units', '--closure'])
            import csv
            rows = list(csv.DictReader((out/'units/functions.tsv').open(), delimiter='\t'))
            unit = next(r['unit'] for r in rows if r['function'] == 'ops_caller')
            members = graph(unit)
            assert all(not members[n]['declaration'] for n in bodies)
        assert graph(out/'clobber_fixture-lowered.bc')['caller']['indirect_sites'] == 1
        assert graph(out/'integer_fixture-lowered.bc')['caller']['indirect_sites'] == 1
        singleton = graph(out/'escape_fixture-lowered.bc')
        assert not singleton['caller']['indirect_sites']
        assert singleton['caller']['callees'] == ['target']
        # The field remains a code address for its separate integer observer;
        # selecting the only possible callee requires no storage rewrite.
        entry = json.loads((out/'escape_fixture-bindings.json').read_text())['fields'][0]
        assert entry['closed'] and not entry['encoded']
        assert 'observe_address' in entry['readers']
        assert graph(out/'opaque_fixture-lowered.bc')['caller']['indirect_sites'] == 1
        assert graph(out/'indirect_effect_fixture-lowered.bc')['caller']['indirect_sites'] == 1
        assert graph(out/'masked_fixture-lowered.bc')['ops_caller']['indirect_sites'] == 1
        assert graph(out/'partial_fixture-lowered.bc')['ops_caller']['indirect_sites']==1
        assert graph(out/'copy_open_fixture-lowered.bc')['caller']['indirect_sites']==1
        indexed_graph=graph(out/'indexed_fixture-lowered.bc')
        assert not indexed_graph['caller']['indirect_sites']
        assert indexed_graph['caller']['callees']==['second_target']
        object_graph=graph(out/'object_copy_fixture-lowered.bc')
        assert not object_graph['caller']['indirect_sites']
        assert 'add' in object_graph['caller']['callees'] and 'xor_value' not in object_graph['caller']['callees']
        assert graph(out/'object_copy_open_fixture-lowered.bc')['caller']['indirect_sites']==1
        assert graph(out/'object_copy_prototype_fixture-lowered.bc')['caller']['indirect_sites']==1
        assert not g['copy_ops_caller']['indirect_sites']
        assert not graph(out/'argument_fixture-lowered.bc')['invoke']['indirect_sites']
        specialized_graph=graph(out/'argument_taken_fixture-lowered.bc')
        assert specialized_graph['invoke']['indirect_sites']==1
        assert specialized_graph['public_invoke']['indirect_sites']==1
        for name in ('public_caller','public_again','other_caller'):
            entry=sites[name]['specialization']
            assert specialized_graph[name]['callees']==[entry]
            assert not specialized_graph[entry]['indirect_sites']
            assert specialized_graph[entry]['callees']==[next(target for target,clone in public.items() if clone==entry)]
        assert specialized_graph['incompatible_caller']['callees']==['public_invoke']
        forwarded=sites['forwarded_caller']['specialization']
        leaf=specialized_graph[forwarded]['callees'][0]
        assert specialized_graph[leaf]['callees']==['target']
        assert not specialized_graph[leaf]['indirect_sites']
        assert specialized_graph['private_leaf']['indirect_sites']==1
        assert specialized_graph['public_relay']['callees']==['private_leaf']
        other_leaf=sites['leaf_caller']['specialization']
        assert specialized_graph[other_leaf]['callees']==['other']
        boolean=sites['bool_caller']['specialization']
        assert specialized_graph[boolean]['callees']==[leaf]
        for caller,target in (('record_caller','target'),('record_other','other')):
            entry=sites[caller]['specialization']
            assert specialized_graph[entry]['callees']==[target]
            assert not specialized_graph[entry]['indirect_sites']
        assert specialized_graph['public_record']['indirect_sites']==1
        assert specialized_graph['record_wrong']['callees']==['public_record']
        assert specialized_graph['record_mutable']['callees']==['public_record']
        for caller in ('array_caller','array_again'):
            entry=sites[caller]['specialization']
            assert not specialized_graph[entry]['indirect_sites']
            dispatcher=specialized_graph[entry]['callees'][0]
            assert set(specialized_graph[dispatcher]['callees'])=={'target','other'}
        entry=sites['array_singleton']['specialization']
        assert specialized_graph[entry]['callees']==['target'] and not specialized_graph[entry]['indirect_sites']
        assert specialized_graph[sites['array_observed']['specialization']]['indirect_sites']==1
        assert specialized_graph['public_array']['indirect_sites']==1
        for caller in ('array_wrong','array_mutable','array_null'):
            assert specialized_graph[caller]['callees']==['public_array']
        assert specialized_graph['array_erased']['callees']==['erased_array']
        selection=sites['selected_caller']['specialization']
        assert not specialized_graph[selection]['indirect_sites']
        dispatcher=specialized_graph[selection]['callees'][0]
        assert set(specialized_graph[dispatcher]['callees'])=={'target','other'}
        assert not specialized_graph[dispatcher]['indirect_sites']
        assert specialized_graph['selected_wrong']['callees']==['public_invoke']
        assert specialized_graph['selected_open']['callees']==['public_invoke']
        assert not specialized_graph[sites['fallback_caller']['specialization']]['indirect_sites']
        assert graph(out/'argument_escape_fixture-lowered.bc')['invoke']['indirect_sites']==1
        observed_graph=graph(out/'argument_escape_fixture-lowered.bc')
        for caller in ('constant_caller','forwarded_caller','stored_caller','null_condition'):
            clone=observed_sites[caller]['specialization']
            assert not observed_graph[clone]['indirect_sites']
        stored=observed_sites['stored_caller']['specialization']
        assert observed_graph[stored]['callees']==['target']
        assert observed_graph['store_and_invoke']['indirect_sites']==0
        assert observed_graph['store_and_invoke']['callees']==['target']
        assert observed_graph[observed_sites['null_condition']['specialization']]['callees']==['target']
        assert observed_graph[observed_sites['dynamic_condition']['specialization']]['indirect_sites']==1
    print('Direct dispatch/singleton; both target closures; singleton preserves address observation; open writes refused: pass')
