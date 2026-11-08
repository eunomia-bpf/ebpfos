"""Lower sampled units on two sides and compare the code they produce.

Used to check that units carrying only the debug types their code uses
(tools/componentizer/whole_kernel/unit_debug_types.h) lower to the same code
as units carrying every reachable type, and that a changed lowering driver
gives the same results. For each sampled unit, both sides run every lowering
stage (tools/aot/lower_unit.py lower); the outcome stage, the lowered IR with
its string facts (type descriptions) and the BPF object's code and
relocations are compared.

usage: python3 experiments/edit-loop/unit_types_check.py TREE OUT BEFORE AFTER [--sample N]
       [--compiler DIR] [--before-code DIR] [--after-code DIR]
The code options name the checkout whose lowering runs each side (default: this one).
"""
import argparse
import json
import os
import random
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]


def lower(tree, compiler, code, source, unit):
    subprocess.run([sys.executable, '-m', 'tools.aot.lower_unit', '--compiler', str(compiler),
                    '--native', str(tree/'inputs/native.vmlinux'), '--source', str(source), '--unit', str(unit)],
                   cwd=code, env=dict(os.environ, PYTHONPATH=str(code)), stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)


def instructions(text):
    """IR lines in order and string facts (type descriptions) as a set, without numbering."""
    lines = [re.sub(r'![0-9]+', '!N', line) for line in text.splitlines()]
    code = [line for line in lines if not line.startswith('!')]
    facts = sorted(line.split(' = ', 1)[-1] for line in lines if line.startswith('!') and '!{!"' in line)
    return code + facts


def outcome(unit):
    result = unit/'result.json'
    stage = json.loads(result.read_text())['stage'] if result.is_file() else 'missing'
    ir = code = ''
    if (unit/'lowered.bc').is_file():
        ir = subprocess.run(['opt-18', '--strip-debug', '-S', str(unit/'lowered.bc'), '-o', '-'],
                            capture_output=True, text=True).stdout
        ir = '\n'.join(line for line in ir.splitlines() if not line.startswith(('; ModuleID', 'source_filename')))
    if (unit/'program.o').is_file():
        code = subprocess.run(['llvm-objdump-18', '-d', '-r', '--no-show-raw-insn', str(unit/'program.o')],
                              capture_output=True, text=True).stdout.split('\n', 2)[-1]
    return stage, ir, code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('tree', 'out', 'before', 'after'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--sample', type=int, default=300)
    parser.add_argument('--jobs', type=int, default=8)
    parser.add_argument('--compiler', type=Path, help="compiler tools; default TREE/compiler")
    parser.add_argument('--before-code', type=Path, default=HERE)
    parser.add_argument('--after-code', type=Path, default=HERE)
    args = parser.parse_args()
    names = sorted(path.name for path in args.before.glob('*.bc') if (args.after/path.name).is_file())
    random.seed(11)
    sample = random.sample(names, min(args.sample, len(names)))
    work = [(args.before_code, args.before/name, args.out/'before'/name[:-3]) for name in sample]
    work += [(args.after_code, args.after/name, args.out/'after'/name[:-3]) for name in sample]
    compiler = args.compiler or args.tree/'compiler'
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(lambda item: lower(args.tree, compiler, *item), work))
    rows = []
    for name in sample:
        before, after = outcome(args.out/'before'/name[:-3]), outcome(args.out/'after'/name[:-3])
        rows.append(dict(unit=name, stage_before=before[0], stage_after=after[0],
                         same_stage=before[0] == after[0], same_ir=instructions(before[1]) == instructions(after[1]),
                         same_code=before[2] == after[2]))
    summary = dict(sampled=len(rows), same_stage=sum(r['same_stage'] for r in rows),
                   same_ir=sum(r['same_ir'] for r in rows), same_code=sum(r['same_code'] for r in rows),
                   compiled_before=sum(r['stage_before'] == 'compiled' for r in rows),
                   compiled_after=sum(r['stage_after'] == 'compiled' for r in rows),
                   differing=[r for r in rows if not (r['same_stage'] and r['same_ir'] and r['same_code'])][:30])
    (args.out/'check.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=2)+'\n')
    print(json.dumps({k: v for k, v in summary.items() if k != 'differing'}))
    for row in summary['differing'][:10]:
        print(json.dumps(row))


if __name__ == '__main__':
    main()
