#!/usr/bin/env python3
"""Register descriptions for C integer wrappers; WK owns admission counts."""
import argparse
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'packet_plugin', 'linker', 'out'):
        parser.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []
    def run(label, argv, failure=False):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(result.stdout + result.stderr)
        commands.append({'label': label, 'argv': argv, 'rc': result.returncode})
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if failure:
            assert result.returncode and 'component unit source type mismatch: shared' in result.stderr
        else:
            result.check_returncode()
        return result.stdout
    lower = ['opt-18', '-mtriple=bpf', '-load-pass-plugin=' + str(a.plugin.resolve()),
             '-passes=ebpfos-abi-debug,verify']
    source = a.out / 'source.c'
    source.write_text('''typedef unsigned long long u64;
struct word { u64 bits; };
struct nested { struct word inner; };
struct word word(struct word x) { x.bits ^= 0x9e3779b97f4a7c15ULL; return x; }
u64 wide(struct nested a, u64 b, u64 c, u64 d, u64 e, u64 f, u64 g) { return a.inner.bits+b+c+d+e+f+g; }
struct pointer { u64 *value; };
struct pointer pointer(struct pointer p) { return p; }
struct padded { unsigned char x; } __attribute__((aligned(8)));
u64 padded(struct padded x) { return x.x; }
union alternative { u64 bits; double number; };
u64 alternative(union alternative x) { return x.bits; }
struct bitfield { u64 value:7; };
u64 bitfield(struct bitfield x) { return x.value; }
''')
    run('source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', source, '-o', a.out / 'source.bc'])
    before = run('before-ir', ['llvm-dis-18', a.out / 'source.bc', '-o', '-'])
    run('lower', [*lower, a.out / 'source.bc', '-o', a.out / 'fixed.bc'])
    after = run('after-ir', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    assert 'scalar_value_abi word values=2' in (a.out / 'lower.log').read_text()
    assert 'scalar_value_abi wide values=1' in (a.out / 'lower.log').read_text()
    for excluded in ('pointer', 'padded', 'alternative', 'bitfield'):
        assert 'scalar_value_abi ' + excluded + ' ' not in (a.out / 'lower.log').read_text()
    assert 'ebpfos.source.value-abi' in after and 'ebpfos_value_arg1' in after
    assert 'arg:trusted' not in after and 'arg:nonnull' not in after
    # The transformation changes descriptions only, never function types,
    # arithmetic, loads or stores. Debug-variable bindings can be remapped.
    instructions = lambda text: [line.split('!dbg')[0].rstrip(', ') for line in text.splitlines()
        if (line.startswith('define ') or line.startswith('  ')) and '@llvm.dbg.' not in line]
    assert instructions(before) == instructions(after)
    run('repeat', [*lower, a.out / 'fixed.bc', '-o', a.out / 'twice.bc'])
    twice = run('twice-ir', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
    assert after.splitlines()[1:] == twice.splitlines()[1:]
    run('native-before', ['opt-18', '-passes=verify', a.out / 'source.bc', '-o', a.out / 'native-before.bc'])
    run('native-after', ['opt-18', '-mtriple=x86_64-unknown-linux-gnu', '-load-pass-plugin=' + str(a.plugin.resolve()),
        '-passes=ebpfos-abi-debug,verify', a.out / 'source.bc', '-o', a.out / 'native-after.bc'])
    assert 'scalar_value_abi' not in (a.out / 'native-after.log').read_text()
    packet = ['opt-18', '-load-pass-plugin=' + str(a.packet_plugin.resolve()),
              '-passes=ebpfos-scalar-arg-packets,verify']
    run('pack-wide', [*packet, a.out / 'fixed.bc', '-o', a.out / 'packed.bc'])
    packed = run('packed-ir', ['llvm-dis-18', a.out / 'packed.bc', '-o', '-'])
    wide = next(line for line in packed.splitlines() if line.startswith('define ') and '@wide(' in line)
    assert 'ebpfos.source.value-abi' in wide and 'scalar_tail' in wide
    run('object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', a.out / 'packed.bc', '-o', a.out / 'fixed.o'])
    # Independently parsed units share an i64 physical ABI after coercion, but
    # the original wrapper record must still agree. Exercise the real linker.
    (a.out / 'members').write_text('caller\nshared\n')
    caller = a.out / 'caller.c'
    caller.write_text('struct word { unsigned long long bits; }; extern unsigned long long shared(struct word); unsigned long long caller(unsigned long long x) { struct word v={x}; return shared(v); }\n')
    run('caller-source', ['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c', caller, '-o', a.out / 'caller-source.bc'])
    run('caller', [*lower, a.out / 'caller-source.bc', '-o', a.out / 'caller.bc'])
    for name, field in (('matching', 'bits'), ('mismatch', 'other')):
        callee = a.out / (name + '.c')
        callee.write_text('struct word { unsigned long long ' + field + '; }; unsigned long long shared(struct word x) { return x.' + field + '; }\n')
        run(name + '-source', ['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c', callee, '-o', a.out / (name + '-source.bc')])
        run(name, [*lower, a.out / (name + '-source.bc'), '-o', a.out / (name + '.bc')])
        (a.out / 'units.tsv').write_text('function\tunit\ncaller\tcaller.bc\nshared\t' + name + '.bc\n')
        run(name + '-link', [a.linker.resolve(), '--members', (a.out / 'members').resolve(),
            '--units', (a.out / 'units.tsv').resolve(), '--out', (a.out / (name + '-linked.bc')).resolve(),
            '--graph', (a.out / (name + '-graph.tsv')).resolve()], failure=name == 'mismatch')
    summary = {'integer_wrapper_register_types': True, 'nested_wrapper': True,
        'return_and_argument_descriptions': True, 'body_unchanged': True,
        'pointer_union_padding_bitfield_exclusions': True, 'idempotent': True,
        'source_layout_preserved_through_argument_packing': True,
        'typed_linker_refuses_erased_record_mismatch': True, 'stock_admission_claim': False}
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))

if __name__ == '__main__':
    main()
