#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One native ABI family, with literal NULLs and aliased live pointers.

The guard is an explicit test stand-in. Host transport diagnostics establish
neither real L1 target validation nor stock BPF admission.
"""
import argparse
import json
from pathlib import Path
import subprocess

DRIVER=r'''
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
typedef unsigned long word;
struct packet { word scalar,target,status; };
word oracle5(word*a,word*unused,word*b,word*c,word*d,word x) {
 word r=x+*a+3**b+5**c+7**d+(unused?*unused:31);
 *a^=r;*b+=r;*c^=x;*d+=1;return r;
}
word oracle6(word*a,word x,word*unused,word*b,word*unused2,word*c,word*d) {
 word r=x+11**a+13**b+17**c+19**d+(unused?*unused:23)+(unused2?*unused2:29);
 *d^=r;*c+=r;*b^=x;*a+=3;return r;
}
extern word FIVE(word*,word*,word*,word*,struct packet*);
extern word SIX(word*,word*,word*,word*,struct packet*);
extern void FIVE_type(void),SIX_type(void);
bool ebpfos_checked_function(word target,word type) {
 return (target==(word)&oracle5 && type==(word)&FIVE_type)||
        (target==(word)&oracle6 && type==(word)&SIX_type);
}
int main(void) {
 unsigned pairs=0,aliases=0,refused=0;
 for(unsigned i=0;i<8192;++i) {
  word before[4]={i+1,i*3+2,i*7+3,i*13+4},after[4];
  for(unsigned j=0;j<4;++j)after[j]=before[j];
  unsigned a=i&3,b=(i>>2)&3,c=(i>>4)&3,d=(i>>6)&3;
  struct packet p={i*37+19,(i&1?(word)&oracle5:(word)&oracle6),1};
  word x=(i&1)?oracle5(before+a,0,before+b,before+c,before+d,p.scalar):
    oracle6(before+a,p.scalar,0,before+b,0,before+c,before+d);
  word y=(i&1)?FIVE(after+a,after+b,after+c,after+d,&p):SIX(after+a,after+b,after+c,after+d,&p);
  if(x!=y || p.status)return 1;
  for(unsigned j=0;j<4;++j)if(before[j]!=after[j])return 2;
  pairs++;aliases+=(a==b||a==c||a==d||b==c||b==d||c==d);
 }
 for(unsigned which=0;which<2;++which)for(unsigned invalid=0;invalid<3;++invalid) {
  word values[4]={3,5,7,11};struct packet p={13,invalid==0?0:invalid==1?1:(which?(word)&oracle5:(word)&oracle6),1};
  word result=which?SIX(values,values+1,values+2,values+3,&p):FIVE(values,values+1,values+2,values+3,&p);
  if(result || p.status!=1 || values[0]!=3 || values[1]!=5 || values[2]!=7 || values[3]!=11)return 3;
  refused++;
 }
 printf("result_store_pairs,%u\naliased_pairs,%u\ninvalid_target_refusals,%u\ndifferences,0\n",pairs,aliases,refused);
 return 0;
}
'''

def main():
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('--tool',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    receipts=[]
    def run(label,argv):
        argv=list(map(str,argv));result=subprocess.run(argv,capture_output=True)
        (out/(label+'.log')).write_bytes(result.stdout+result.stderr)
        receipts.append(dict(label=label,argv=argv,rc=result.returncode))
        (out/'commands.json').write_text(json.dumps(receipts,indent=2)+'\n')
        result.check_returncode();return result.stdout.decode()
    controls=json.loads(run('controls',[args.tool.resolve(),out/'family.btf',out/'native.bc',out/'caller.bc']))
    driver=DRIVER.replace('FIVE',controls['five_entry']).replace('SIX',controls['six_entry'])
    (out/'driver.c').write_text(driver)
    run('build',['clang-18','-O2',out/'native.bc',out/'driver.c','-o',out/'family'])
    diagnostic=run('host-differential',[out/'family'])
    assert 'result_store_pairs,8192' in diagnostic and 'differences,0' in diagnostic,diagnostic
    run('bpf-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',out/'caller.bc','-o',out/'caller.o'])
    from test_checked_dispatch import bpf_metrics
    metrics=bpf_metrics(out/'caller.o',expected_calls=4)
    assert metrics['deepest_direct_r10_offset']<=32,metrics
    print(json.dumps(dict(controls=controls['controls'],host_differential=diagnostic,
                         bpf=metrics,guard='test stand-in',kvm=False,admission_measured=False)))

if __name__=='__main__':main()
