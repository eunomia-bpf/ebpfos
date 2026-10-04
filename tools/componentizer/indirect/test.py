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
struct static_call_key __SCK__other = { c, 1 };
extern int __SCT__fixture(int);
struct static_call_key __SCK__relay = { __SCT__fixture, 1 };
extern int __SCT__relay(int);
callback relay_table = __SCT__relay;
extern void __static_call_update(struct static_call_key *, void *, void *);
void install_static(void) { __static_call_update(&__SCK__fixture, __SCT__fixture, b); }
__attribute__((section("syscall"), noinline)) int static_entry(int value) {
  return __SCT__fixture(value);
}
__attribute__((section("syscall"), noinline)) int query_entry(int value) {
  return __SCK__fixture.func(value);
}
__attribute__((section("syscall"), noinline)) int selected_query_entry(int value, int which) {
  struct static_call_key *key = which ? &__SCK__other : &__SCK__fixture;
  callback current = *(callback volatile *)&key->func;
  return current(value);
}
__attribute__((section("syscall"), noinline)) int relay_entry(int value) {
  return __SCT__relay(value);
}
__attribute__((noinline)) callback query_current(void) {
  return __SCK__fixture.func;
}
__attribute__((section("syscall"), noinline)) int query_identity_entry(void) {
  return query_current() == a;
}
__attribute__((section("syscall"), noinline)) unsigned long query_address_entry(void) {
  return (unsigned long)query_current();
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
__attribute__((noinline)) static int wide_args(int a, int b, int c, int d, int e, int f) {
  return a + b + c + d + e + f;
}
__attribute__((section("syscall"), noinline)) int pack_args_entry(int value) {
  return wide_args(value, value + 1, value + 2, value + 3, value + 4, value + 5);
}
struct pair { long first, second; };
__attribute__((noinline)) static struct pair pair_result(long value) {
  return (struct pair){value + 41, value * 5};
}
__attribute__((section("syscall"), noinline)) int pack_result_entry(int value) {
  struct pair result = pair_result(value);
  return result.first + result.second;
}
__attribute__((noinline)) static int inner(struct ops *table, int value) {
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
struct static_call_key __SCK__other = { (callback)0x3000, 1 };
struct static_call_key __SCK__relay = { (callback)0x8000, 1 };
void __static_call_update(void *key, void *tramp, void *func) { abort(); }
extern int static_entry(int);
extern int query_entry(int);
extern int selected_query_entry(int, int);
extern int relay_entry(int);
extern int query_identity_entry(void);
extern unsigned long query_address_entry(void);
extern struct ops one, two, three, four;
extern int last;
extern unsigned long long __ebpfos_indirect_native_calls;
int d(int value) { return value + 23; }
extern int entry(struct ops *, int), open_entry(callback, int), identity(struct ops *);
extern int wide_entry(int (*)(int, int, int, int, int, int), int);
extern int pack_args_entry(int);
extern int pack_result_entry(int);
int main(void) {
  for (int value = -1000; value <= 1000; ++value) {
    if (entry(&one, value) != 2 * value - 2 ||
        entry(&two, value) != 4 * value - 9 ||
        entry(&three, value) != 2 * value + 14 ||
        entry(&four, value) != 2 * value + 22 ||
        open_entry((callback)0x3000, value) != value - 9 ||
        wide_entry((void *)0x6000, value) != value + 20 ||
        pack_args_entry(value) != 6 * value + 15 ||
        pack_result_entry(value) != 6 * value + 41) abort();
  }
  if (!identity(&one) || identity(&two) || __ebpfos_indirect_native_calls != 2001) abort();
  struct ops bad = {(callback)0x3000, (callback)0x3000};
  int previous = last;
  if (entry(&bad, 5) != -14 || last != previous) abort();
  if (open_entry(0, 5) != -14) abort();
  if (open_entry((callback)0x7000, 5) != -14) abort();
  if (__ebpfos_indirect_native_calls != 2001) abort();
  if (static_entry(5) != 12) abort();
  if (query_entry(5) != 12) abort();
  if (selected_query_entry(5, 0) != 12 || selected_query_entry(5, 1) != -4) abort();
  if (!query_identity_entry() || query_address_entry() != 0x1000) abort();
  if (open_entry((callback)0x8000, 5) != 12) abort();
  if (relay_entry(5) != 12 || open_entry((callback)0xa000, 5) != 12) abort();
  __SCK__fixture.func = (callback)0x2000;
  if (static_entry(5) != 15) abort();
  if (query_entry(5) != 15) abort();
  if (selected_query_entry(5, 0) != 15 || selected_query_entry(5, 1) != -4) abort();
  __SCK__other.func = (callback)0x4000;
  if (selected_query_entry(5, 1) != -14 || __ebpfos_indirect_native_calls != 2001) abort();
  __SCK__other.func = (callback)0x3000;
  if (query_identity_entry() || query_address_entry() != 0x2000) abort();
  if (relay_entry(5) != 15 || open_entry((callback)0xa000, 5) != 15) abort();
  __SCK__fixture.func = (callback)0x3000;
  if (static_entry(5) != -14) abort();
  if (query_entry(5) != -14) abort();
  if (query_identity_entry() || query_address_entry() != 0x3000) abort();
  if (relay_entry(5) != -14) abort();
  __SCK__fixture.func = 0;
  if (query_identity_entry() || query_address_entry()) abort();
  if (static_entry(5) != -14) abort();
  if (query_entry(5) != -14) abort();
  if (__ebpfos_indirect_native_calls != 2001) abort();
  puts("PASS static call: live key changed target; installed set excludes unrelated same-type function; null faults");
  puts("PASS extracted transitive static adapter: relay follows live target and propagates fault");
  puts("PASS selected live keys: union of installed target sets; each selected key supplies its current pointer");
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
        (work / 'addresses.tsv').write_text('a 1000\nb 2000\nc 3000\nd 4000\ne 5000\nwide 6000\n__SCT__fixture 8000\n__SCK__fixture 9000\n__SCT__relay a000\n__SCK__relay b000\n__SCK__other c000\n')
        # Only e has a supplied provider body. An unavailable d export must
        # retain its original native import and count the executed calls.
        (work / 'exports.tsv').write_text('e component_e\nd unavailable_component_d\n')
        command('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        command('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                '-passes=ebpfos-indirect-candidates,verify', work / 'source.bc', '-o', work / 'annotated.bc')
        # Reproduce the observed extractor behavior: custom named metadata is
        # dropped, while instruction metadata survives the extracted closure.
        ir = subprocess.check_output(['llvm-dis', str(work / 'annotated.bc'), '-o', '-'], text=True)
        (work / 'extracted.ll').write_text('\n'.join(line for line in ir.splitlines()
            if not line.startswith('!ebpfos.static.calls =')) + '\n')
        command('llvm-as', work / 'extracted.ll', '-o', work / 'extracted.bc')
        import os
        command('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                '-passes=ebpfos-indirect-dispatch,verify', work / 'extracted.bc', '-o', work / 'lowered.bc',
                env={**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(work / 'addresses.tsv'),
                     'EBPFOS_COMPONENT_EXPORTS': str(work / 'exports.tsv')})
        command('clang', work / 'lowered.bc', work / 'host.c', '-o', work / 'host')
        command(work / 'host')
        # Execute after packing and O2 too: losing fastcc at a rewritten call
        # makes LLVM discard the faulting helper's entire caller path.
        command('opt', '-load-pass-plugin=' + str(args.abi_plugin.resolve()),
                '-passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,default<O2>,verify',
                work / 'lowered.bc', '-o', work / 'host-packed.bc')
        command('clang', work / 'host-packed.bc', work / 'host.c', '-o', work / 'host-packed')
        command(work / 'host-packed')
        command('opt', '-mtriple=bpf', '-passes=verify', work / 'extracted.bc', '-o', work / 'bpf.bc')
        # A used counter alone acquires different ELF section flags from the
        # other maps. Exercise the real multi-map loader interface too.
        (work / 'map.c').write_text('''
struct map { int (*type)[2]; int (*max_entries)[1]; int *key; int *value; };
struct map second_map __attribute__((section(".maps"))) = {};
__attribute__((section("syscall"))) int helper_entry(void *ctx) {
  int key = 0;
  void *(*lookup)(void *, const void *) = (void *)1;
  return lookup(&second_map, &key) != 0;
}
''')
        command('clang', '-target', 'bpf', '-g', '-O2', '-emit-llvm', '-c',
                work / 'map.c', '-o', work / 'map.bc')
        command('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                '-passes=ebpfos-indirect-candidates,verify', work / 'map.bc',
                '-o', work / 'helper.bc')
        helper_ir = subprocess.check_output(['llvm-dis', str(work / 'helper.bc'), '-o', '-'], text=True)
        if 'ebpfos.indirect.targets' in helper_ir:
            raise RuntimeError('BPF immediate helper call classified as a kernel callback')
        command('llvm-link', work / 'bpf.bc', work / 'helper.bc', '-o', work / 'bpf-maps.bc')
        command('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                '-passes=ebpfos-indirect-dispatch,verify', work / 'bpf-maps.bc', '-o', work / 'bpf-lowered.bc',
                env={**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(work / 'addresses.tsv'),
                     'EBPFOS_COMPONENT_EXPORTS': str(work / 'exports.tsv')})
        command('opt', '-load-pass-plugin=' + str(args.abi_plugin.resolve()),
                '-passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,verify',
                work / 'bpf-lowered.bc', '-o', work / 'packed.bc')
        # Match the census's callback specialization. Loader maps are exports
        # in the public API list, including the generated counter.
        command('opt', '-passes=internalize,ipsccp<func-spec>,globaldce,verify',
                '-internalize-public-api-list=entry,open_entry,wide_entry,pack_args_entry,pack_result_entry,static_entry,query_entry,selected_query_entry,relay_entry,query_identity_entry,query_address_entry,helper_entry,i_native_calls,second_map',
                work / 'packed.bc', '-o', work / 'specialized.bc')
        command('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'specialized.bc', '-o', work / 'lowered.o')
        obj = subprocess.check_output(['llvm-objdump', '-d', str(work / 'lowered.o')], text=True)
        if 'callx' in obj:
            raise RuntimeError('indirect BPF call survived')
        undefined = subprocess.check_output(['llvm-nm', '-u', str(work / 'lowered.o')], text=True)
        if '__SCT__' in undefined or '__SCK__' in undefined:
            raise RuntimeError('static trampoline/key BTF relocation survived')
        if 'call 113' not in obj and 'call 0x71' not in obj:
            raise RuntimeError('fault-safe live key read missing')
        symbols = subprocess.check_output(['llvm-nm', str(work / 'lowered.o')], text=True)
        if not any(line.split()[-2:] == ['D', 'i_native_calls'] for line in symbols.splitlines()):
            raise RuntimeError('native-call map export lost during specialization')
        if not any(line.split()[-2:] == ['D', 'second_map'] for line in symbols.splitlines()):
            raise RuntimeError('loader map export lost during specialization')
        sections = subprocess.check_output(['llvm-readelf', '-S', str(work / 'lowered.o')], text=True)
        if sum(line.split().count('.maps') for line in sections.splitlines()) != 1:
            raise RuntimeError('counter retention split the loader maps section')
        print('PASS BPF backend: no callx; stock verifier admission is measured in KVM')


if __name__ == '__main__':
    main()
