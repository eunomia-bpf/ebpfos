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
    parser.add_argument('--implicit-callers-only', action='store_true')
    parser.add_argument('--numeric-readers-only', action='store_true')
    parser.add_argument('--packets', type=Path)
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
    if a.numeric_readers_only:
        assert a.packets
        run('source', ['clang-18', '-DINTEGER_RESULT_CALLER_BINDINGS',
                       '-DINTEGER_RESULT_DISTANCE_READS', '-O2', '-g',
                       '-fno-delete-null-pointer-checks', '-fno-unroll-loops',
                       '-emit-llvm', '-c', fixture, '-o', a.out/'source.bc'])
        run('result-abi', [*lower, a.out/'source.bc', '-o', a.out/'result.bc'])
        original=run('result-ir', ['llvm-dis-18', a.out/'result.bc', '-o', '-'])
        body=re.search(r'^define[^\n]*@integer_reader\(.*?^}',original,re.M|re.S)
        difference=re.search(r'(%\d+) = sub i64 %\d+, %\d+[^\n]*',body[0])
        assert difference
        location=re.search(r'!dbg (!\d+)',difference[0])[1]
        inserted='  %bad_address = inttoptr i64 '+difference[1]+' to ptr, !dbg '+location+'\n  store volatile i8 1, ptr %bad_address, !dbg '+location
        write=original.replace(difference[0],difference[0]+'\n'+inserted)
        escape=original.replace(difference[0],difference[0]+'\n  call void @unknown_distance(i64 '+difference[1]+'), !dbg '+location)+'\ndeclare void @unknown_distance(i64)\n'
        for name,text,expected in [('closed',original,True),('write',write,False),('escape',escape,False)]:
            path=a.out/(name+'.ll');path.write_text(text)
            run(name,['opt-18','-load-pass-plugin='+str(a.packets.resolve()),
                      '-passes=ebpfos-scalar-arg-packets,verify',path,'-o',a.out/(name+'.bc')])
            revised=run(name+'-ir',['llvm-dis-18',a.out/(name+'.bc'),'-o','-'])
            prototype=next(line for line in revised.splitlines() if line.startswith('define ') and '@integer_reader(' in line)
            assert ('%scalar_tail' in prototype)==expected,(name,prototype)
        summary=dict(readers=1,refusals=2,stock_admission_claim=False,kvm_execution_claim=False)
        (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary));return
    if a.implicit_callers_only:
        run('source', ['clang-18', '-DINTEGER_RESULT_CALLER_BINDINGS', '-O2', '-g',
                       '-fno-delete-null-pointer-checks', '-emit-llvm', '-c', fixture,
                       '-o', a.out / 'source.bc'])
        run('attributes', ['opt-18', '-passes=attributor,verify', a.out / 'source.bc',
                           '-o', a.out / 'attributes.bc'])
        original = run('attributes-ir', ['llvm-dis-18', a.out / 'attributes.bc', '-o', '-'])
        # Model the observed LTO marker loss. The actual caller allocation,
        # source bindings, stores and arguments remain unchanged.
        assert 'sret(%struct.large_result)' in original
        before = original.replace('sret(%struct.large_result) ', '')
        caller = re.search(r'(^define[^\n]*@integer_large_observe\([^\n]*\{)(\n.*?)^}',
                           before, re.M | re.S)
        declare = re.search(r'call void @llvm.dbg.assign\(metadata [^,]+, metadata (!\d+), metadata !DIExpression\(\), metadata !\d+, metadata ptr [^,]+, metadata !DIExpression\(\)\)', caller[2])
        assert declare
        expression = declare[0]
        fragment = expression.replace('!DIExpression()', '!DIExpression(DW_OP_LLVM_fragment, 0, 64)', 1)
        missing = before.replace(expression, fragment)
        # An equally sized, differently described caller object cannot stand
        # in for the callee's C result, even though its LLVM stores fit.
        variable = re.search(r'^'+re.escape(declare[1])+r' = .*type: (!\d+)[^\n]*', before, re.M)
        assert variable
        ids = [int(v) for v in re.findall(r'^!(\d+) =', before, re.M)]
        alternate = max(ids)+1
        mismatch = before.replace(variable[0], variable[0].replace('type: '+variable[1], 'type: !'+str(alternate)))
        mismatch += '\n!'+str(alternate)+' = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "other_result", size: 192)\n'
        # Refuse a short allocation, absent callsites and an escaping callable.
        short = before[:caller.start(2)]+caller[2].replace('alloca %struct.large_result', 'alloca [2 x i64]')+before[caller.end(2):]
        escaped = before+'\n@escaped_result = global ptr @integer_large\n'
        no_calls = before.replace('call fastcc void @integer_large(', 'call fastcc void @unavailable_large(')
        no_calls += '\ndeclare fastcc void @unavailable_large(ptr, i64, i64)\n'
        variants = [('complete', before, True), ('fragment', missing, False),
                    ('different_source', mismatch, False), ('short', short, False),
                    ('escaped', escaped, False), ('no_calls', no_calls, False)]
        for name, text, expected in variants:
            path=a.out/(name+'.ll'); path.write_text(text)
            run(name, [*lower, path, '-o', a.out/(name+'.bc')])
            actual='integer_sret_abi integer_large bytes=24' in (a.out/(name+'.log')).read_text()
            assert actual == expected, name
            if expected:
                run('complete-repeat', [*lower, a.out/'complete.bc', '-o', a.out/'complete-twice.bc'])
                run('complete-idempotent', ['llvm-diff-18', a.out/'complete.bc', a.out/'complete-twice.bc'])
        summary=dict(recovered=1, refusals=5, idempotent=True,
                     stock_admission_claim=False, kvm_execution_claim=False)
        (a.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
        print(json.dumps(summary)); return
    run('source', ['clang-18', '-O2', '-g', '-fPIC', '-emit-llvm', '-c', fixture,
                   '-o', a.out / 'source.bc'])
    before = run('before', ['llvm-dis-18', a.out / 'source.bc', '-o', '-'])
    run('lower', [*lower, a.out / 'source.bc', '-o', a.out / 'fixed.bc'])
    after = run('after', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    for name in ('integer_seed', 'integer_combine', 'integer_compact', 'integer_mix_compact'):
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
        assert 'INTEGER_RESULT_ABI integer_seed' not in (a.out / (name + '.log')).read_text()
        assert 'INTEGER_RESULT_ABI integer_combine' not in (a.out / (name + '.log')).read_text()
        exclusions.append(name)
    # A trailing register allocation pad is allowed only at the exact payload
    # end. A source record extending beyond it still needs its own ABI.
    wrong = re.sub(r'(!DICompositeType\(tag: DW_TAG_structure_type, name: "compact"[^\n]*)size: 80', r'\1size: 88', before)
    assert wrong != before
    (a.out / 'wrong_compact_extent.ll').write_text(wrong)
    run('wrong_compact_extent', [*lower, a.out / 'wrong_compact_extent.ll', '-o', a.out / 'wrong_compact_extent.bc'])
    assert 'INTEGER_RESULT_ABI integer_compact' not in (a.out / 'wrong_compact_extent.log').read_text()
    assert 'INTEGER_RESULT_ABI integer_mix_compact' not in (a.out / 'wrong_compact_extent.log').read_text()
    exclusions.append('wrong_compact_extent')
    run('strip-debug', ['opt-18', '-strip-debug', a.out / 'source.bc', '-o', a.out / 'no-debug.bc'])
    run('no-debug', [*lower, a.out / 'no-debug.bc', '-o', a.out / 'no-debug-fixed.bc'])
    assert 'INTEGER_RESULT_ABI' not in (a.out / 'no-debug.log').read_text()
    exclusions.append('no_debug')

    # Optimized debug expressions must cover every physical bit. Use
    # real Clang expression slices; changing their evidence
    # must not recover a logical argument by its name alone.
    expression = r'DW_OP_LLVM_convert, 16, DW_ATE_unsigned, DW_OP_LLVM_convert, 8, DW_ATE_unsigned, DW_OP_stack_value, DW_OP_LLVM_fragment, 64, 8'
    assert expression in before
    for name, text, symbol in (
        ('expression_gap', before.replace(expression, expression.replace('fragment, 64, 8', 'fragment, 65, 8')), 'integer_mix_compact'),
        ('expression_width', before.replace(expression, expression.replace('convert, 8,', 'convert, 7,')), 'integer_mix_compact'),
        ('expression_signed', before.replace(expression, expression.replace('DW_ATE_unsigned', 'DW_ATE_signed', 1)), 'integer_mix_compact'),
    ):
        assert text != before
        path = a.out / (name + '.ll'); path.write_text(text)
        run(name, [*lower, path, '-o', a.out / (name + '.bc')])
        assert ('fragment_value_abi ' + symbol) not in (a.out / (name + '.log')).read_text()
        exclusions.append(name)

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
    compact = 'struct compact { union { unsigned short words[4], mask; }; signed char frame; unsigned char mode:3, meta:5; }; '
    for name, definition in (
        ('compact-joined', compact + '__attribute__((noinline)) struct compact shared(struct compact p) { return p; } unsigned long long caller(unsigned long long x) { struct compact p={.words={x,x>>16,x>>32,x>>48},.frame=x>>8,.mode=x,.meta=x>>3}; p=shared(p); return p.words[0] ^ (unsigned char)p.frame ^ p.meta; }'),
        ('compact-matching', compact + 'struct compact shared(struct compact p) { return p; }'),
        ('compact-logical-mismatch', compact.replace('meta:5', 'other:5') + 'struct compact shared(struct compact p) { return p; }'),
    ):
        path = a.out / (name + '.c'); path.write_text(definition + '\n')
        run(name + '-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', path, '-o', a.out / (name + '-source.bc')])
        if name != 'compact-joined':
            run(name + '-lower', [*lower, a.out / (name + '-source.bc'), '-o', a.out / (name + '.bc')])
    run('compact-caller-extract', [a.units.resolve(), '--input', a.out / 'compact-joined-source.bc',
        '--out', a.out / 'compact-extracted', '--select=1'])
    run('compact-caller-lower', [*lower, a.out / 'compact-extracted/1.bc', '-o', a.out / 'compact-caller.bc'])
    for name in ('compact-matching', 'compact-logical-mismatch'):
        (a.out / 'compact-units.tsv').write_text('function\tunit\ncaller\tcompact-caller.bc\nshared\t' + name + '.bc\n')
        run(name + '-link', [a.linker.resolve(), '--members', (a.out / 'members').resolve(),
            '--units', (a.out / 'compact-units.tsv').resolve(), '--out', (a.out / (name + '-linked.bc')).resolve(),
            '--graph', (a.out / (name + '-graph.tsv')).resolve()], failure=name != 'compact-matching')
    summary = dict(host_pairs=len(cases), differences=0, exclusions=exclusions,
                   matching_link=2, incompatible_links_rejected=3, idempotent=True,
                   native_return_abi_unchanged=True)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
