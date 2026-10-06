#!/usr/bin/env python3
"""Compiled helpers may be global or static in a component; host only."""
import argparse
import ctypes
from pathlib import Path
import subprocess
import tempfile

SOURCE = '''
const volatile int values[4] = {3, 5, 7, 11};
__attribute__((noinline)) int picked(unsigned index) { return values[index]; }
int first(void *ctx) { return picked(1); }
int second(void *ctx) { return picked(3); }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (args.out / 'commands.log').write_text('\n'.join(logs))
        assert result.returncode == 0, logs[-1]

    with tempfile.TemporaryDirectory(prefix='caller-context-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        (work / 'members').write_text('picked\nfirst\nsecond\n')
        (work / 'static').write_text('picked\n')
        run('clang', '-O1', '-g', '-fPIC', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        for mode in ('global', 'static'):
            command = [args.linker.resolve(), '--input', work / 'source.bc', '--members', work / 'members',
                       '--entry', 'first', '--entry', 'second', '--out', work / (mode + '.bc'),
                       '--graph', work / (mode + '.tsv')]
            if mode == 'static': command += ['--static-members', work / 'static']
            run(*command)
            run('opt', '-passes=verify', work / (mode + '.bc'), '-disable-output')
            run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / (mode + '.bc'), '-o', work / (mode + '.o'))
            run('clang', '-shared', '-fPIC', work / (mode + '.bc'), '-o', work / (mode + '.so'))
            lib = ctypes.CDLL(str(work / (mode + '.so')))
            for name, expected in [('first', 5), ('second', 11)]:
                function = getattr(lib, name)
                function.argtypes, function.restype = [ctypes.c_void_p], ctypes.c_int
                assert function(None) == expected
    print('CALLER_CONTEXT_HOST_PASS shared compiled helper global/static, BPF codegen and four host result comparisons; KVM unmeasured')


if __name__ == '__main__':
    main()
