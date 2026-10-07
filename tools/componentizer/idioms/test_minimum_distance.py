#!/usr/bin/env python3
"""Host controls for bounds of an unsigned minimum distance in a closed graph."""
import argparse
import json
import subprocess
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    def run(label,argv):
        result=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
        (out/(label+'.log')).write_text(result.stdout+result.stderr)
        result.check_returncode()
        return result.stdout+result.stderr
    ir='declare i32 @llvm.umin.i32(i32,i32)\n'
    ir+='declare i32 @llvm.smin.i32(i32,i32)\n'
    ir+='declare i32 @llvm.usub.sat.i32(i32,i32)\n'
    cases=(('distance','umin','%a','%b','%a'),
        ('reverse','umin','%b','%a','%a'),
        ('signed','smin','%a','%b','%a'),
        ('other','umin','%b','0','%a'),
        ('undefined','umin','undef','%b','undef'),
        ('poisoned','umin','%a','poison','%a'))
    for name,intrinsic,left,right,operand in cases:
        ir+=f'''define internal i32 @{name}(i32 noundef %a,i32 noundef %b) {{
 %min=call i32 @llvm.{intrinsic}.i32(i32 {left},i32 {right})
 %difference=sub i32 {operand},%min
 ret i32 %difference
}}
define i32 @entry_{name}(i32 noundef %a,i32 noundef %b) {{
 %small=and i32 %a,15
 %other=and i32 %b,31
 %result=call i32 @{name}(i32 %small,i32 %other)
 ret i32 %result
}}
'''
    ir+='''define internal i32 @saturated(i32 noundef %a,i32 noundef %b) {
 %difference=call i32 @llvm.usub.sat.i32(i32 %a,i32 %b)
 ret i32 %difference
}
define i32 @entry_saturated(i32 noundef %a,i32 noundef %b) {
 %small=and i32 %a,15
 %other=and i32 %b,31
 %result=call i32 @saturated(i32 %small,i32 %other)
 ret i32 %result
}
'''
    (out/'before.ll').write_text(ir)
    result=run('lower',['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=ebpfos-private-scalar-ranges,verify',out/'before.ll','-S','-o',out/'after.ll'])
    names={line.split()[1] for line in result.splitlines() if line.startswith('private_scalar_range ')}
    assert names=={'distance','reverse','saturated'},result
    assert all('maximum=15' in line for line in result.splitlines() if line.startswith('private_scalar_range ')),result
    again=run('repeat',['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=ebpfos-private-scalar-ranges,verify',out/'after.ll','-S','-o',out/'again.ll'])
    assert 'private_scalar_ranges recovered=0' in again,again
    (out/'driver.c').write_text('''#include <stdint.h>
#include <stdio.h>
extern uint32_t entry_distance(uint32_t,uint32_t),entry_reverse(uint32_t,uint32_t),entry_saturated(uint32_t,uint32_t);
int main(void) {
 uint32_t values[]={0,1,2,15,16,17,255,65535,0x7fffffff,0x80000000,0xfffffffe,0xffffffff};
 uint64_t hash=0; unsigned pairs=0;
 for(unsigned i=0;i<12;++i)for(unsigned j=0;j<12;++j) {
  uint32_t a=values[i],b=values[j],x=a&15,y=b&31,want=x-(x<y?x:y);
  if(entry_distance(a,b)!=want || entry_reverse(a,b)!=want || entry_saturated(a,b)!=want)return 1;
  hash=hash*131+want;++pairs;
 }
 uint32_t state=1;
 for(unsigned i=0;i<10000;++i) {
  state=state*1664525+1013904223;uint32_t a=state;
  state=state*1664525+1013904223;uint32_t b=state,x=a&15,y=b&31,want=x-(x<y?x:y);
  if(entry_distance(a,b)!=want || entry_reverse(a,b)!=want || entry_saturated(a,b)!=want)return 2;
  hash=hash*131+want;++pairs;
 }
 printf("%u %llu\\n",pairs,(unsigned long long)hash);return 0;
}
''')
    outputs=[]
    for stem in ('before','after'):
        run('build-'+stem,['clang-18','-O2',out/(stem+'.ll'),out/'driver.c','-o',out/stem])
        outputs.append(run('run-'+stem,[out/stem]))
    assert outputs[0]==outputs[1],outputs
    (out/'summary.json').write_text(json.dumps({'controls':7,'repeat_changes':0,
        'pairs':10144,'forms':3,'differences':0,'oracle':outputs[0].strip()},indent=2)+'\n')
    print('7 controls, 10144 pairs in three forms, idempotence PASS')


if __name__=='__main__':
    main()
