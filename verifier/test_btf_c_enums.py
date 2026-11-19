"""Enum header round trips and standalone source-graph controls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.common import run_logged

SOURCE = '\nenum u8_kind {U8_ZERO=0,U8_LAST=6} __attribute__((packed));\nenum s8_kind {S8_MIN=-128,S8_LAST=7} __attribute__((packed));\nenum u16_kind : unsigned short {U16_ZERO=0,U16_LAST=7};\nenum s16_kind : short {S16_MIN=-32768,S16_LAST=7};\nenum u32_kind : unsigned int {U32_ZERO=0,U32_LAST=7};\nenum s32_kind : int {S32_MIN=-1,S32_LAST=7};\nenum u64_kind : unsigned long long {U64_ZERO=0,U64_LAST=7};\nenum s64_kind : long long {S64_MIN=-1,S64_LAST=7};\nstruct envelope {enum u8_kind u8;enum s8_kind s8;enum u16_kind u16;enum s16_kind s16;enum u32_kind u32;enum s32_kind s32;enum u64_kind u64;enum s64_kind s64;};\nunsigned evaluate(struct envelope *p){return p->u8;}\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-contract', type=Path, required=True)
    parser.add_argument('--imports', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    work = args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    run = partial(run_logged, failure=lambda result, label, expected:
                  RuntimeError(result.stderr.decode()))
    run(['make', '-C', ROOT/'verifier', '-j'+str(os.cpu_count() or 2), 'enum-types'], check=True)
    checker = ROOT/'.build/verifier/enum-types'
    (work/'source.c').write_text(SOURCE)
    common = ['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-eliminate-unused-debug-types']
    commands = [[*common, '-c', work/'source.c', '-o', work/'source.o'],
                [*common, '-emit-llvm', '-c', work/'source.c', '-o', work/'source.bc']]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for result in [pool.submit(run, command, check=True) for command in commands]:
            result.result()
    run([args.write_contract, '--audit-only', '--input', work/'source.bc',
         '--out', work/'audited.bc', '--report', work/'writes.tsv', '--btf', work/'source.o',
         '--header', work/'fixture.h', '--type', 'envelope'], check=True)
    header = (work/'fixture.h').read_text()
    for name, base in [('u8', 'unsigned char'), ('s8', 'signed char'),
                       ('u16', 'unsigned short'), ('s16', 'short'),
                       ('u32', 'unsigned int'), ('s32', 'int'),
                       ('u64', 'unsigned long long'), ('s64', 'long long')]:
        assert f'enum {name}_kind : {base} {{' in header, (name, header)
    tail = '\nextern unsigned evaluate(struct envelope *);unsigned use(struct envelope *p){return evaluate(p); }\n'
    (work/'caller.c').write_text(header+tail)
    run([*common, '-emit-llvm', '-c', work/'caller.c', '-o', work/'caller.bc'], check=True)
    run([args.imports, work/'caller.bc', work/'bound.bc', work/'source.bc'], check=True)
    run([checker, work/'caller.bc', work/'source.bc', 'envelope'], check=True)

    def compare(name, bitcode):
        result = run([checker, bitcode, work/'source.bc', 'envelope'], check=False)
        assert result.returncode == 1 and b'incompatible logical source prototype' in result.stderr, (
            name, result.returncode, result.stdout, result.stderr)
        output = work/(name+'-production.bc')
        production = run([args.imports, bitcode, output, work/'source.bc'], check=False)
        return dict(case=name, standalone_refused=True,
                    production_import_returncode=production.returncode,
                    production_output_written=output.exists())

    def changed(case):
        name, before, after = case
        assert before in header
        path = work/(name+'.c')
        path.write_text(header.replace(before, after, 1)+tail)
        bitcode = path.with_suffix('.bc')
        run([*common, '-emit-llvm', '-c', path, '-o', bitcode], check=True)
        return compare(name, bitcode)

    cases = [('u8_sign', 'enum u8_kind : unsigned char', 'enum u8_kind : signed char'),
             ('u16_sign', 'enum u16_kind : unsigned short', 'enum u16_kind : short'),
             ('u64_sign', 'enum u64_kind : unsigned long long', 'enum u64_kind : long long'),
             ('enum_value', 'U8_LAST = 6', 'U8_LAST = 5')]
    with ThreadPoolExecutor(max_workers=min(len(cases), os.cpu_count() or 2)) as pool:
        rows = list(pool.map(changed, cases))
    original = run(['llvm-dis-18', work/'caller.bc', '-o', '-'], check=True).stdout.decode()
    before = '!DIEnumerator(name: "S32_MIN", value: -1)'
    assert before in original
    (work/'bad-math.ll').write_text(original.replace(before,
        '!DIEnumerator(name: "S32_MIN", value: 18446744073709551615, isUnsigned: true)', 1))
    run(['llvm-as-18', work/'bad-math.ll', '-o', work/'bad-math.bc'], check=True)
    rows.append(compare('negative_vs_unsigned_all_ones', work/'bad-math.bc'))
    result = dict(named_enum_width_sign_cases=8, matching_production_imports=1,
                  standalone_incompatible_cases=rows,
                  scope='Host header/IR and disconnected full source-type comparator only; '
                        'production same-name imports bypass that comparison; no kernel execution')
    (work/'results.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result))
