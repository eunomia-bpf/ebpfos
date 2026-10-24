#!/usr/bin/env python3
"""Compare fixed-array entry descriptions without changing source code or data."""
import argparse
import gzip
import json
import subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--controls', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    def run(label, command):
        command = list(map(str, command))
        q = subprocess.run(command, capture_output=True)
        (out / (label + '.log.gz')).write_bytes(gzip.compress(
            json.dumps(dict(argv=command, rc=q.returncode)).encode() + b'\n' + q.stdout + q.stderr))
        assert q.returncode == 0, (label, q.stderr.decode())
        return q.stdout

    run('controls', [a.controls.resolve(), out])
    schema = 'struct matrix {unsigned long values[2][3];unsigned long guard;};\n'
    (out / 'oracle.c').write_text(schema + '''unsigned long matrix_entry(struct matrix *p) {
unsigned long next=p->values[1][2]+17;p->values[1][2]=next;return p->values[0][0]^next;
}
''')
    (out / 'driver.c').write_text('#include <stdio.h>\n' + schema + '''
extern unsigned long matrix_entry(struct matrix *);
int main(void){for(unsigned long seed=0;seed<4096;++seed){
struct matrix object;for(unsigned j=0;j<6;++j)object.values[j/3][j%3]=
(seed*0x9e3779b97f4a7c15UL+j*0x123456789abcdefUL)^(seed<<(j+5));
object.guard=~seed;printf("%016lx",matrix_entry(&object));
for(unsigned j=0;j<6;++j)printf(",%016lx",object.values[j/3][j%3]);
printf(",%016lx\\n",object.guard);}return 0;}
''')
    run('oracle-build', ['clang-18', '-O2', out / 'oracle.c', out / 'driver.c', '-o', out / 'oracle'])
    reference = run('oracle-run', [out / 'oracle'])
    assert len(reference.splitlines()) == 4096
    for arm in ['before', 'after']:
        source = out / ('matrix-body-' + arm + '.bc')
        run(arm + '-host-build', ['clang-18', '-target', 'x86_64-pc-linux-gnu', '-O2',
                                source, out / 'driver.c', '-o', out / arm])
        assert run(arm + '-host-run', [out / arm]) == reference
        obj = out / (arm + '.o')
        run(arm + '-bpf', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', source, '-o', obj])
        run(arm + '-text', ['llvm-objcopy-18', '--dump-section=.text=' + str(out / (arm + '.text')),
                           obj, out / (arm + '-copy.o')])
    run('body-diff', ['llvm-diff-18', out / 'matrix-body-before.bc', out / 'matrix-body-after.bc'])
    assert (out / 'before.text').read_bytes() == (out / 'after.text').read_bytes()
    result = dict(controls=73, host_pairs=8192, mismatches=0,
                  equal_BPF_instruction_bytes=(out / 'after.text').stat().st_size, KVM=False)
    (out / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
