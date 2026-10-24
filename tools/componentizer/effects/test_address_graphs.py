#!/usr/bin/env python3
"""Exact source address graphs; no index, lifetime or verifier proof."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.effects.contract import compare

SOURCE = '''
struct state { unsigned long value; unsigned long *next; };
unsigned long *entry(struct state *s, unsigned long *p, unsigned long *q,
                     unsigned long index, int choose) {
 unsigned long *result;
 if (choose) result = p + index;
 else result = q;
 s->next = result;
 return result;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reader', 'host', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, rows = [], []

    def run(label, argv, data=None, expected=0):
        argv = list(map(str, argv))
        result = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        assert result.returncode == expected, (label, result.returncode, result.stderr)
        return result.stdout

    cases = {
        'unchanged': (SOURCE, True, True),
        'source-location': ('\n/* relocated */\n' + SOURCE, True, True),
        'other-index': (SOURCE.replace('p + index', 'p + index + 1'), False, True),
        'other-base': (SOURCE.replace('p + index', 'q + index'), False, True),
        'other-alternative': (SOURCE.replace('else result = q;', 'else result = p;'), False, True),
        'other-condition': (SOURCE.replace('if (choose)', 'if (index)'), False, True),
        'other-pointer-return': (SOURCE.replace('return result;', 'return q;'), False, True),
        'other-pointer-store': (SOURCE.replace('s->next = result;', 's->next = q;'), False, True),
        'undefined-alternative': (SOURCE.replace('else result = q;', ''), False, False),
        'erased-alternative': (SOURCE.replace('else result = q;', 'else result = (unsigned long *)index;'), False, False),
        'merged-memory': (SOURCE.replace('s->next = result;', '*result = index;'), False, False),
        'indexed-memory': (SOURCE.replace('s->next = result;', 'p[index] = index;'), False, False),
        'loaded-memory': (SOURCE.replace('s->next = result;', '*s->next = index;'), False, False),
        'unknown-call': (SOURCE.replace('s->next = result;', 'extern void opaque(void *); opaque(result);'), False, False),
        'loop': (SOURCE.replace('s->next = result;',
                               'while (index--) result++; s->next = result;'), False, True),
    }
    # Keep both CFG merges and optimized pointer selects under test. Neither
    # graph form may be discarded merely because its values are pointers.
    for mode in ('merge', 'select'):
        baseline = None
        for name, (source, expected, complete) in cases.items():
            stem = mode + '-' + name
            path = out / (stem + '.c')
            path.write_text(source)
            raw, bitcode, effects = [out / (stem + suffix) for suffix in ('-raw.bc', '.bc', '.json')]
            flags = ['-O1', '-g', '-fno-discard-value-names']
            if mode == 'merge':
                flags += ['-Xclang', '-disable-llvm-passes']
            run(stem + '-compile', ['clang-18', *flags, '-emit-llvm', '-c', path, '-o', raw])
            run(stem + '-promote', ['opt-18', '-passes=sroa,mem2reg', raw, '-o', bitcode])
            run(stem + '-read', [args.reader.resolve(), '--input', bitcode, '--function', 'entry',
                                '--shared-state', '--output', effects])
            current = json.loads(effects.read_text())
            if baseline is None:
                baseline = current
                serialized = json.dumps(current)
                assert ('pointer_merge' if mode == 'merge' else 'select:ptr') in serialized
                assert 'indexed-field(' in serialized
            result = compare(baseline, current)
            host = json.loads(run(stem + '-host', [args.host.resolve()],
                                  json.dumps(dict(old=baseline, new=current))))
            own = compare(current, current)
            self_host = json.loads(run(stem + '-self-host', [args.host.resolve()],
                                       json.dumps(dict(old=current, new=current))))
            assert current['complete'] == complete, (stem, current['unresolved'])
            assert result['allowed'] == host['allowed'] == expected, (stem, result, host)
            assert own['allowed'] == self_host['allowed'] == complete, (stem, own, self_host)
            rows.append(dict(case=stem, complete=int(complete), allowed=int(expected),
                             self_allowed=int(own['allowed']), reason=result['reason'], kvm_runs=0))
    with (out / 'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows), kvm_runs=0)))


if __name__ == '__main__':
    main()
