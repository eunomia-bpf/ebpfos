#!/usr/bin/env python3
"""Link actual C++ resumable entry units; host controls, no admission claim."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess


SOURCE = r'''
struct ebpfos_component_irq_frame { unsigned long long args[12]; };
void frame_type(struct ebpfos_component_irq_frame *frame) { (void)frame; }
extern volatile unsigned sample, limit;
__attribute__((noinline)) unsigned retry(unsigned seed) {
  unsigned i = 0;
  do { seed = seed * 1664525U + ++i; sample = seed; } while (i < limit);
  return seed;
}
__attribute__((noinline)) unsigned other(unsigned seed) { return seed ^ 55U; }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--plugins', type=Path, required=True)
    parser.add_argument('--loops', type=Path, required=True)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    linker, plugins, loops, build, out = [path.resolve() for path in
        (args.linker, args.plugins, args.loops, args.build, args.out)]
    build.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def run(name, *command, ok=True, **kwargs):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
        (out / (name + '.log')).write_text(' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        if ok and result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        return result

    (build / 'source.c').write_text(SOURCE)
    run('source', 'clang', '-O1', '-g', '-emit-llvm', '-c', build / 'source.c', '-o', build / 'source.bc')
    run('native', 'clang', '-O1', '-g', '-c', build / 'source.c', '-o', build / 'image.o')
    run('btf', 'pahole', '-J', build / 'image.o')
    for symbol in ('retry', 'other'):
        env = {**os.environ, 'EBPFOS_ROUTE_SYMBOL': symbol, 'EBPFOS_ROUTE_BTF': str(build / 'image.o'),
               'EBPFOS_ROUTE_NATIVE_ABI': str(build / 'source.bc')}
        env.pop('EBPFOS_ROUTE_COHORT', None)
        env.pop('P_LOOP_ROOT', None)
        run(symbol + '-entry', 'opt', '-load-pass-plugin=' + str(plugins / 'route_entry.so'),
            '-passes=ebpfos-route-entry,verify', build / 'source.bc', '-o', build / (symbol + '-entry.bc'), env=env)
        run(symbol + '-slot', 'opt', '-load-pass-plugin=' + str(plugins / 'route_slot.so'),
            '-passes=ebpfos-route-slot-program,verify', build / (symbol + '-entry.bc'),
            '-o', build / (symbol + '-slot.bc'), env=env)
        run(symbol + '-steps', 'opt', '-load-pass-plugin=' + str(loops),
            '-passes=p-loop-steps,verify', build / (symbol + '-slot.bc'),
            '-o', build / (symbol + '.bc'), env=env)
    manifest = build / 'manifest.json'
    component = {'id': 'resumable', 'member_functions': ['retry', 'other'],
                 'exports': [{'symbol': 'retry'}, {'symbol': 'other'}], 'imports': []}
    manifest.write_text(json.dumps({'components': [component]}))
    units = build / 'units.tsv'
    units.write_text('function\tunit\nretry\tretry.bc\nother\tother.bc\n')
    command = [linker, '--manifest', manifest, '--component', 'resumable', '--units', units,
               '--compiled-entries', '--out', build / 'linked.bc', '--graph', out / 'calls.tsv',
               '--layout', out / 'layout.tsv', '--entries-out', out / 'entries.tsv']
    run('link', *command)
    layout = {row['function']: row for row in csv.DictReader((out / 'layout.tsv').open(), delimiter='\t')}
    assert layout['retry']['policy'] == 'inlined_entry' and layout['retry']['entry_programs'] == '1'
    assert layout['other']['policy'] == 'global' and layout['other']['entry_programs'] == '1'
    assert sum(int(layout[name]['entry_programs']) for name in ('retry', 'other')) == 2
    run('verify', 'opt', '-passes=verify', build / 'linked.bc', '-disable-output')
    entries = {row['symbol']: row for row in csv.DictReader((out / 'entries.tsv').open(), delimiter='\t')}
    assert set(entries) == {'retry', 'other'}
    assert entries['retry']['policy'] == 'entry_context'
    assert entries['other']['policy'] == 'global'
    graph = (out / 'calls.tsv').read_text()
    assert 'retry.step' not in graph
    assert 'bpf_ebpfos_function_step_read\timport_boundary' in graph
    assert 'bpf_ebpfos_function_step_save\timport_boundary' in graph
    run('validate', 'opt', '-load-pass-plugin=' + str(plugins / 'route_slot.so'),
        '-passes=ebpfos-route-validate-slot,verify', build / 'linked.bc', '-disable-output',
        env={**os.environ, 'EBPFOS_ROUTE_BTF': str(build / 'image.o')})
    run('backend', 'llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', build / 'linked.bc',
        '-o', build / 'linked.o')
    elf = json.loads(run('elf', 'llvm-readobj', '--symbols', '--elf-output-style=JSON', build / 'linked.o').stdout)[0]
    definitions = [item['Symbol']['Name']['Name'] for item in elf['Symbols']
                   if item['Symbol']['Type']['Name'] == 'Function']
    assert len(definitions) == 3 and 'other' in definitions, definitions
    assert set(row['entry'] for row in entries.values()) <= set(definitions)

    # The same structured handoff works for whole-module input and for a unit
    # whose private helper was already folded by ordinary LLVM lowering.
    manifest.write_text(json.dumps({'components': [dict(component,
        member_functions=['retry'], exports=[{'symbol': 'retry'}])]}))
    run('whole-module', linker, '--manifest', manifest, '--component', 'resumable',
        '--compiled-entries', '--input', build / 'retry.bc', '--out', build / 'whole.bc',
        '--graph', out / 'whole-calls.tsv', '--layout', out / 'whole-layout.tsv')
    layout = {row['function']: row for row in csv.DictReader((out / 'whole-layout.tsv').open(), delimiter='\t')}
    assert layout['retry']['policy'] == 'inlined_entry' and layout['retry']['entry_programs'] == '1'
    run('whole-backend', 'llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', build / 'whole.bc',
        '-o', build / 'whole.o')
    manifest.write_text(json.dumps({'components': [component]}))
    run('inline', 'opt', '-passes=always-inline,verify', build / 'retry.bc', '-o', build / 'retry-inlined.bc')
    units.write_text('function\tunit\nretry\tretry-inlined.bc\nother\tother.bc\n')
    run('inlined-link', *command)
    layout = {row['function']: row for row in csv.DictReader((out / 'layout.tsv').open(), delimiter='\t')}
    assert layout['retry']['policy'] == 'inlined_entry' and layout['retry']['entry_programs'] == '1'
    run('inlined-backend', 'llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', build / 'linked.bc',
        '-o', build / 'inlined.o')
    units.write_text('function\tunit\nretry\tretry.bc\nother\tother.bc\n')
    run('restore-link', *command)

    # A resumable implementation has no ordinary-call ABI. It cannot silently
    # substitute a missing internal member with its context entry.
    component['exports'] = [{'symbol': 'other'}]
    manifest.write_text(json.dumps({'components': [component]}))
    failure = run('internal-refusal', *command, ok=False)
    assert failure.returncode and 'entry-only member must be an export: retry' in failure.stderr
    manifest.write_text(json.dumps({'components': [dict(component, exports=[{'symbol': 'retry'}, {'symbol': 'other'}])]}))

    (build / 'caller.c').write_text(SOURCE.replace('return seed ^ 55U;', 'return retry(seed) ^ 55U;'))
    run('caller-source', 'clang', '-O1', '-g', '-emit-llvm', '-c', build / 'caller.c', '-o', build / 'caller.bc')
    env = {**os.environ, 'EBPFOS_ROUTE_SYMBOL': 'other', 'EBPFOS_ROUTE_BTF': str(build / 'image.o'),
           'EBPFOS_ROUTE_NATIVE_ABI': str(build / 'source.bc')}
    env.pop('EBPFOS_ROUTE_COHORT', None)
    run('caller-entry', 'opt', '-load-pass-plugin=' + str(plugins / 'route_entry.so'),
        '-passes=ebpfos-route-entry,verify', build / 'caller.bc', '-o', build / 'caller-entry.bc', env=env)
    run('caller-slot', 'opt', '-load-pass-plugin=' + str(plugins / 'route_slot.so'),
        '-passes=ebpfos-route-slot-program,verify', build / 'caller-entry.bc', '-o', build / 'caller-slot.bc', env=env)
    units.write_text('function\tunit\nretry\tretry.bc\nother\tcaller-slot.bc\n')
    failure = run('caller-refusal', *command, ok=False)
    assert failure.returncode and 'entry-only member has ordinary caller: retry' in failure.stderr
    units.write_text('function\tunit\nretry\tretry.bc\nother\tother.bc\n')

    # Native execution is a host differential only. Checkpoint state belongs
    # to the caller here; this does not model the kernel's epoch/lease service.
    (build / 'oracle.c').write_text(r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
volatile unsigned sample, limit;
static unsigned char frame[64];
static unsigned size, valid, pending, saves;
int bpf_ebpfos_function_step_read(void *dst, unsigned bytes, void *aux) {
  if (!valid || bytes != size) return 0;
  memcpy(dst, frame, bytes); return 1;
}
void bpf_ebpfos_function_step_save(const void *src, unsigned bytes, void *aux) {
  if (!bytes || bytes > sizeof(frame)) __builtin_trap();
  memcpy(frame, src, bytes); size = bytes; valid = pending = 1; ++saves;
}
extern unsigned ENTRY_RETRY(void *), ENTRY_OTHER(void *);
int main(void) {
  const unsigned counts[] = {1, 63, 64, 65, 128, 129, 1024};
  for (unsigned seed = 0; seed < 32; ++seed) for (unsigned k = 0; k < 7; ++k) {
    limit = counts[k]; unsigned expected = seed;
    for (unsigned i = 1; i <= limit; ++i) expected = expected * 1664525U + i;
    uint64_t args[12] = {seed}; unsigned result;
    valid = pending = saves = sample = 0;
    do {
      pending = 0; result = ENTRY_RETRY(args);
      if (pending && result) return 1;
    } while (pending);
    if (result != expected || sample != expected || saves != (limit - 1) / 64) return 2;
    if (ENTRY_OTHER(args) != (seed ^ 55U)) return 3;
  }
  puts("LK_RESUMABLE_NATIVE_PASS cases=224 result=final-only");
  return 0;
}
''')
    run('oracle-build', 'clang', '-O2', '-DENTRY_RETRY=' + entries['retry']['entry'],
        '-DENTRY_OTHER=' + entries['other']['entry'], build / 'oracle.c', build / 'linked.bc',
        '-o', build / 'oracle')
    run('oracle', build / 'oracle')
    print('LK_RESUMABLE_UNITS_HOST_PASS two actual slot entries; private step folded; 224 native cases; no KVM admission claim')


if __name__ == '__main__':
    main()
