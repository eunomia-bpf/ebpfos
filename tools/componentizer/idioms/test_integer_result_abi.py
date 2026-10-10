#!/usr/bin/env python3
"""Check integer aggregate results, unsupported calls and separately parsed units.

Host comparisons are diagnostics. KVM evidence and WK admission counts belong
to the accompanying lane report.
"""
import argparse
import ctypes
import json
import random
import re
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--units', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, failure=False):
        argv = list(map(str, argv))
        p = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(p.stdout + p.stderr)
        commands.append(dict(label=label, argv=argv, rc=p.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if failure:
            assert p.returncode and 'component unit source type mismatch: shared' in p.stderr
        else:
            p.check_returncode()
        return p.stdout

    lower = ['opt-18', '-mtriple=bpf', '-load-pass-plugin=' + str(a.plugin.resolve()),
             '-passes=ebpfos-abi-debug,verify']
    fixture = Path(__file__).parent / 'fixtures/integer_result.c'
    run('source', ['clang-18', '-O2', '-g', '-fPIC', '-emit-llvm', '-c', fixture,
                   '-o', a.out / 'source.bc'])
    before = run('before', ['llvm-dis-18', a.out / 'source.bc', '-o', '-'])
    run('lower', [*lower, a.out / 'source.bc', '-o', a.out / 'fixed.bc'])
    after = run('after', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    for name in ('integer_seed', 'integer_combine'):
        assert f'INTEGER_RESULT_ABI {name} bytes=16' in (a.out / 'lower.log').read_text()
    # A split source record and the extra result pointer coexist with the
    # original six physical integer inputs.
    combine = next(line for line in after.splitlines() if line.startswith('define ') and '@integer_combine(' in line)
    assert 'define void' in combine and combine.count('i64 ') == 5 and 'i8 ' in combine
    run('repeat', [*lower, a.out / 'fixed.bc', '-o', a.out / 'twice.bc'])
    twice = run('twice', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
    assert after.splitlines()[1:] == twice.splitlines()[1:]
    run('native-pass', ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                       '-passes=ebpfos-abi-debug,verify', a.out / 'source.bc', '-o', a.out / 'native-pass.bc'])
    assert 'INTEGER_RESULT_ABI' not in (a.out / 'native-pass.log').read_text()
    # Retarget the changed call ABI to a native backend for an independent
    # host comparison of all returned words and side effects.
    for name, ir in (('original', before), ('lowered', after)):
        ir = re.sub(r'target triple = "[^"]+"', 'target triple = "x86_64-unknown-linux-gnu"', ir)
        path = a.out / (name + '.ll'); path.write_text(ir)
        run(name + '-library', ['clang-18', '-O2', '-shared', '-fPIC', path, '-o', a.out / (name + '.so')])
    class Input(ctypes.Structure):
        _fields_ = [('argument', ctypes.c_uint64 * 5), ('result', ctypes.c_uint64)]
    libs = [ctypes.CDLL(str((a.out / (name + '.so')).resolve())) for name in ('original', 'lowered')]
    for lib in libs:
        lib.__v_scalar_driver.argtypes = [ctypes.POINTER(Input)]
        lib.__v_scalar_driver.restype = ctypes.c_int
    rng = random.Random(0x696e7465676572)
    cases = [[v] * 5 for v in (0, 1, 255, 256, 0xffffffff, 1 << 63, (1 << 64) - 1)]
    cases += [[rng.getrandbits(64) for _ in range(5)] for _ in range(1024)]
    for words in cases:
        values = [Input((ctypes.c_uint64 * 5)(*words), 0) for _ in libs]
        rc = [lib.__v_scalar_driver(ctypes.byref(value)) for lib, value in zip(libs, values)]
        assert rc == [0, 0] and bytes(values[0]) == bytes(values[1])

    # Escaping calls, pointers, floats, insufficient source descriptions and
    # mandatory tail calls must keep their existing ABI.
    negative = a.out / 'negative.c'
    negative.write_text('''typedef unsigned long long u64;
struct pair { u64 low, high; };
struct pointer { void *p; u64 value; };
struct floating { double low, high; };
__attribute__((noinline)) struct pair escape(u64 x) { return (struct pair){x,~x}; }
struct pair (*escaped)(u64) = escape;
__attribute__((noinline)) struct pointer pointer(void *p, u64 x) { return (struct pointer){p,x}; }
__attribute__((noinline)) struct floating floating(double x) { return (struct floating){x,-x}; }
__attribute__((noinline)) struct pair tail_target(u64 x) { return (struct pair){x,~x}; }
__attribute__((noinline)) struct pair tail_caller(u64 x) { return tail_target(x); }
''')
    run('negative-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', negative, '-o', a.out / 'negative.bc'])
    text = run('negative-before', ['llvm-dis-18', a.out / 'negative.bc', '-o', '-'])
    assert 'tail call { i64, i64 } @tail_target' in text
    text = text.replace('tail call { i64, i64 } @tail_target', 'musttail call { i64, i64 } @tail_target')
    (a.out / 'musttail.ll').write_text(text)
    run('musttail', [*lower, a.out / 'musttail.ll', '-o', a.out / 'musttail.bc'])
    assert 'INTEGER_RESULT_ABI' not in (a.out / 'musttail.log').read_text()
    exclusions = ['escape', 'pointer', 'floating', 'tail_target', 'tail_caller']
    for name, text in (
        ('wrong_member_width', re.sub(r'(!DIDerivedType\(tag: DW_TAG_member, name: "low"[^\n]*)size: 64', r'\1size: 32', before)),
        ('wrong_result_extent', re.sub(r'(!DICompositeType\(tag: DW_TAG_structure_type, name: "pair"[^\n]*)size: 128', r'\1size: 192', before)),
    ):
        assert text != before
        path = a.out / (name + '.ll'); path.write_text(text)
        run(name, [*lower, path, '-o', a.out / (name + '.bc')])
        assert 'INTEGER_RESULT_ABI' not in (a.out / (name + '.log')).read_text()
        exclusions.append(name)
    run('strip-debug', ['opt-18', '-strip-debug', a.out / 'source.bc', '-o', a.out / 'no-debug.bc'])
    run('no-debug', [*lower, a.out / 'no-debug.bc', '-o', a.out / 'no-debug-fixed.bc'])
    assert 'INTEGER_RESULT_ABI' not in (a.out / 'no-debug.log').read_text()
    exclusions.append('no_debug')

    # The real component linker sees void/opaque-pointer interfaces after
    # lowering. It must still reject a different logical result record and
    # different physical storage; equal rewritten LLVM signatures are not
    # enough. Keep the source and physical layout comparisons independent.
    (a.out / 'members').write_text('caller\nshared\n')
    source = 'struct pair { unsigned long long low, high; }; '
    for name, body in (
        ('caller', source + 'extern struct pair shared(struct pair); unsigned long long caller(unsigned long long x) { struct pair p={x,~x}; p=shared(p); return p.low^p.high; }'),
        ('matching', source + 'struct pair shared(struct pair p) { return p; }'),
        ('logical-mismatch', source.replace('low, high', 'low, other') + 'struct pair shared(struct pair p) { return p; }'),
    ):
        path = a.out / (name + '.c'); path.write_text(body + '\n')
        run(name + '-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', path, '-o', a.out / (name + '-source.bc')])
        # Clang does not attach a declaration DISubprogram. Use the product
        # extractor's complete declaration contract in a separately parsed
        # caller unit, as WK does, below.
        run(name + '-lower', [*lower, a.out / (name + '-source.bc'), '-o', a.out / (name + '.bc')])
    # The production extractor supplies complete declaration metadata before
    # each unit lowers its result ABI independently.
    joined = a.out / 'joined.c'
    joined.write_text(source + '__attribute__((noinline)) struct pair shared(struct pair p) { return p; } unsigned long long caller(unsigned long long x) { struct pair p={x,~x}; p=shared(p); return p.low^p.high; }\n')
    run('joined-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', joined, '-o', a.out / 'joined-source.bc'])
    run('caller-extract', [a.units.resolve(), '--input', a.out / 'joined-source.bc',
        '--out', a.out / 'extracted', '--select=1'])
    run('caller-unit-lower', [*lower, a.out / 'extracted/1.bc', '-o', a.out / 'caller.bc'])
    caller_ir = run('caller-ir', ['llvm-dis-18', a.out / 'caller.bc', '-o', '-'])
    assert 'ebpfos.integer.result' in caller_ir
    # Give a separately parsed callee an incompatible physical return form,
    # retaining its original source record. Before erasure the LLVM function
    # types differ; after erasure both have void/opaque-pointer signatures.
    original = run('matching-source-ir', ['llvm-dis-18', a.out / 'matching-source.bc', '-o', '-'])
    def incompatible(match):
        head = match[1].replace('{ i64, i64 }', '{ i32, i64 }', 1)
        body = re.sub(r'^  ret [^\n]+', '  ret { i32, i64 } { i32 0, i64 1 }', match[2], flags=re.M)
        return head + body + '}'
    physical, count = re.subn(r'(^define[^\n]*@shared\([^\n]*\{)(\n.*?)^}', incompatible,
                              original, flags=re.M | re.S)
    assert count == 1 and physical != original
    (a.out / 'physical-mismatch-source.ll').write_text(physical)
    run('physical-mismatch-lower', [*lower, a.out / 'physical-mismatch-source.ll', '-o', a.out / 'physical-mismatch.bc'])
    for name in ('matching', 'logical-mismatch', 'physical-mismatch'):
        (a.out / 'units.tsv').write_text('function\tunit\ncaller\tcaller.bc\nshared\t' + name + '.bc\n')
        run(name + '-link', [a.linker.resolve(), '--members', (a.out / 'members').resolve(),
            '--units', (a.out / 'units.tsv').resolve(), '--out', (a.out / (name + '-linked.bc')).resolve(),
            '--graph', (a.out / (name + '-graph.tsv')).resolve()], failure=name != 'matching')
    summary = dict(host_pairs=len(cases), differences=0, exclusions=exclusions,
                   matching_link=1, incompatible_links_rejected=2, idempotent=True,
                   native_return_abi_unchanged=True)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
