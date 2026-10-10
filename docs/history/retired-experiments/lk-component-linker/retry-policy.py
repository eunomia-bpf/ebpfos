#!/usr/bin/env python3
"""Orchestrate a localized caller-context retry through the C++ linker.

Only stock-verifier logs and compiler policy reports are read by Python.
C++ changes LLVM/BTF linkage; llc emits the object without ELF post-processing.
A retry is not admission and requires another stock KVM load.
"""
import argparse
import csv
import json
from pathlib import Path
import re
import subprocess

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())


def rejected_member(text, entries):
    if "LK_BUNDLE_REJECT" not in text and not re.search(r"LK_COMPONENT_RESULT .*rc=-[0-9]+", text):
        raise ValueError("no failed bundle admission in supplied console")
    selected = {row["symbol"]: row["policy"] for row in entries}
    candidate = None
    for line in text.splitlines():
        direct = re.search(r"Caller passes invalid args into func#\d+ \('([^']+)'\)", line)
        validating = re.search(r"Validating ([\w.$]+)\(\) func#\d+", line)
        safe = re.search(r"Func#\d+ \('([^']+)'\) is safe for any args", line)
        if direct:
            candidate = direct[1]
        elif validating:
            candidate = validating[1]
        elif safe and safe[1] == candidate:
            candidate = None
    if candidate not in selected or selected[candidate] != "global":
        raise ValueError("rejection is not localized to a selected global member")
    return candidate



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--console', type=Path, required=True)
    parser.add_argument('--layout', type=Path, required=True)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--linker', type=Path, default=ROOT / '.build/lk-component-linker/link')
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    with args.layout.open() as table:
        reader = csv.DictReader(table, delimiter='\t')
        columns = reader.fieldnames
        layout = list(reader)
    args.work.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    bitcode = args.work.resolve() / 'retry.bc'
    obj = args.work.resolve() / 'component.o'
    if bitcode == args.input.resolve():
        raise ValueError('retry work must preserve the original input')
    for path in (obj, bitcode, args.out / 'policy-decision.json'):
        path.unlink(missing_ok=True)
    member = rejected_member(args.console.read_text(), [
        {'symbol': row['function'], 'policy': row['policy']} for row in layout])

    def run(stage, command):
        completed = subprocess.run(list(map(str, command)), text=True,
                                   capture_output=True, cwd=ROOT)
        (args.out / (stage + '.log')).write_text(
            'COMMAND ' + ' '.join(map(str, command)) + '\n' + completed.stdout + completed.stderr)
        completed.check_returncode()
        return completed.stdout

    decision = json.loads(run('policy', [args.linker.resolve(), '--input', args.input.resolve(),
        '--caller-context-retry', member, '--out', bitcode]))
    run('codegen', ['llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', bitcode, '-o', obj])
    for row in layout:
        if row['function'] == member:
            row['policy'] = decision['policy']
    with (args.out / 'layout.tsv').open('w') as table:
        writer = csv.DictWriter(table, fieldnames=columns, delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(layout)
    decision.update(raw_rejection=str(args.console.resolve()), object=str(obj),
                    programs_loaded=0, admitted_functions=0, per_call_cost_ns=None,
                    composed_count=0)
    (args.out / 'policy-decision.json').write_text(json.dumps(decision, indent=2) + '\n')
    print(json.dumps(decision), flush=True)


if __name__ == '__main__':
    main()
