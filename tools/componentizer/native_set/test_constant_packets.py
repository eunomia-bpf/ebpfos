#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One shortened-source/scalar-packet ABI family, with aliased global arguments."""
import argparse
import json
import subprocess
from pathlib import Path

SOURCE = r'''
typedef unsigned long word;
word fixed_a, fixed_b;
__attribute__((used,noinline)) word operation(word *p,word *a,word *b,word x,word y,word z,word t) {
 word value=*p*13+*a*17+*b*29+x*37+y*43+z*47+t*53;
 *p=value^(x>>7); *a+=y; *b^=z+t; return *p^*a^*b;
}
word oracle_full(word *p,word *a,word *b,word x,word y,word z,word t) {return operation(p,a,b,x,y,z,t);}
'''
DRIVER = r'''
#include <stdio.h>
typedef unsigned long word; extern word fixed_a,fixed_b;
extern word before_lowered(word*,word,word,word,word);
extern word after_lowered(word*,word,word,word,word);
int main(void) {
 unsigned aliases=0;
 for(unsigned i=0;i<8192;++i) {
  word seed=(word)i*0x9e3779b97f4a7c15UL;word x=~seed,y=seed*65537,z=seed>>3,t=seed^0xfedcba9876543210UL;
  fixed_a=~seed;fixed_b=seed*17;word p=seed*31;
  word *input=i%3==0?&p:i%3==1?&fixed_a:&fixed_b;
  word a=before_lowered(input,x,y,z,t), pa=p, aa=fixed_a, ba=fixed_b;
  fixed_a=~seed;fixed_b=seed*17;p=seed*31;
  word b=after_lowered(input,x,y,z,t);
  if(a!=b||p!=pa||fixed_a!=aa||fixed_b!=ba)return 1;
  aliases+=i%3!=0;
 }
 printf("result_store_pairs,8192\naliased_global_pairs,%u\ndifferences,0\n",aliases);return 0;
}
'''


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--exporter', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True)
        (out / (label + '.log')).write_bytes(result.stdout + result.stderr)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()
        return result.stdout.decode()

    run('controls', [args.tool, out])
    (out / 'family.c').write_text(SOURCE)
    (out / 'driver.c').write_text(DRIVER)
    (out / 'family.def').write_text('NATIVE_FUNCTION(operation, operation, 0)\n')
    (out / 'family.names').write_text('operation\n')
    run('source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', out / 'family.c', '-o', out / 'source.bc'])
    row = json.loads(run('export', [args.exporter, out / 'source.bc', out / 'family.def',
                                  out / 'family.names', out / 'native.bc', out / 'packet.def']))
    assert row['exported'] == 1, row
    run('same-body', ['llvm-diff-18', out / 'source.bc', out / 'native.bc', 'operation'])
    run('build', ['clang-18', '-O2', '-static', out / 'native.bc', out / 'seven-before.bc',
                  out / 'seven-after.bc', out / 'driver.c', '-o', out / 'family'])
    text = run('host-differential', [out / 'family'])
    assert text == 'result_store_pairs,8192\naliased_global_pairs,5461\ndifferences,0\n', text
    summary = dict(controls=11, host_pairs=8192, aliased_global_pairs=5461,
                   original_body_unchanged=True, kvm_claim=False)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
