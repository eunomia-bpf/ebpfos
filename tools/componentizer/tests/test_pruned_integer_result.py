"""Check physical result metadata after LLVM prunes integer record returns."""

import argparse

import ctypes

import json

from pathlib import Path

import re

import subprocess

commands = []

def run(label, argv):
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True, text=True)
    (args.out / (label + '.log')).write_text(result.stdout + result.stderr)
    commands.append(dict(label=label, argv=argv, rc=result.returncode))
    (args.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
    result.check_returncode()
    return result.stdout

pairs = 0

libraries = []


def main():
    global after, args, before, bitcode, executable, function, line, lower, name, ordinary, pairs, parser, source, unoptimized, value
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    source = args.out / 'source.c'
    source.write_text('''typedef unsigned long long word;
struct pair { word first, second; };
struct pointers { word first; void *second; };
struct floats { word first; double second; };
static __attribute__((noinline)) struct pair pruned(word x) {
  return (struct pair){x ^ 0x12345678, x+1};
}
static __attribute__((noinline)) struct pointers pointer_payload(word x) {
  return (struct pointers){x ^ 0xabcdef, (void *)x};
}
static __attribute__((noinline)) struct floats float_payload(word x) {
  return (struct floats){x ^ 0xfedcba, (double)x};
}
word observe(word x) {
  return pruned(x).first + pointer_payload(x).first + float_payload(x).first;
}
''')
    run('source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', source,
                   '-o', args.out / 'source.bc'])
    run('prune', ['opt-18', '-passes=deadargelim,default<O2>,verify',
                  args.out / 'source.bc', '-o', args.out / 'native.bc'])
    before = run('before', ['llvm-dis-18', args.out / 'native.bc', '-o', '-'])
    for name in ('pruned', 'pointer_payload', 'float_payload'):
        assert re.search(r'define internal fastcc (?:noundef )?i64 @' + name, before), name
    lower = ['opt-18', '-mtriple=bpf', '-load-pass-plugin=' + str(args.plugin.resolve()),
             '-passes=ebpfos-abi-debug,verify']
    run('lower', [*lower, args.out / 'native.bc', '-o', args.out / 'fixed.bc'])
    after = run('after', ['llvm-dis-18', args.out / 'fixed.bc', '-o', '-'])
    assert 'pruned_integer_result_abi pruned' in (args.out / 'lower.log').read_text()
    for name in ('pointer_payload', 'float_payload'):
        assert 'pruned_integer_result_abi ' + name not in (args.out / 'lower.log').read_text()
    assert 'ebpfos.source.value-abi' in after and '__ebpfos_live_result_bits' in after
    executable = lambda text: [re.sub(r'[, ]+![\w.-]+ !\d+', '', line).rstrip(', ')
        for line in text.splitlines() if (line.startswith('define ') or line.startswith('  '))
        and '@llvm.dbg.' not in line]
    assert executable(before) == executable(after)
    run('repeat', [*lower, args.out / 'fixed.bc', '-o', args.out / 'repeated.bc'])
    assert 'pruned_integer_result_abi' not in (args.out / 'repeat.log').read_text()
    assert after == run('repeat-ir', ['llvm-dis-18', args.out / 'repeated.bc', '-o', '-']).replace(
        str(args.out / 'repeated.bc'), str(args.out / 'fixed.bc'), 1)
    unoptimized = args.out / 'unoptimized.ll'
    unoptimized.write_text(before.replace(' | DISPFlagOptimized', ''))
    run('unoptimized', [*lower, unoptimized, '-o', args.out / 'unoptimized.bc'])
    assert 'pruned_integer_result_abi' not in (args.out / 'unoptimized.log').read_text()
    ordinary = args.out / 'ordinary.ll'
    ordinary.write_text(before.replace('cc: DW_CC_nocall, ', ''))
    run('ordinary', [*lower, ordinary, '-o', args.out / 'ordinary.bc'])
    assert 'pruned_integer_result_abi' not in (args.out / 'ordinary.log').read_text()
    run('native-pass', ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
                       '-passes=ebpfos-abi-debug,verify', args.out / 'native.bc',
                       '-o', args.out / 'native-repeat.bc'])
    assert 'pruned_integer_result_abi' not in (args.out / 'native-pass.log').read_text()
    for name, bitcode in [('native', 'native.bc'), ('fixed', 'fixed.bc')]:
        run(name + '-library', ['clang-18', '-Wno-override-module', '-O2', '-fPIC', '-shared',
                               args.out / bitcode, '-o', args.out / (name + '.so')])
        function = ctypes.CDLL(str((args.out / (name + '.so')).resolve())).observe
        function.argtypes = [ctypes.c_uint64]
        function.restype = ctypes.c_uint64
        libraries.append(function)
    for value in [0, 1, (1 << 64) - 1, 1 << 63] + list(range(256)):
        assert libraries[0](value) == libraries[1](value)
        pairs += 1
    (args.out / 'summary.json').write_text(json.dumps(dict(
        host_diagnostic_pairs=pairs, differences=0,
        exclusions=['pointer_payload', 'float_payload', 'unoptimized_source', 'ordinary_calling_convention', 'native_target'],
        instructions_unchanged=True, repeat_stable=True), indent=2) + '\n')
    print(f'{pairs} host diagnostic pairs; unchanged instructions; five exclusions; repeat stable')
