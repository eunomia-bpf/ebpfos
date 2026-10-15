#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One BTF-driven record-adapter family; kernel admission is a separate check."""
import argparse,json,subprocess
from pathlib import Path
SOURCE=r'''
typedef unsigned long word;
struct pair {word first,second;};
struct box {word value;};
__attribute__((used,noinline)) word abi_value(struct pair p) {return p.first^(p.second*17);}
__attribute__((used,noinline)) struct pair abi_result(struct pair p,word key) {
 return (struct pair){p.first+key,p.second^(key*0x123456789abcdefUL)};
}
__attribute__((used,noinline)) word abi_wide(word a,word b,word c,word d,word e,word f,word g,word h) {
 return ((a+b*3)^(c+d*7))+((e+f*13)^(g+h*17));
}
__attribute__((used,noinline)) word abi_pointer(struct pair p,struct box *b,word a,word c,word d,word e) {
 b->value=(b->value^p.first)*17+p.second+a+c*3+d*7+e*13;
 return b->value^(p.first>>19);
}
__attribute__((used,noinline)) void abi_variadic(word key,...) {(void)key;}
void oracle(unsigned kind,word seed,word out[3]) {
 struct pair p={seed,~seed};struct box b={seed^17};out[1]=0;
 switch(kind) {
 case 0:out[0]=abi_value(p);break;
 case 1:{struct pair result=abi_result(p,seed*19);out[0]=result.first;out[1]=result.second;break;}
 case 2:out[0]=abi_wide(seed,~seed,seed*3,seed*5,seed*7,seed*11,seed*13,seed*17);break;
 default:out[0]=abi_pointer(p,&b,seed*3,seed*5,seed*7,seed*11);break;
 }out[2]=b.value;
}
'''
def main():
 p=argparse.ArgumentParser(__doc__)
 for name in ['generator','pahole','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();w=a.out;w.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,argv):
  argv=list(map(str,argv));v=subprocess.run(argv,capture_output=True);commands.append(dict(label=label,argv=argv,rc=v.returncode));(w/(label+'.log')).write_bytes(v.stdout+v.stderr);(w/'commands.json').write_text(json.dumps(commands,indent=2));v.check_returncode();return v.stdout.decode()
 (w/'source.c').write_text(SOURCE)
 run('native',['clang-18','-O1','-g','-fno-eliminate-unused-debug-types','-c',w/'source.c','-o',w/'native.o'])
 run('btf',[a.pahole,'-J',w/'native.o'])
 names=['abi_value','abi_result','abi_wide','abi_pointer','abi_variadic','abi_missing']
 (w/'native.def').write_text(''.join('NATIVE_FUNCTION('+n+', '+n+', 0)\n' for n in names))
 run('generate',[a.generator,w/'native.o',w/'native.def',w/'adapters.c',w/'manifest.json'])
 rows={x['native']:x for x in json.load(open(w/'manifest.json'))['entries']}
 assert sum('adapter' in x for x in rows.values())==4,rows
 assert rows['abi_missing']['reason']=='no unique image FUNC'
 assert rows['abi_variadic']['reason']=='void or variadic value slot'
 driver=['#include <stdio.h>\n#include "adapters.c"\nextern void oracle(unsigned,unsigned long,unsigned long*);\nint main(void) {unsigned long state=0x123456789abcdefUL;unsigned pairs=0;\nfor(unsigned i=0;i<4096;i++)for(unsigned kind=0;kind<4;kind++){\nstate^=state<<13;state^=state>>7;state^=state<<17;word seed=state;\nword expected[3],actual[3]={0};oracle(kind,seed,expected);struct pair p={seed,~seed};struct box b={seed^17};\nswitch(kind){\n']
 inputs=['.arg0=p','.arg0=p,.arg1=seed*19','.arg0=seed,.arg1=~seed,.arg2=seed*3,.arg3=seed*5,.arg4=seed*7,.arg5=seed*11,.arg6=seed*13,.arg7=seed*17','.arg0=p,.arg1=&b,.arg2=seed*3,.arg3=seed*5,.arg4=seed*7,.arg5=seed*11']
 for kind,n in enumerate(names[:4]):
  x=rows[n];driver.append('case '+str(kind)+': {struct '+x['record']+' frame={'+inputs[kind]+'};'+x['adapter']+'(&frame);')
  driver.append('actual[0]=frame.result.first;actual[1]=frame.result.second;' if kind==1 else 'actual[0]=frame.result;')
  driver.append('break;}\n')
 driver.append('}actual[2]=b.value;for(unsigned j=0;j<3;j++)if(actual[j]!=expected[j])return 1;pairs++;}\nprintf("record_adapter_pairs=%u mismatches=0\\n",pairs);return 0;}\n')
 (w/'driver.c').write_text(''.join(driver))
 run('family-build',['clang-18','-O2','-g','-static',w/'driver.c',w/'native.o','-o',w/'family'])
 output=run('host-family',[w/'family']);assert 'record_adapter_pairs=16384 mismatches=0' in output
 (w/'summary.json').write_text(json.dumps(dict(adapters=4,refusals=2,host_pairs=16384,kernel_admission=False,pointer_record_validation_pending=True),indent=2));print(output,end='')
if __name__=='__main__':main()
