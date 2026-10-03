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
extern int d(int);
extern int e(int);
__attribute__((noinline)) int component_e(int value) { return value + 31; }
struct ops one = { a, c }, two = { b, c }, three = { d, c }, four = { e, c };
struct static_call_key { callback func; unsigned long type; };
struct static_call_key __SCK__fixture = { a, 1 };
extern int __SCT__fixture(int);
extern void __static_call_update(struct static_call_key *, void *, void *);
void install_static(void) { __static_call_update(&__SCK__fixture, __SCT__fixture, b); }
__attribute__((section("syscall"), noinline)) int static_entry(int value) {
  return __SCT__fixture(value);
}
int last;
typedef int (*wide_callback)(int, int, int, int, int, int);
__attribute__((noinline)) int wide(int a, int b, int c, int d, int e, int f) {
  return a + b + c + d + e + f;
}
wide_callback wide_table = wide;
__attribute__((section("syscall"), noinline)) int wide_entry(wide_callback target, int value) {
  return target(value, 2, 3, 4, 5, 6);
}
__attribute__((noinline)) int inner(struct ops *table, int value) {
  return table->first(value) + table->second(value);
}
__attribute__((section("syscall"), noinline)) int entry(struct ops *table, int value) {
  int result = inner(table, value);
  last = result;
  return result;
}
__attribute__((section("syscall"), noinline)) int open_entry(callback target, int value) {
  return target(value);
}
__attribute__((noinline)) int identity(struct ops *table) {
  return table->first == a;
}
'''
HOST = r'''
#include <stdio.h>
#include <stdlib.h>
typedef int (*callback)(int);
struct ops { callback first, second; };
struct static_call_key { callback func; unsigned long type; };
struct static_call_key __SCK__fixture = { (callback)0x1000, 1 };
void __static_call_update(void *key, void *tramp, void *func) { abort(); }
extern int static_entry(int);
extern struct ops one, two, three, four;
extern int last;
extern unsigned long long __ebpfos_indirect_native_calls;
int d(int value) { return value + 23; }
extern int entry(struct ops *, int), open_entry(callback, int), identity(struct ops *);
extern int wide_entry(int (*)(int, int, int, int, int, int), int);
int main(void) {
  for (int value = -1000; value <= 1000; ++value) {
    if (entry(&one, value) != 2 * value - 2 ||
        entry(&two, value) != 4 * value - 9 ||
        entry(&three, value) != 2 * value + 14 ||
        entry(&four, value) != 2 * value + 22 ||
        open_entry((callback)0x3000, value) != value - 9 ||
        wide_entry((void *)0x6000, value) != value + 20) abort();
  }
  if (!identity(&one) || identity(&two) || __ebpfos_indirect_native_calls != 2001) abort();
  struct ops bad = {(callback)0x3000, (callback)0x3000};
  int previous = last;
  if (entry(&bad, 5) != -14 || last != previous) abort();
  if (open_entry(0, 5) != -14) abort();
  if (open_entry((callback)0x7000, 5) != -14) abort();
  if (__ebpfos_indirect_native_calls != 2001) abort();
  if (static_entry(5) != 12) abort();
  if (open_entry((callback)0x8000, 5) != 12) abort();
  __SCK__fixture.func = (callback)0x2000;
  if (static_entry(5) != 15) abort();
  __SCK__fixture.func = (callback)0x3000;
  if (static_entry(5) != -14) abort();
  __SCK__fixture.func = 0;
  if (static_entry(5) != -14) abort();
  if (__ebpfos_indirect_native_calls != 2001) abort();
  puts("PASS static call: live key changed target; installed set excludes unrelated same-type function; null faults");
  puts("PASS 2001 inputs: compiled, bound export and native targets, six-argument compiled callback, native call counter, open callback, pointer identity, propagated faults before caller effects");
}
'''


def command(*argv, **kwargs):
    return subprocess.run([str(x) for x in argv], check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--abi-plugin', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='ebpfos-indirect-') as name:
        work = Path(name)
        (work / 'source.c').write_text(SOURCE)
        (work / 'host.c').write_text(HOST)
        (work / 'addresses.tsv').write_text('a 1000\nb 2000\nc 3000\nd 4000\ne 5000\nwide 6000\n__SCT__fixture 8000\n__SCK__fixture 9000\n')
        (work / 'exports.tsv').write_text('e component_e\n')
        command('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        command('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                '-passes=ebpfos-indirect-candidates,verify', work / 'source.bc', '-o', work / 'annotated.bc')
        import os
        command('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                '-passes=ebpfos-indirect-dispatch,verify', work / 'annotated.bc', '-o', work / 'lowered.bc',
                env={**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(work / 'addresses.tsv'),
                     'EBPFOS_COMPONENT_EXPORTS': str(work / 'exports.tsv')})
        command('clang', work / 'lowered.bc', work / 'host.c', '-o', work / 'host')
        command(work / 'host')
        command('opt', '-mtriple=bpf', '-passes=verify', work / 'annotated.bc', '-o', work / 'bpf.bc')
        command('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                '-passes=ebpfos-indirect-dispatch,verify', work / 'bpf.bc', '-o', work / 'bpf-lowered.bc',
                env={**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(work / 'addresses.tsv'),
                     'EBPFOS_COMPONENT_EXPORTS': str(work / 'exports.tsv')})
        command('opt', '-load-pass-plugin=' + str(args.abi_plugin.resolve()),
                '-passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,verify',
                work / 'bpf-lowered.bc', '-o', work / 'packed.bc')
        command('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'packed.bc', '-o', work / 'lowered.o')
        obj = subprocess.check_output(['llvm-objdump', '-d', str(work / 'lowered.o')], text=True)
        if 'callx' in obj:
            raise RuntimeError('indirect BPF call survived')
        undefined = subprocess.check_output(['llvm-nm', '-u', str(work / 'lowered.o')], text=True)
        if '__SCT__fixture' in undefined or '__SCK__fixture' in undefined:
            raise RuntimeError('static trampoline/key BTF relocation survived')
        if 'call 113' not in obj and 'call 0x71' not in obj:
            raise RuntimeError('fault-safe live key read missing')
        print('PASS BPF backend: no callx; stock verifier admission is measured in KVM')


if __name__ == '__main__':
    main()
