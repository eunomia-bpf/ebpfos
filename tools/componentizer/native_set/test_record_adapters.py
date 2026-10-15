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
 p.add_argument('--owned-frames',action='store_true')
 a=p.parse_args();w=a.out;w.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,argv):
  argv=list(map(str,argv));v=subprocess.run(argv,capture_output=True);commands.append(dict(label=label,argv=argv,rc=v.returncode));(w/(label+'.log')).write_bytes(v.stdout+v.stderr);(w/'commands.json').write_text(json.dumps(commands,indent=2));v.check_returncode();return v.stdout.decode()
 (w/'source.c').write_text(SOURCE)
 run('native',['clang-18','-O1','-g','-fno-eliminate-unused-debug-types','-c',w/'source.c','-o',w/'native.o'])
 run('btf',[a.pahole,'-J',w/'native.o'])
 names=['abi_value','abi_result','abi_wide','abi_pointer','abi_variadic','abi_missing']
 (w/'native.def').write_text(''.join('NATIVE_FUNCTION('+n+', '+n+', 0)\n' for n in names))
 run('generate',[a.generator,w/'native.o',w/'native.def',w/'adapters.c',w/'manifest.json',*(['--owned-frames'] if a.owned_frames else [])])
 rows={x['native']:x for x in json.load(open(w/'manifest.json'))['entries']}
 assert sum('adapter' in x for x in rows.values())==4,rows
 assert rows['abi_missing']['reason']=='no unique image FUNC'
 assert rows['abi_variadic']['reason']=='void or variadic value slot'
 if a.owned_frames:assert all(rows[n]['adapter_flags']=='0' for n in names[:4])
 driver=['#include <stdio.h>\n#include "adapters.c"\nextern void oracle(unsigned,unsigned long,unsigned long*);\nint main(void) {unsigned long state=0x123456789abcdefUL;unsigned pairs=0;\nfor(unsigned i=0;i<4096;i++)for(unsigned kind=0;kind<4;kind++){\nstate^=state<<13;state^=state>>7;state^=state<<17;word seed=state;\nword expected[3],actual[3]={0};oracle(kind,seed,expected);struct pair p={seed,~seed};struct box b={seed^17};\nswitch(kind){\n']
 inputs=['.arg0=p','.arg0=p,.arg1=seed*19','.arg0=seed,.arg1=~seed,.arg2=seed*3,.arg3=seed*5,.arg4=seed*7,.arg5=seed*11,.arg6=seed*13,.arg7=seed*17','.arg0=p,.arg1=&b,.arg2=seed*3,.arg3=seed*5,.arg4=seed*7,.arg5=seed*11']
 for kind,n in enumerate(names[:4]):
  x=rows[n];driver.append('case '+str(kind)+': {')
  if a.owned_frames:
   driver.append('struct '+x['record']+' *owned='+x['allocation']+'();if(!owned)return 2;*owned=(struct '+x['record']+'){'+inputs[kind]+'};if('+x['adapter']+'(owned))return 3;struct '+x['record']+' frame=*owned;'+x['release']+'(owned);')
  else:driver.append('struct '+x['record']+' frame={'+inputs[kind]+'};'+x['adapter']+'(&frame);')
  driver.append('actual[0]=frame.result.first;actual[1]=frame.result.second;' if kind==1 else 'actual[0]=frame.result;')
  driver.append('break;}\n')
 driver.append('}actual[2]=b.value;for(unsigned j=0;j<3;j++)if(actual[j]!=expected[j])return 1;pairs++;}\nprintf("record_adapter_pairs=%u mismatches=0\\n",pairs);return 0;}\n')
 (w/'driver.c').write_text(''.join(driver))
 memory=[]
 if a.owned_frames:
  # Host diagnostic backing only. The image check uses the real kzalloc/kfree
  # implementation, never this allocator or a substituted verifier.
  (w/'host-memory.c').write_text('#include <stdlib.h>\nvoid *__ebpfos_native_frame_alloc(unsigned long size){return calloc(1,size);}\nvoid __ebpfos_native_frame_free(void *p){free(p);}\n')
  memory=[w/'host-memory.c']
 run('family-build',['clang-18','-O2','-g','-static',w/'driver.c',w/'native.o',*memory,'-o',w/'family'])
 output=run('host-family',[w/'family']);assert 'record_adapter_pairs=16384 mismatches=0' in output
 if a.owned_frames:
  prefix='#define EBPFOS_RECORD_KSYMS\n#include "adapters.c"\n#define SEC(n) __attribute__((section(n),used))\nextern struct box *__ebpfos_abi_box(void) __attribute__((section(".ksyms")));\n'
  # Every input word is supplied by the host; output starts at byte 176 in
  # the existing component context. This is a family PoC, not a Linux entry.
  for kind,n in enumerate(names[:4]):
   x=rows[n];code=prefix+'SEC("syscall") int record_case(unsigned long *ctx){word seed=ctx[0];struct '+x['record']+' *frame='+x['allocation']+'();if(!frame)return -12;'
   if kind==3:code+='struct box *b=__ebpfos_abi_box();if(!b){'+x['release']+'(frame);return -12;}b->value=seed^17;'
   assignments=[['arg0.first=seed','arg0.second=~seed'],['arg0.first=seed','arg0.second=~seed','arg1=seed*19'],['arg0=seed','arg1=~seed','arg2=seed*3','arg3=seed*5','arg4=seed*7','arg5=seed*11','arg6=seed*13','arg7=seed*17'],['arg0.first=seed','arg0.second=~seed','arg1=b','arg2=seed*3','arg3=seed*5','arg4=seed*7','arg5=seed*11']][kind]
   code+=''.join('frame->'+v+';' for v in assignments)
   code+='int rc='+x['adapter']+'(frame);if(rc){'+x['release']+'(frame);return rc;}'
   code+='ctx[22]=frame->result.first;ctx[23]=frame->result.second;' if kind==1 else 'ctx[22]=frame->result;ctx[23]=0;'
   code+='ctx[24]=b->value;' if kind==3 else 'ctx[24]=seed^17;'
   code+=x['release']+'(frame);return 0;}\nchar LICENSE[] SEC("license")="GPL";\n'
   (w/('bpf-'+str(kind)+'.c')).write_text(code)
  x=rows['abi_pointer'];y=rows['abi_value']
  variants={
   'null': 'int rc='+x['adapter']+'(frame);'+x['release']+'(frame);return rc==-22?0:1;',
   'leak':'return 0;',
   'scalar-pointer':'frame->arg1=(struct box *)ctx[0];'+x['release']+'(frame);return 0;',
   'after-release':x['release']+'(frame);return '+x['adapter']+'(frame);',
   'wrong-record':y['adapter']+'((struct '+y['record']+' *)frame);'+x['release']+'(frame);return 0;',
  }
  for label,body in variants.items():
   (w/('bpf-'+label+'.c')).write_text(prefix+'SEC("syscall") int record_case(unsigned long *ctx){struct '+x['record']+' *frame='+x['allocation']+'();if(!frame)return -12;'+body+'}\nchar LICENSE[] SEC("license")="GPL";\n')
  controls=[]
  for label,definition,reason in [
    ('effect','NATIVE_FUNCTION(abi_pointer, abi_pointer, KF_RELEASE)\n','effect-bearing'),
    ('contract','NATIVE_FUNCTION(abi_pointer, abi_pointer, 0)\nNATIVE_ARG(abi_pointer, 1, "arg:nullable")\n','argument contract'),
  ]:
   (w/(label+'.def')).write_text(definition)
   run(label,[a.generator,w/'native.o',w/(label+'.def'),w/(label+'.c'),w/(label+'.json'),'--owned-frames'])
   row=json.load(open(w/(label+'.json')))['entries'][0];assert row['status']=='refused' and reason in row['reason'];controls.append(dict(control=label,reason=row['reason']))
  (w/'annotations.c').write_text('struct box {unsigned long value;};\n__attribute__((used)) unsigned long named(struct box *pointer__opt){return pointer__opt->value;}\n__attribute__((used,btf_decl_tag("contract"))) unsigned long tagged(struct box *p){return p->value;}\n__attribute__((used,btf_decl_tag("bpf_kfunc"))) unsigned long registered(struct box *p){return p->value;}\n')
  run('annotations-native',['clang-18','-O1','-g','-c',w/'annotations.c','-o',w/'annotations.o'])
  run('annotations-btf',[a.pahole,'-J',w/'annotations.o'])
  (w/'annotations.def').write_text('NATIVE_FUNCTION(named, named, 0)\nNATIVE_FUNCTION(tagged, tagged, 0)\nNATIVE_FUNCTION(registered, registered, 0)\n')
  run('annotations',[a.generator,w/'annotations.o',w/'annotations.def',w/'annotations-generated.c',w/'annotations.json','--owned-frames'])
  for row in json.load(open(w/'annotations.json'))['entries']:
   if row['native']=='registered':assert 'adapter' in row;controls.append(dict(control=row['native'],reason='registration marker preserves ordinary frame generation'))
   else:assert row['status']=='refused' and 'annotated' in row['reason'];controls.append(dict(control=row['native'],reason=row['reason']))
  (w/'owned-controls.json').write_text(json.dumps(controls,indent=2))
 (w/'summary.json').write_text(json.dumps(dict(adapters=4,refusals=2,host_pairs=16384,kernel_admission=False,pointer_record_validation_pending=True),indent=2));print(output,end='')
if __name__=='__main__':main()
