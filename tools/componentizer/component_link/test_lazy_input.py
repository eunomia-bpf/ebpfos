#!/usr/bin/env python3
"""Lazy image reading preserves selected bodies, imports, data and refusals."""
import argparse
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='component-lazy-input-') as folder:
        work = Path(folder)
        source = work/'source.c'
        source.write_text('''
extern long foreign(long);
long shared[2] = {7, 11};
long helper(long n) { return n + shared[0]; }
long other(long n) { return n * 3; }
long (*callback)(long) = other;
long root(long n) { return helper(n) + foreign(n) + callback(n); }
''')
        subprocess.run(['clang-18', '-g', '-O0', '-emit-llvm', '-c', source,
                        '-o', work/'source.bc'], check=True)
        for label, members in [('leaf', ['helper']), ('calls', ['root', 'helper']),
                               ('all', ['root', 'helper', 'other']),
                               ('missing', ['absent'])]:
            (work/'members').write_text('\n'.join(members)+'\n')
            outputs = []
            for lazy in (False, True, None):
                argv = [args.tool.resolve(), '--input', work/'source.bc',
                        '--members', work/'members', '--entry', members[0],
                        '--out', work/'output.bc', '--graph', work/'graph.tsv']
                if lazy is not None:
                    argv.append('--lazy-input='+str(lazy).lower())
                result = subprocess.run(argv, capture_output=True)
                outputs.append((result.returncode, result.stdout, result.stderr,
                                (work/'output.bc').read_bytes() if not result.returncode else None,
                                (work/'graph.tsv').read_bytes() if not result.returncode else None))
            assert outputs[0] == outputs[1] == outputs[2], label
            assert bool(outputs[0][0]) == (label == 'missing'), label
            print(label, 'PASS')
        # Data alias discovery runs after selected bodies are materialized.
        (work/'alias.ll').write_text('''@storage = global i64 7
@view = external global i64
define i64 @root() { %x = load i64, ptr @view
ret i64 %x }
''')
        subprocess.run(['llvm-as-18', work/'alias.ll', '-o', work/'alias.bc'], check=True)
        (work/'members').write_text('root\n')
        for label, symbols in [('alias', 'storage\t1000\nview\t1000\n'),
                               ('invalid-alias', 'storage\t1000\nview\t1000\nview\t1000\n')]:
            (work/'symbols').write_text(symbols)
            outputs = []
            for lazy in (False, True, None):
                argv = [args.tool.resolve(), '--input', work/'alias.bc',
                        '--members', work/'members', '--entry', 'root',
                        '--data-symbols', work/'symbols', '--out', work/'output.bc',
                        '--graph', work/'graph.tsv']
                if lazy is not None:
                    argv.append('--lazy-input='+str(lazy).lower())
                result = subprocess.run(argv, capture_output=True)
                outputs.append((result.returncode, result.stderr,
                                (work/'output.bc').read_bytes() if not result.returncode else None,
                                (work/'graph.tsv').read_bytes() if not result.returncode else None))
            assert outputs[0] == outputs[1] == outputs[2], label
            assert bool(outputs[0][0]) == (label == 'invalid-alias'), label
            print(label, 'PASS')


if __name__ == '__main__':
    main()
