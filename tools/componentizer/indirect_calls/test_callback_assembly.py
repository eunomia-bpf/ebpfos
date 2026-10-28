"""Symbolic assembly versus private callback storage; compiler controls only."""

import argparse

import json

import os

from pathlib import Path

import subprocess

here = Path(__file__).resolve().parent

def run(argv, **kwargs):
    subprocess.run(list(map(str, argv)), check=True, **kwargs)

writes = ('movq $$unrelated_target, callback_slot(%rip); '
          'movq $$unrelated_target, mutable_callback_table+8(%rip)')


def main():
    global a, assembly, caller, calls, constraints, definition, env, globals, helper, kind, line, lowered, out, p, path, r, source, symbol, text, triple
    p = argparse.ArgumentParser()
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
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
    for kind in ('plain', 'register', 'module', 'inline', 'unclobbered', 'module-call', 'inline-call', 'inline-alias'):
        source = text
        if kind == 'module':
            source = source.replace(triple, triple+'\nmodule asm "'+writes.replace('$$', '$')+'"')
        elif kind == 'module-call':
            # This private helper has no LLVM address user for the caller below.
            # Its native entry receives a third callable producer through RDI.
            source = source.replace(triple, triple+'\nmodule asm "'+
                '.text; hidden_caller:; leaq unrelated_target(%rip), %rdi; '
                'movq $3, %rsi; callq callback_invoke; retq"')
        elif kind == 'inline-alias':
            source += '\ndefine ptr @hidden_address() {\n  %p = call ptr asm sideeffect "'+\
                '.set hidden_alias, callback_invoke; leaq hidden_alias(%rip), $0'+\
                '", "=r"()\n  ret ptr %p\n}\n'
        elif kind == 'inline-call':
            source += '\ndefine void @hidden_caller() {\n  call void asm sideeffect "'+\
                'leaq unrelated_target(%rip), %rdi; movq $$3, %rsi; callq callback_invoke'+\
                '", "~{rax},~{rcx},~{rdx},~{rdi},~{rsi},~{r8},~{r9},~{r10},~{r11},~{cc},~{memory}"()\n  ret void\n}\n'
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
        helper = calls['callback_invoke']
        assert {r['function'] for r in helper['targets']} == {'target_add', 'target_xor'}
        assert helper['closed'] == (kind in ('plain', 'register')), (kind, helper)
        if kind not in ('plain', 'register'):
            assert 'parameter_flow' in helper['unknown']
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
    print('Private callback storage and helper inputs retain unindexed assembly producers; empty barriers and decoded register streams still close: pass')
