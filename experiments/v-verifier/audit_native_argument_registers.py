#!/usr/bin/env python3
"""Read the actual argument states at saved native-pointee rejections."""
import argparse
import csv
import gzip
import json
import re
import tarfile
from collections import Counter
from pathlib import Path

CAUSE = 'btf_prototype: native argument pointee must be scalar or a scalar-only struct'
FAILURE = re.compile(r'arg#(\d+) pointer type (\S+) (.*?) must point to scalar, or struct with scalar')
CALL = re.compile(r'^\d+: .*\bcall ([^ #]+)#(\d+)')


def argument_state(log):
    lines = log.splitlines()
    failures = [(i, FAILURE.search(line)) for i, line in enumerate(lines)]
    stop, failure = next((i, match) for i, match in failures if match)
    register = 'R' + str(int(failure[1]) + 1)
    call_line, call = next((i, CALL.match(lines[i])) for i in range(stop - 1, -1, -1)
                           if CALL.match(lines[i]))
    state = re.compile(r'\b' + register + r'(?:_[a-z]+)?=([^ ]+)')
    state_line, value = next((i, match[1]) for i in range(call_line - 1, -1, -1)
                             if (match := state.search(lines[i])))
    kind = ('stack' if value.startswith('fp') else
            'scalar' if value.startswith('scalar') else
            'bounded_memory' if value.startswith('mem(') else
            'map_value' if value.startswith('map_value') else value.split('(')[0])
    return dict(argument=int(failure[1]), register=register, register_kind=kind,
                register_state=value, state_line=lines[state_line],
                native_function=call[1], native_btf_id=call[2],
                call_instruction=lines[call_line], pointee_kind=failure[2],
                pointee_name=failure[3], rejection=lines[stop])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--functions', type=Path, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--csv', type=Path, required=True)
    args = parser.parse_args()
    with args.functions.open() as stream:
        selected = {r['function'] for r in csv.DictReader(stream) if r['cause'] == CAUSE}
    with gzip.open(args.run / 'per-function.jsonl.gz', 'rt') as stream:
        rows = {str(r['id']): r for line in stream
                if (r := json.loads(line))['function'] in selected}
    evidence = []
    args.raw.mkdir(parents=True, exist_ok=True)
    for archive in sorted((args.run / 'kvm').glob('*.tar.gz')):
        with tarfile.open(archive) as saved:
            for member in saved:
                unit = Path(member.name).stem
                if not member.isfile() or not member.name.endswith('.verifier') or unit not in rows:
                    continue
                data = saved.extractfile(member).read()
                root = rows[unit]
                record = dict(function=root['function'], unit_id=unit,
                              own_body_verdict=root['own_body_verdict'],
                              **argument_state(data.decode()),
                              saved_evidence=str(archive) + ':' + member.name)
                evidence.append(record)
                (args.raw / (unit + '.verifier.gz')).write_bytes(gzip.compress(data, mtime=0))
    assert len(evidence) == len(selected) == len(rows)
    assert len({r['function'] for r in evidence}) == len(evidence)
    evidence.sort(key=lambda r: (r['register_kind'], r['function']))
    with args.csv.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(evidence[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(evidence)
    summary = dict(group_size=len(evidence), register_kinds=dict(Counter(
        r['register_kind'] for r in evidence)), new_execution=False,
        newly_admitted=0, differential_run=False)
    (args.raw / 'summary.json.gz').write_bytes(gzip.compress(
        json.dumps(summary, indent=2).encode(), mtime=0))
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
