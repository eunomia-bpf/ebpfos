#!/usr/bin/env python3
"""Host controls for exhaustive transfer of source-bounded scalar domains."""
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
    ir=''
    for name,selector,guard in (
        ('coupled','%mode','ule'),('independent','%other','ule'),
        ('signed','%mode','sle'),('wide','%mode','wide'),
        ('undefined','undef','ule'),('poisoned','poison','ule')):
        bound=127 if guard=='wide' else 1
        predicate='ule' if guard=='wide' else guard
        ir+=f'''define internal i32 @read_{name}(ptr noundef %cell) {{
 %value=load i32,ptr %cell
 ret i32 %value
}}
define i32 @entry_{name}(i32 noundef %mode,i32 noundef %other) {{
 %allowed=icmp {predicate} i32 %mode,{bound}
 %other.allowed=icmp ule i32 %other,1
 %both=and i1 %allowed,%other.allowed
 br i1 %both,label %yes,label %no
yes:
 %cell=alloca i32
 %zero=icmp eq i32 %mode,0
 %part=select i1 %zero,i32 4,i32 2
 %selector=and i32 {selector},31
 %shift=or i32 %part,%selector
 %capacity=shl i32 1,%shift
 %mask=sub i32 %capacity,1
 store i32 %mask,ptr %cell
 %result=call i32 @read_{name}(ptr %cell)
 ret i32 %result
no:
 ret i32 0
}}
'''
    # Undef must not be hidden in a producer callee by ordinary inlining.
    ir+='''define internal i32 @bad_producer() {
 %choice=and i32 undef,31
 ret i32 %choice
}
define internal i32 @read_return_undefined(ptr noundef %cell) {
 %value=load i32,ptr %cell
 ret i32 %value
}
define i32 @entry_return_undefined() {
 %cell=alloca i32
 %value=call i32 @bad_producer()
 store i32 %value,ptr %cell
 %result=call i32 @read_return_undefined(ptr %cell)
 ret i32 %result
}
define internal i32 @read_stored_undefined(ptr noundef %cell) {
 %value=load i32,ptr %cell
 ret i32 %value
}
define i32 @entry_stored_undefined() {
 %cell=alloca i32
 store i32 undef,ptr %cell
 %result=call i32 @read_stored_undefined(ptr %cell)
 ret i32 %result
}
'''
    # Same private definition is reached by two different producer contexts.
    ir+='''define internal i32 @shared(ptr noundef %cell) {
 %value=load i32,ptr %cell
 ret i32 %value
}
define i32 @entry_shared(i32 noundef %mode) {
 %allowed=icmp ule i32 %mode,1
 br i1 %allowed,label %yes,label %no
yes:
 %cell=alloca i32
 %zero=icmp eq i32 %mode,0
 %part=select i1 %zero,i32 4,i32 2
 %shift=or i32 %part,%mode
 %capacity=shl i32 1,%shift
 %mask=sub i32 %capacity,1
 store i32 %mask,ptr %cell
 %a=call i32 @shared(ptr %cell)
 store i32 31,ptr %cell
 %b=call i32 @shared(ptr %cell)
 %result=add i32 %a,%b
 ret i32 %result
no:
 ret i32 0
}
'''
    (out/'before.ll').write_text(ir)
    log=run('lower',['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=ebpfos-private-scalar-ranges,verify',out/'before.ll','-S','-o',out/'after.ll'])
    rows={line.split()[1]:line for line in log.splitlines() if line.startswith('private_scalar_range ')}
    assert 'maximum=15' in rows['read_coupled'],log
    assert 'maximum=31' in rows['read_independent'],log
    assert 'maximum=31' in rows['shared'] and 'contexts=2' in rows['shared'],log
    finite={line.split()[1] for line in log.splitlines() if line.startswith('private_scalar_finite ')}
    assert 'read_coupled' in finite,log
    assert not finite & {'read_wide','read_signed','read_undefined','read_poisoned'},log
    assert not rows.keys() & {'read_undefined','read_poisoned','read_return_undefined',
                             'read_stored_undefined'},log
    again=run('repeat',['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=ebpfos-private-scalar-ranges,verify',out/'after.ll','-S','-o',out/'again.ll'])
    assert 'private_scalar_ranges recovered=0' in again,again
    (out/'driver.c').write_text('''#include <stdint.h>
#include <stdio.h>
extern uint32_t entry_coupled(uint32_t,uint32_t),entry_independent(uint32_t,uint32_t);
extern uint32_t entry_wide(uint32_t,uint32_t),entry_signed(uint32_t,uint32_t),entry_shared(uint32_t);
int main(void) {
 uint64_t hash=0;unsigned cases=0;
 for(uint32_t mode=0;mode<256;++mode)for(uint32_t other=0;other<4;++other) {
  uint32_t part=mode==0?4:2;
  uint32_t coupled=(mode<=1 && other<=1)?(1U<<(part|(mode&31)))-1:0;
  uint32_t independent=(mode<=1 && other<=1)?(1U<<(part|(other&31)))-1:0;
  uint32_t wide=(mode<=127 && other<=1)?(1U<<(part|(mode&31)))-1:0;
  if(entry_coupled(mode,other)!=coupled || entry_independent(mode,other)!=independent ||
     entry_signed(mode,other)!=coupled || entry_wide(mode,other)!=wide ||
     (other<=1 && entry_shared(mode)!=(mode<=1?coupled+31:0)))return 1;
  hash=hash*131+coupled+independent+wide;++cases;
 }
 uint32_t edges[]={0x7fffffff,0x80000000,0xfffffffe,0xffffffff};
 for(unsigned i=0;i<4;++i) {
  uint32_t mode=edges[i],part=mode==0?4:2;
  uint32_t want=(int32_t)mode<=1?(1U<<(part|(mode&31)))-1:0;
  if(entry_signed(mode,0)!=want || entry_coupled(mode,0) || entry_independent(mode,0) ||
     entry_wide(mode,0) || entry_shared(mode))return 2;
  hash=hash*131+want;++cases;
 }
 printf("%u %llu\\n",cases,(unsigned long long)hash);return 0;
}
''')
    outputs=[]
    for stem in ('before','after'):
        run('build-'+stem,['clang-18','-O2',out/(stem+'.ll'),out/'driver.c','-o',out/stem])
        outputs.append(run('run-'+stem,[out/stem]))
    assert outputs[0]==outputs[1],outputs
    (out/'summary.json').write_text(json.dumps({'controls':9,'cases':1028,
        'differences':0,'idempotent':True,'oracle':outputs[0].strip()},indent=2)+'\n')
    print('9 controls, 1028 host cases, idempotence PASS')


if __name__=='__main__':
    main()
