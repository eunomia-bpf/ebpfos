#!/usr/bin/env python3
"""Exercise a noncanonical SSA use-list order across bitcode output."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

IR = '''target triple = "x86_64-pc-linux-gnu"
define i32 @entry(i32 %value) {
entry:
  %first = add i32 %value, 1
  %second = mul i32 %value, 3
  %result = xor i32 %first, %second
  ret i32 %result
  uselistorder i32 %value, { 1, 0 }
}
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['writer', 'previous-writer', 'compare', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args(); out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    (out / 'source.ll').write_text(IR)
    (out / 'names.json').write_text(json.dumps(dict(fixture=['entry'])))
    commands, summaries = [], {}

    def run(argv):
        argv = list(map(str, argv)); result = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(argv=argv, exit=result.returncode, stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode(); return result.stdout

    for label, writer in [('previous', args.previous_writer), ('preserved', args.writer)]:
        run([writer.resolve(), '--input', out / 'source.ll', '--mode', 'inventory',
             '--report', out / (label + '-source.jsonl'), '--output', out / (label + '.bc')])
        summaries[label] = json.loads(run([args.compare.resolve(), '--before', out / 'source.ll',
            '--after', out / (label + '.bc'), '--names', out / 'names.json',
            '--report', out / (label + '-comparison.jsonl'), '--frozen', out / (label + '-frozen.csv')]))
    conditions = {
        'previous_writer_drops_explicit_order': summaries['previous']['use_order_changes'] == 1,
        'preserving_writer_retains_order': summaries['preserved']['use_order_changes'] == 0,
        'both_keep_detailed_IR_hash': all(x['hash_changes'] == 0 for x in summaries.values()),
    }
    assert all(conditions.values()), summaries
    with (out / 'results.csv').open('w') as f:
        writer = csv.writer(f, lineterminator='\n'); writer.writerow(['case', 'passed'])
        writer.writerows((name, int(condition)) for name, condition in conditions.items())
    print(json.dumps(dict(controls=len(conditions), passed=True, verifier_runs=0)))


if __name__ == '__main__':
    main()
