#!/usr/bin/env python3
"""Symbolic assembly versus private callback storage; compiler controls only."""
import argparse
import json
import os
from pathlib import Path
import subprocess

p = argparse.ArgumentParser()
p.add_argument('--plugin', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
out = a.out.resolve()
out.mkdir(parents=True, exist_ok=True)
here = Path(__file__).resolve().parent
def run(argv, **kwargs):
    subprocess.run(list(map(str, argv)), check=True, **kwargs)
run(['clang-18', '-O1', '-g', '-mllvm', '-funcspec-max-iters=0', '-emit-llvm', '-c',
     here/'fixture.c', '-o', out/'source.bc'])
run(['clang-18', '-target', 'bpf', '-O1', '-g', '-mllvm', '-funcspec-max-iters=0', '-c',
     here/'fixture.c', '-o', out/'source.o'])
run(['llvm-dis-18', out/'source.bc', '-o', out/'source.ll'])
text = (out/'source.ll').read_text()
for symbol in ('callback_slot', 'mutable_callback_table'):
    definition = next(line for line in text.splitlines() if line.startswith('@'+symbol+' = '))
    assert 'internal' in definition and ' global ' in definition
triple = next(line for line in text.splitlines() if line.startswith('target triple'))
writes = ('movq $$unrelated_target, callback_slot(%rip); '
          'movq $$unrelated_target, mutable_callback_table+8(%rip)')
for kind in ('plain', 'register', 'module', 'inline', 'unclobbered'):
    source = text
    if kind == 'module':
        source = source.replace(triple, triple+'\nmodule asm "'+writes.replace('$$', '$')+'"')
    elif kind in ('inline', 'unclobbered', 'register'):
        assembly = 'testq %rax, %rax' if kind == 'register' else writes
        constraints = '~{cc},~{memory}' if kind == 'register' else '' if kind == 'unclobbered' else '~{memory}'
        source += '\ndefine void @hidden_writer() {\n  call void asm sideeffect "'+assembly+'", "'+constraints+'"()\n  ret void\n}\n'
    path = out/(kind+'.ll')
    path.write_text(source)
    # Validate the native instruction and its symbolic references, without
    # executing it or assembling native instructions into BPF.
    run(['clang-18', '-c', path, '-o', out/(kind+'-native.o')])
    env = {**os.environ, 'EBPFOS_STATIC_CALL_BTF': str(out/'source.o'),
           'EBPFOS_INDIRECT_OUT': str(out/(kind+'-effects.json')),
           'EBPFOS_FIELD_BINDINGS_OUT': str(out/(kind+'-bindings.json'))}
    env.pop('EBPFOS_SOURCE_ELF', None)
    run(['opt-18', '-load-pass-plugin='+str(a.plugin.resolve()),
         '-passes=ebpfos-indirect-discovery,verify', path, '-disable-output'], env=env)
    calls = {r['function']: r for r in json.loads((out/(kind+'-effects.json')).read_text())['calls']}
    run(['opt-18', '-load-pass-plugin='+str(a.plugin.resolve()),
         '-passes=ebpfos-indirect-lower,verify', path, '-o', out/(kind+'-lowered.bc')], env=env)
    globals = {r['object']: r for r in json.loads((out/(kind+'-bindings.json')).read_text())['globals']}
    run(['llvm-dis-18', out/(kind+'-lowered.bc'), '-o', out/(kind+'-lowered.ll')])
    lowered = (out/(kind+'-lowered.ll')).read_text()
    for symbol, caller in [('callback_slot', 'slot_caller'), ('mutable_callback_table', 'mutable_table_caller')]:
        assert set(globals[symbol]['targets']) == {'target_add', 'target_xor'}
        assert globals[symbol]['closed'] == (kind in ('plain', 'register')), (kind, globals[symbol])
        assert globals[symbol]['encoded'] == (kind in ('plain', 'register')), (kind, globals[symbol])
        assert calls[caller]['closed'] == (kind in ('plain', 'register')), (kind, calls[caller])
        if kind not in ('plain', 'register'):
            assert 'unclosed_callback_storage' in globals[symbol]['unknown']
            definition = next(line for line in lowered.splitlines() if line.startswith('@'+symbol+' = '))
            assert 'ptr @target_add' in definition
    assert [line for line in source.splitlines() if line.startswith('module asm')] == [
        line for line in lowered.splitlines() if line.startswith('module asm')]
    assert globals['callback_table']['closed'] and globals['callback_table']['encoded']
print('Private scalar/array callbacks retain symbolic writers and known targets; empty compiler barrier and immutable table still close: pass')
