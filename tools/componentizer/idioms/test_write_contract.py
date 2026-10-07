#!/usr/bin/env python3
"""Exercise exact scalar writes and refusal of unsupported closure contracts."""
import argparse
import subprocess
import resource
import tempfile
from pathlib import Path

PREFIX = 'struct record { unsigned long value, other; };\n'
CASES = {
    'scalar': ('r->value=x;', None),
    'partial': ('*(unsigned int *)&r->value=x;', 'write is not an exact scalar BTF field'),
    'span': ('*(__int128 *)r=x;', 'write is not an exact scalar BTF field'),
    'dynamic': ('((unsigned long *)r)[x]=x;', 'write has no exact argument/extent contract'),
    'pointer': ('*(void **)&r->value=r;', 'non-scalar or atomic store needs a separate contract'),
    'atomic': ('__atomic_store_n(&r->value,x,__ATOMIC_RELEASE);', 'non-scalar or atomic store needs a separate contract'),
    'external': ('extern void outside(struct record *); outside(r);', 'closure has an external implementation'),
}


def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='write-contract-') as directory:
        build = Path(directory)
        reference = build / 'reference.c'
        reference.write_text(PREFIX + 'void write(struct record *r,unsigned long x){r->value=x;}\n')
        subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-c', str(reference),
                        '-o', str(build / 'reference.o')], check=True)
        for name, (body, failure) in CASES.items():
            source = build / (name + '.c')
            source.write_text(PREFIX + 'void write(struct record *r,unsigned long x){' + body + '}\n')
            subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', str(source),
                            '-o', str(build / 'input.bc')], check=True)
            result = subprocess.run([str(args.tool.resolve()), '--input', str(build / 'input.bc'),
                '--out', str(build / 'output.bc'), '--report', str(build / 'fields.tsv'),
                '--btf', str(build / 'reference.o')], capture_output=True, text=True)
            if failure:
                assert result.returncode and failure in result.stderr, (name, result)
            else:
                assert result.returncode == 0, result.stderr
                assert '\tvalue\t0\t8\t0\t0\n' in (build / 'fields.tsv').read_text()
            print(name, 'PASS', flush=True)


if __name__ == '__main__':
    main()
