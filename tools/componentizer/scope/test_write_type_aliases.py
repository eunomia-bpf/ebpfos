#!/usr/bin/env python3
"""A merged LLVM record name cannot establish a source write's nominal type."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
from tools.common import run_recorded

SOURCE = '''
struct left { unsigned long first, second; };
struct right { unsigned long first, second; };
void left_write(struct left *p) {p->second=1;}
void right_write(struct right *p) {p->second=2;}
void erased(void *p) {*(unsigned long *)p=3;}
void cast_write(struct right *p) {((struct left *)p)->second=4;}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        commands.append(dict(argv=result.args, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out/'commands.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()

    (out/'source.c').write_text(SOURCE)
    run_recorded(['clang-18', '-g', '-O1', '-Xclang', '-disable-llvm-passes', '-emit-llvm', '-c', out / 'source.c', '-o', out / 'frontend.bc'], commands, out / 'commands.json')
    run_recorded(['opt-18', '-passes=sroa,mem2reg,simplifycfg', out / 'frontend.bc', '-S', '-o', out / 'source.ll'], commands, out / 'commands.json')
    original = (out/'source.ll').read_text()
    # Reproduce layout sharing in a fixture, retaining each source debug type.
    merged = '\n'.join(line for line in original.splitlines()
                       if not line.startswith('%struct.right =')).replace('%struct.right', '%struct.left')
    variants = dict(original=original, merged=merged,
                    suffix=original.replace('%struct.left', '%struct.left.123'),
                    unavailable=merged.replace('metadata ptr %0, metadata',
                                               'metadata ptr undef, metadata'))
    assert variants['unavailable'] != merged
    rows = []
    for name, source in variants.items():
        unit = out/(name+'.ll'); report = out/(name+'.jsonl'); unit.write_text(source)
        run_recorded([args.tool.resolve(), '--input', unit, '--report', report], commands, out / 'commands.json')
        records = {r['function']:r['aliases'] for r in map(json.loads, report.read_text().splitlines())}
        assert not records['left_write'] and not records['erased']
        # An explicit source cast is also reported; the reader cannot decide
        # that a nominal mismatch is erroneous or authorize a type from it.
        assert bool(records['cast_write']) == (name != 'unavailable')
        if name == 'merged':
            assert len(records['right_write']) == 1
            alias = records['right_write'][0]
            assert alias['source_type'] == 'right' and alias['IR_type'] == 'struct.left'
        else:
            assert not records['right_write']
        rows.append(dict(case=name, passed=True, affected_functions=sum(bool(v) for v in records.values()),
                         authority_granted=0, verifier_runs=0))
    with (out/'results.csv').open('w') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows), passed=True, verifier_runs=0)))
