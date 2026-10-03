#!/usr/bin/env python3
"""Compiler diagnostic: slot narrowing, open callbacks, pointer identity, faults.

Host execution is a diagnostic. It does not establish BPF admission or KVM
component execution; those are measured by the canonical census separately.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile

SOURCE = r'''
typedef int (*callback)(int);
struct ops { callback first, second; };
__attribute__((noinline)) int a(int value) { return value + 7; }
__attribute__((noinline)) int b(int value) { return value * 3; }
__attribute__((noinline)) int c(int value) { return value - 9; }
struct ops one = { a, c }, two = { b, c };
__attribute__((noinline)) int entry(struct ops *table, int value) {
  return table->first(value) + table->second(value);
}
__attribute__((noinline)) int open_entry(callback target, int value) {
  return target(value);
}
__attribute__((noinline)) int identity(struct ops *table) {
  return table->first == a;
}
'''
HOST = r'''
#include <stdio.h>
#include <stdlib.h>
#include <setjmp.h>
typedef int (*callback)(int);
struct ops { callback first, second; };
extern struct ops one, two;
extern int entry(struct ops *, int), open_entry(callback, int), identity(struct ops *);
static jmp_buf fault;
void bpf_throw(unsigned long long value) {
  if ((long long)value != -14) abort();
  longjmp(fault, 1);
}
int main(void) {
  for (int value = -1000; value <= 1000; ++value) {
    if (entry(&one, value) != 2 * value - 2 ||
        entry(&two, value) != 4 * value - 9 ||
        open_entry((callback)0x3000, value) != value - 9) abort();
  }
  if (!identity(&one) || identity(&two)) abort();
  struct ops bad = {(callback)0x3000, (callback)0x3000};
  if (!setjmp(fault)) { entry(&bad, 5); abort(); }
  if (!setjmp(fault)) { open_entry(0, 5); abort(); }
  if (!setjmp(fault)) { open_entry((callback)0x4000, 5); abort(); }
  puts("PASS 2001 inputs: two valid tables, open callback, native identity, wrong slot, null, foreign pointer");
}
'''


def command(*argv, **kwargs):
    return subprocess.run([str(x) for x in argv], check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='ebpfos-indirect-') as name:
        work = Path(name)
        (work / 'source.c').write_text(SOURCE)
        (work / 'host.c').write_text(HOST)
        (work / 'addresses.tsv').write_text('a 1000\nb 2000\nc 3000\n')
        command('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        command('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                '-passes=ebpfos-indirect-candidates,verify', work / 'source.bc', '-o', work / 'annotated.bc')
        import os
        command('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                '-passes=ebpfos-indirect-dispatch,verify', work / 'annotated.bc', '-o', work / 'lowered.bc',
                env={**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(work / 'addresses.tsv')})
        command('clang', work / 'lowered.bc', work / 'host.c', '-o', work / 'host')
        command(work / 'host')
        command('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'lowered.bc', '-o', work / 'lowered.o')
        obj = subprocess.check_output(['llvm-objdump', '-d', str(work / 'lowered.o')], text=True)
        if 'callx' in obj:
            raise RuntimeError('indirect BPF call survived')
        print('PASS BPF backend: no callx; stock verifier admission is measured in KVM')


if __name__ == '__main__':
    main()
