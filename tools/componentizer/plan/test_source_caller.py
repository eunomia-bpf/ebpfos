#!/usr/bin/env python3
"""Differential for actual C++ native bindings and source-caller lowering."""
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
#include <stdint.h>
struct ebpfos_component_call {
  struct ebpfos_component_call *previous;
  uint64_t caller;
  int valid, fault;
};
struct ebpfos_component_call *active;
struct bpf_prog_aux;
uint64_t effects, queries;
int enter_count, repeats, old_entry;
uint64_t (*nested_target)(uint64_t);
int nested, nesting;
uint64_t dispatch_other(uint64_t (*fn)(uint64_t), uint64_t seed);
uint64_t baseline(uint64_t seed);
int ebpfos_component_typed_enter(void *slot, uint64_t role, unsigned id,
    struct ebpfos_component_call *call, void **entry) {
  if (!slot || id != 7) return -1;
  call->previous = active; call->valid = call->fault = 0;
  active = call; *entry = slot; ++enter_count; return 0;
}
int ebpfos_component_typed_enter_caller(void *slot, uint64_t role, unsigned id,
    struct ebpfos_component_call *call, void **entry, unsigned long caller) {
  int error = ebpfos_component_typed_enter(slot, role, id, call, entry);
  if (!error) { call->caller = caller; call->valid = !old_entry; }
  return error;
}
int ebpfos_component_typed_exit(struct ebpfos_component_call *call) {
  if (repeats && !call->fault) { --repeats; return 1; }
  active = call->previous; return call->fault;
}
int bpf_ebpfos_component_caller(uint64_t *out, unsigned size, struct bpf_prog_aux *aux) {
  ++queries; *out = 0;
  if (!active) return 0;
  if (!active->valid) { active->fault = -61; return 0; }
  if (nested && !nesting) {
    struct ebpfos_component_call *outer = active;
    nesting = 1;
    uint64_t expected = dispatch_other(baseline, 37);
    uint64_t actual = dispatch_other(nested_target, 37);
    nesting = 0;
    if (actual != expected || active != outer) __builtin_trap();
  }
  *out = active->caller; return 1;
}
__attribute__((noinline)) uint64_t caller_pc(uint64_t seed) {
  ++effects;
  return (uintptr_t)__builtin_return_address(0) ^ (seed * UINT64_C(6364136223846793005));
}
__attribute__((noinline)) uint64_t baseline(uint64_t seed) {
  return (uintptr_t)__builtin_return_address(0) ^ (seed * UINT64_C(6364136223846793005));
}
__attribute__((noinline)) uint64_t dispatch(uint64_t (*fn)(uint64_t), uint64_t seed) {
  uint64_t result = fn(seed);
  __asm__ volatile("" : "+r"(result));
  return result;
}
__attribute__((noinline)) uint64_t dispatch_other(uint64_t (*fn)(uint64_t), uint64_t seed) {
  uint64_t result = fn(seed);
  __asm__ volatile("" : "+r"(result));
  return result;
}
'''
NEGATIVE = r'''
define i64 @selected(i64 %seed) {
entry:
  %ignored = call i64 @helper()
  %p = call ptr @llvm.returnaddress(i32 1)
  %n = ptrtoint ptr %p to i64
  ret i64 %n
}
define i64 @helper() {
entry:
  %p = call ptr @llvm.returnaddress(i32 0)
  %n = ptrtoint ptr %p to i64
  ret i64 %n
}
declare ptr @llvm.returnaddress(i32 immarg)
define i64 @typed_entry(i64 %seed) !ebpfos.route.entry !0 {
  %r = call i64 @selected(i64 %seed)
  ret i64 %r
}
!0 = !{i32 1, !"typed_entry", !"selected"}
'''


def run(*args, **kwargs):
    result = subprocess.run(list(map(str, args)), text=True, capture_output=True, **kwargs)
    if result.returncode:
        print(result.stdout, result.stderr)
        result.check_returncode()
    return result


def main(context_entry=False):
    plugins = Path(os.environ.get('P_CALLER_PLUGINS', ROOT / '.build/p-source-caller/compiler'))
    with tempfile.TemporaryDirectory(prefix='p-source-caller-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        for extra, name in [(['-emit-llvm'], 'source.bc'), ([], 'source.o')]:
            run('clang', '-O1', '-g', '-fPIC', '-fno-optimize-sibling-calls', '-c',
                *extra, work / 'source.c', '-o', work / name)
        run('pahole', '-J', work / 'source.o')
        env = dict(os.environ, EBPFOS_ROUTE_BTF=str(work / 'source.o'),
                   EBPFOS_ROUTE_SYMBOL='caller_pc', EBPFOS_ROUTE_NATIVE_ABI=str(work / 'source.bc'),
                   P_X86_TABLE='/workspaces/canonical/20261004-f696333e3/p-source-table.tsv')
        run('opt', '-load-pass-plugin=' + str(plugins / 'route_entry.so'),
            '-passes=ebpfos-route-entry,verify', work / 'source.bc', '-o', work / 'entry.bc', env=env)
        bound = run('opt', '-load-pass-plugin=' + str(plugins / 'route_binding.so'),
                    '-passes=ebpfos-route-native-binding,verify', work / 'entry.bc',
                    '-o', work / 'native.bc', env=env)
        info = json.loads(bound.stdout)['caller_pc']
        if context_entry:
            flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags',
                '--system-libs', '--libs', 'core', 'irreader', 'bitwriter'], text=True).split()
            fixture = ROOT / 'tools/componentizer/plan/test_source_caller_context.cpp'
            run('clang++', fixture, '-o', work / 'context-fixture', *flags)
            for mode in ('wrong', 'ordinary'):
                run(work / 'context-fixture', work / 'entry.bc', work / 'negative.bc', mode)
                negative = run('opt', '-load-pass-plugin=' + str(plugins / 'lifter.so'),
                    '-passes=p-x86-lower,verify', work / 'negative.bc',
                    '-o', work / 'negative-out.bc', env=env)
                assert 'P_SOURCE_CALLER' not in negative.stderr
            run(work / 'context-fixture', work / 'entry.bc', work / 'context.bc', 'matching')
            (work / 'context.bc').replace(work / 'entry.bc')
        lowered = run('opt', '-load-pass-plugin=' + str(plugins / 'lifter.so'),
                      '-passes=p-x86-lower,verify', work / 'entry.bc',
                      '-o', work / 'lifted.bc', env=env)
        assert 'P_SOURCE_CALLER\tcaller_pc\t1' in lowered.stderr
        run('opt', '-load-pass-plugin=' + str(plugins / 'lifter.so'),
            '-passes=p-x86-lower,verify', work / 'lifted.bc', '-o', work / 'again.bc', env=env)
        assert (work / 'lifted.bc').read_bytes() == (work / 'again.bc').read_bytes()
        # Retain the actual typed producer; remove unrelated native mock code.
        run('opt', '-passes=internalize,globaldce,verify',
            '-internalize-public-api-list=ebpfos_function_entry,bpf_ebpfos_component_caller,effects',
            work / 'lifted.bc', '-o', work / 'compiled.bc')
        run('llvm-extract', '--delete', '--func=bpf_ebpfos_component_caller',
            work / 'compiled.bc', '-o', work / 'compiled.bc')
        run('opt', '-passes=internalize,globaldce,verify',
            '-internalize-public-api-list=ebpfos_function_entry,bpf_ebpfos_component_caller,effects',
            work / 'compiled.bc', '-o', work / 'compiled.bc')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'compiled.bc',
            '-o', work / 'compiled-bpf.o')
        run('clang', '-shared', '-fPIC', '-fno-optimize-sibling-calls', work / 'native.bc',
            '-o', work / 'native.so')
        run('clang', '-shared', '-fPIC', work / 'compiled.bc', '-o', work / 'compiled.so')
        native = ctypes.CDLL(str(work / 'native.so'), mode=ctypes.RTLD_GLOBAL)
        compiled = ctypes.CDLL(str(work / 'compiled.so'))
        ctypes.c_uint32.in_dll(native, info['native_btf_id']).value = 7
        native.dispatch.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
        native.dispatch.restype = ctypes.c_uint64
        baseline = ctypes.cast(native.baseline, ctypes.c_void_p)
        bridge = ctypes.cast(getattr(native, info['native_call']), ctypes.c_void_p)
        for value in range(100):
            assert native.dispatch(bridge, value) == native.dispatch(baseline, value)
        ctypes.c_void_p.in_dll(native, info['slot']).value = ctypes.cast(
            compiled.ebpfos_function_entry, ctypes.c_void_p).value
        seed = 7
        for _ in range(100000):
            seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17
            seed &= (1 << 64) - 1
            expected = native.dispatch(baseline, seed)
            actual = native.dispatch(bridge, seed)
            assert actual == expected, (actual, expected)
        assert ctypes.c_uint64.in_dll(native, 'effects').value == 100100
        assert ctypes.c_uint64.in_dll(native, 'queries').value == 100000
        assert ctypes.c_void_p.in_dll(native, 'active').value is None
        ctypes.c_void_p.in_dll(native, 'nested_target').value = bridge.value
        ctypes.c_int.in_dll(native, 'nested').value = 1
        assert native.dispatch(bridge, seed) == native.dispatch(baseline, seed)
        assert ctypes.c_void_p.in_dll(native, 'active').value is None
        ctypes.c_int.in_dll(native, 'nested').value = 0
        # Re-entry retains the original caller, including the nested scope.
        ctypes.c_int.in_dll(native, 'repeats').value = 2
        assert native.dispatch(bridge, seed) == native.dispatch(baseline, seed)
        assert ctypes.c_void_p.in_dll(native, 'active').value is None
        # A legacy entry aborts before the source effect, then falls back once.
        before = ctypes.c_uint64.in_dll(native, 'effects').value
        ctypes.c_int.in_dll(native, 'old_entry').value = 1
        assert native.dispatch(bridge, seed) == native.dispatch(baseline, seed)
        assert ctypes.c_uint64.in_dll(native, 'effects').value == before + 1
        assert ctypes.c_uint64.in_dll(native, info['fallback']).value == 101
        assert ctypes.c_void_p.in_dll(native, 'active').value is None
        # Deeper frames and helper frames are deliberately not relabelled.
        (work / 'negative.ll').write_text(NEGATIVE)
        env['EBPFOS_ROUTE_SYMBOL'] = 'selected'
        run('opt', '-load-pass-plugin=' + str(plugins / 'lifter.so'),
            '-passes=p-x86-lower,verify', work / 'negative.ll',
            '-S', '-o', work / 'negative-out.ll', env=env)
        text = (work / 'negative-out.ll').read_text()
        assert 'call ptr @llvm.returnaddress(i32 1)' in text
        assert 'call ptr @llvm.returnaddress(i32 0)' in text
        assert 'bpf_ebpfos_component_caller' not in text
        print('SOURCE_CALLER_NATIVE_PASS entry=' + ('context' if context_entry else 'typed') +
              ' cases=100000 caller=original reentry=3 nested=restored unbound=100 missing=before-effects')


if __name__ == '__main__':
    context_entry = '--context-entry' in sys.argv
    main(context_entry=context_entry)
    if not context_entry:
        # Each fixture exports global mock services; isolate dynamic-loader
        # symbol resolution between the two native differentials.
        subprocess.run([sys.executable, __file__, '--context-entry'], check=True)
