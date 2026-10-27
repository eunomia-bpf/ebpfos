#!/usr/bin/env python3
"""Reproduce scope-record loss at both function ABI replacement sites."""
import argparse
import json
from pathlib import Path
import re
import subprocess


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--baseline', type=Path,
                        help='Optional pre-repair executable to reproduce the losses')
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    fixtures = Path(__file__).resolve().parents[1] / 'idioms/fixtures'
    commands = []

    def run(label, argv, expected_rc=0):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        (args.out / (label + '.stdout')).write_text(result.stdout)
        (args.out / (label + '.stderr')).write_text(result.stderr)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (args.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert result.returncode == expected_rc, (label, result.returncode, result.stderr)
        return result.stdout

    records = []
    states = {'absent': None, 'empty': '', 'composed': '!"A", !"B", !"C", !"D", !"E", !"F"',
              'unknown': '!"unknown"', 'nonstring': 'i32 7'}
    for fixture, function in [('scalar_arg_packets', 'seven'),
                              ('scalar_arg_pointer_tail', 'six_pointer_offsets')]:
        source = args.out / (fixture + '.ll')
        run(fixture + '-source', ['clang-18', '-target', 'bpf', '-O2', '-g',
            '-S', '-emit-llvm', fixtures / (fixture + '.c'), '-o', source])
        text = source.read_text()
        number = max(map(int, re.findall(r'^!(\d+) =', text, re.M))) + 1
        for state, operands in states.items():
            label = fixture + '-' + state
            module = args.out / (label + '.ll')
            annotated = text
            if operands is not None:
                annotated = re.sub(r'^(define .*) \{$',
                    lambda match: match[1] + f' !ebpfos.verifier.scope !{number} {{',
                    text, flags=re.M)
                annotated += f'\n!{number} = !{{{operands}}}\n'
            module.write_text(annotated)
            manifest = args.out / (label + '.tsv')
            manifest.write_text(f'{label}\t{function}\t{module.resolve()}\n')
            before = (json.loads(run(label + '-baseline', [args.baseline, manifest]))
                      if args.baseline else None)
            after = json.loads(run(label + '-candidate', [args.candidate, manifest]))
            assert not after['retargeted_for_abi_replay']
            assert after['record_retained']
            assert after['record_before'] == after['record_after'] == (operands is not None)
            if before is not None:
                assert not before['retargeted_for_abi_replay']
                assert before['without_scope_SHA256'] == after['without_scope_SHA256']
                if operands is not None:
                    assert before['record_before'] and not before['record_after']
            records.append(dict(fixture=fixture, state=state, baseline=before, candidate=after))
        native = args.out / (fixture + '-native.ll')
        native.write_text(text.replace('target triple = "bpf"',
                                       'target triple = "x86_64-unknown-linux-gnu"'))
        native_manifest = args.out / (fixture + '-native.tsv')
        native_manifest.write_text(f'native\t{function}\t{native.resolve()}\n')
        for arm in ['baseline', 'candidate']:
            tool = getattr(args, arm)
            if tool is None:
                continue
            run(fixture + '-' + arm + '-native-refused', [tool, native_manifest], expected_rc=9)
            native_record = json.loads(run(fixture + '-' + arm + '-retargeted',
                                          [tool, native_manifest, '--retarget']))
            assert native_record['retargeted_for_abi_replay']
    (args.out / 'results.json').write_text(json.dumps(records, indent=2) + '\n')
    print('both ABI replacements preserve five scope-record states' +
          ('; remaining bitcode is identical' if args.baseline else ''))


if __name__ == '__main__':
    main()
