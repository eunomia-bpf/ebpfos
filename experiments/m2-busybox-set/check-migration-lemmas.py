#!/usr/bin/env python3
"""Symbolic tests of migration memory/integer lemmas, not a compiler verifier."""
import argparse
import json
from pathlib import Path
import sys
from canonical import digest

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--z3-python', type=Path, default=ROOT/'.build/m2-migration-proof/python')
    args = parser.parse_args()
    sys.path.insert(0, str(args.z3_python.resolve()))
    import z3 as z
    raw = args.out.resolve()
    raw.mkdir(parents=True, exist_ok=True)
    results = []

    def check(name, assumptions, conclusion, *, counterexample=False):
        solver = z.Solver()
        solver.add(*assumptions, z.Not(conclusion))
        (raw/(name+'.smt2')).write_text(solver.to_smt2())
        verdict = solver.check()
        expected = z.sat if counterexample else z.unsat
        row = {'lemma': name, 'expected': str(expected), 'result': str(verdict)}
        if verdict == z.sat:
            (raw/(name+'.model.txt')).write_text(str(solver.model())+'\n')
        results.append(row)
        (raw/'queries.json').write_text(json.dumps(results, indent=2)+'\n')
        if verdict != expected:
            raise ValueError(f'{name}: expected {expected}, got {verdict}')

    byte = z.BitVecSort(8)
    memory = z.Array('memory', z.IntSort(), byte)
    initial = z.Array('initial', z.IntSort(), byte)
    values = z.Array('values', z.IntSort(), byte)
    src, dst, old_size, new_size, offset, length, k, i = z.Ints(
        'src dst old_size new_size offset length k i')
    value = z.BitVec('value', 8)
    inside = lambda point, base, size: z.And(point >= base, point < base+size)
    disjoint = lambda a, n, b, m: z.Or(a+n <= b, b+m <= a)
    stored = z.Store(memory, dst+k, value)

    check('byte-store-value', [], z.Select(stored, dst+k) == value)
    check('byte-store-frame', [i != dst+k], z.Select(stored, i) == z.Select(memory, i))
    check('field-byte-within-extent', [offset >= 0, length > 0, offset+length <= new_size,
        k >= 0, k < length], inside(dst+offset+k, dst, new_size))
    check('disjoint-object-source-frame', [old_size > 0, new_size > 0,
        disjoint(src, old_size, dst, new_size), inside(dst+k, dst, new_size),
        inside(i, src, old_size), z.Select(memory, i) == z.Select(initial, i)],
        z.Select(stored, i) == z.Select(initial, i))
    # Pointwise invariant at arbitrary i; universal closure plus induction on k
    # gives arbitrary finite lengths, rather than testing a bounded byte count.
    prefix = lambda m, before, contents, base, count, index: z.If(
        inside(index, base, count), z.Select(m, index) == z.Select(contents, index-base),
        z.Select(m, index) == z.Select(before, index))
    zeros = z.K(z.IntSort(), z.BitVecVal(0, 8))
    check('zero-prefix-base', [], prefix(initial, initial, zeros, dst, 0, i))
    check('zero-prefix-step', [k >= 0, prefix(memory, initial, zeros, dst, k, i)],
        prefix(z.Store(memory, dst+k, z.BitVecVal(0, 8)), initial, zeros, dst, k+1, i))
    check('copy-prefix-base', [], prefix(initial, initial, values, dst, 0, i))
    check('copy-prefix-step', [k >= 0, prefix(memory, initial, values, dst, k, i)],
        prefix(z.Store(memory, dst+k, z.Select(values, k)), initial, values, dst, k+1, i))
    check('different-field-frame', [length > 0, old_size > 0,
        disjoint(dst, length, src, old_size), k >= 0, k < length,
        inside(i, src, old_size)], z.Select(stored, i) == z.Select(memory, i))
    # Nonwrapping abstract address intervals. The connection from valid machine
    # pointers/BV subtraction to these integers remains an emitter premise.
    overlap_guard = z.If(src <= dst, dst-src < old_size, src-dst < new_size)
    overlaps = z.And(src < dst+new_size, dst < src+old_size)
    check('ordered-interval-overlap', [old_size > 0, new_size > 0], overlap_guard == overlaps)

    valid_first, valid_second = z.Bools('valid_first valid_second')
    candidate = z.Store(memory, dst, value)
    check('all-ranges-before-writes', [z.Not(z.And(valid_first, valid_second))],
        z.If(z.And(valid_first, valid_second), candidate, memory) == memory)

    for narrow, wide in [(8, 16), (8, 32), (8, 64), (16, 32), (16, 64), (32, 64)]:
        x = z.BitVec(f'x_{narrow}_{wide}', narrow)
        y = z.BitVec(f'y_{narrow}_{wide}', wide)
        small = z.Extract(narrow-1, 0, y)
        for signed in (False, True):
            label = f"{'signed' if signed else 'unsigned'}-{narrow}-{wide}"
            extend = lambda item: z.SignExt(wide-narrow, item) if signed else z.ZeroExt(wide-narrow, item)
            check('widen-retained-bits-'+label, [], z.Extract(narrow-1, 0, extend(x)) == x)
            if signed:
                in_range = z.And(y >= z.BitVecVal(-(1 << (narrow-1)), wide),
                                 y <= z.BitVecVal((1 << (narrow-1))-1, wide))
            else:
                in_range = z.ULE(y, z.BitVecVal((1 << narrow)-1, wide))
            check('reverse-representability-'+label, [], (extend(small) == y) == in_range)

    for width in (8, 16, 32, 64):
        bits = z.BitVec(f'default_{width}', width)
        target = memory
        for index in range(width//8):
            target = z.Store(target, dst+index, z.Extract(index*8+7, index*8, bits))
        bytes_read = [z.Select(target, dst+index) for index in reversed(range(width//8))]
        decoded = z.Concat(*bytes_read) if len(bytes_read) > 1 else bytes_read[0]
        check(f'little-endian-store-load-{width}', [], decoded == bits)

    # Satisfiable negations are deliberate controls of missing hypotheses.
    check('control-aliased-zero-before-copy', [z.Select(memory, src) != 0, dst == src],
        z.Select(z.Store(memory, dst, z.BitVecVal(0, 8)), src) == z.Select(memory, src),
        counterexample=True)
    check('control-default-overlaps-retained', [value != z.Select(memory, dst)],
        z.Select(candidate, dst) == z.Select(memory, dst), counterexample=True)
    check('control-later-range-after-earlier-write', [valid_first, z.Not(valid_second),
        value != z.Select(memory, dst)], z.If(valid_first, candidate, memory) == memory,
        counterexample=True)
    current = z.Store(initial, src, value)
    check('control-reverse-stale-snapshot', [value != z.Select(initial, src)],
        z.Select(initial, src) == z.Select(current, src), counterexample=True)
    check('control-unstable-source', [value != z.Select(initial, src)],
        z.Select(z.Store(initial, src, value), src) == z.Select(initial, src), counterexample=True)

    source = ROOT/'tools/componentizer/migrate/version_pass.cpp'
    summary = {'z3_version': z.get_version_string(),
        'unsat_lemmas': sum(row['result'] == 'unsat' for row in results),
        'sat_counterexample_controls': sum(row['result'] == 'sat' for row in results),
        'emitter_sha256': digest(source), 'new_kvm_runs': 0, 'source_admission_gain': 0,
        'scope': 'Conditional unbounded-index byte/frame induction steps and all supported fixed-width integer pairs. Manual emitter correspondence; not translation validation, a whole-generator or switching proof.'}
    (raw/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    (raw/source.name).write_bytes(source.read_bytes())
    (raw/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
