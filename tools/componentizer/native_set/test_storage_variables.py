#!/usr/bin/env python3
"""Duplicate descriptions must agree with the loader and one live allocation."""
import argparse, csv, gzip, json, subprocess
from pathlib import Path

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['fixture', 'before', 'after', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    commands, rows = [], []
    def run(label, command):
        command = list(map(str, command))
        q = subprocess.run(command, capture_output=True)
        commands.append(dict(label=label, argv=command, rc=q.returncode))
        (a.out / (label + '.log.gz')).write_bytes(gzip.compress(q.stdout + q.stderr))
        (a.out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        q.check_returncode(); return q.stdout
    source = a.out / 'source.c'
    source.write_text('struct cell_type { unsigned long value; };\n'
                      'struct cell_type cell = {19};\n'
                      'unsigned long read_cell(void) { return cell.value; }\n')
    run('source', ['clang-18', '-O1', '-g', '-target', 'bpf', '-emit-llvm', '-c',
                   source, '-o', a.out / 'source.bc'])
    modes = ['unique', 'duplicate', 'graph', 'same-contract', 'field', 'width',
             'type-contract', 'extern', 'linkage', 'contract', 'none', 'init', 'exit',
             'percpu', 'tls', 'tls-bss', 'extent', 'outside', 'loader-unallocated', 'two-allocations',
             'repeated-allocation', 'retired-second']
    for mode in modes:
        native = a.out / (mode + '.btf')
        run(mode + '-fixture', [a.fixture, mode, native])
        for arm, tool in [('before', a.before), ('after', a.after)]:
            output = a.out / (mode + '-' + arm + '.bc')
            receipts = json.loads(run(mode + '-' + arm, [tool, a.out / 'source.bc', native, output]))
            bound = any(r.get('symbol') == 'cell' and r['status'] == 'typed kernel symbol'
                        for r in receipts)
            expected = mode == 'unique' or arm == 'after' and mode in ['duplicate', 'graph']
            assert bound == expected, (mode, arm, receipts)
            run(mode + '-' + arm + '-bodies', ['llvm-diff-18', a.out / 'source.bc', output, 'read_cell'])
            rows.append(dict(case=mode, arm=arm, bound=int(bound), body_equal=1, kernel_executed=0))
    with (a.out / 'verdicts.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    print('storage variable cases=22 arms=44; conflicting contracts and allocations stay refused')

if __name__ == '__main__':
    main()
