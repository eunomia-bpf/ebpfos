#!/usr/bin/env python3
"""Check the scope reader's annotated-result diagnostics, without compiling BPF."""
import argparse
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); args.out.mkdir(parents=True, exist_ok=True)
    source = args.out/'source.c'
    source.write_text('''struct node { unsigned value; struct node *next; };
struct node *plain(struct node *p) { return p; }
__attribute__((btf_decl_tag("loop:kernel_protocol")))
struct node *protocol(struct node *p) { return p; }
__attribute__((btf_decl_tag("unknown:contract")))
struct node *unknown(struct node *p) { return p; }
__attribute__((btf_decl_tag("loop:kernel_protocol")))
unsigned scalar(unsigned value) { return value; }
''')
    commands = []
    for argv in [
        ['clang-18', '-g', '-O1', '-emit-llvm', '-c', str(source), '-o', str(args.out/'source.bc')],
        [str(args.tool.resolve()), '--input', str(args.out/'source.bc'), '--report', str(args.out/'facts.jsonl')],
    ]:
        result = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(argv=argv, rc=result.returncode, stdout=result.stdout, stderr=result.stderr))
        (args.out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        result.check_returncode()
    facts = {r['function']: r for r in map(json.loads, (args.out/'facts.jsonl').read_text().splitlines())}
    expected = dict(plain=(True, True, False), protocol=(False, True, True),
                    unknown=(False, True, False), scalar=(False, False, True))
    for name, values in expected.items():
        actual = facts[name]
        assert tuple(actual[k] for k in ['address_result', 'diagnostic_without_function_tags', 'protocol_tag']) == values, actual
    (args.out/'results.json').write_text(json.dumps(dict(controls=len(expected), passed=True,
        source_instructions_changed=False, KVM_runs=0), indent=2)+'\n')


if __name__ == '__main__':
    main()
