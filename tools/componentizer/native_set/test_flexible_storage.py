#!/usr/bin/env python3
"""Prove flexible allocation identity and C-prefix binding on host fixtures."""
import argparse,gzip,json,subprocess,os
from pathlib import Path

def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--projector',type=Path,required=True);p.add_argument('--bind',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 commands=[];rows=[]
 def run(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);commands.append(dict(label=label,argv=args,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));(a.out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));r.check_returncode();return r.stdout
 source=''
 for name,kind,count in [('one','unsigned long',1),('two','unsigned long',2),('four','unsigned long',4),('narrow','unsigned int',2),('signed_tail','long',3)]:
  source+=f'struct record_{name} {{ unsigned long count; {kind} tail[]; }};\n'
  source+=('static ' if name=='one' else '')+f'struct record_{name} {name}={{7,{{'+','.join(str(i+1) for i in range(count))+'}};\n'
  source+=f'unsigned long read_{name}(void){{return {name}.count+{name}.tail[0]+{name}.tail[{count-1}];}}\n'
 source+='struct header { unsigned long count; }; struct record_nested { struct header head; unsigned long tail[]; }; struct record_nested nested={{7},{1,2}}; unsigned long read_nested(void){return nested.head.count;}\n'
 source+='int main(void){return 0;}\n'
 (a.out/'source.c').write_text(source)
 run('native',['clang-18','-O0','-g','-no-pie',a.out/'source.c','-o',a.out/'native'])
 run('source',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 root=Path(__file__).resolve().parents[3];generator=a.out/'generator'
 run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',generator])
 cases=['positive','fixed-tail','misplaced-tail','wrong-offset','wrong-extent','wrong-section','init-storage','extern','variable-contract','pointer-tail','ambiguous-root']
 for mode in cases:
  old,fresh,image,out=[a.out/(mode+x) for x in ['.old','.fresh','.elf','.btf']]
  run(mode+'-vocabulary',[generator,a.out/'native',mode,old,fresh]);run(mode+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(old),a.out/'native',image]);added=run(mode+'-project',[a.projector,image,fresh,out]);names=[x.split(b'\t')[0].decode() for x in added.splitlines()]
  assert len(names)==(6 if mode=='positive' else 1 if mode=='fixed-tail' else 5 if mode=='ambiguous-root' else 0),(mode,names)
  if mode=='fixed-tail':assert names==['one']  # Existing exact-size static rule, not a flexible match.
  if mode=='positive':
   complete=a.out/'complete.elf';run('complete-image',['llvm-objcopy-18','--update-section=.BTF='+str(out),image,complete]);bound=json.loads(run('bind',[a.bind,a.out/'source.bc',complete,a.out/'bound.bc']))
   expected={'one','two','four','narrow','signed_tail','nested'}
   assert {x['symbol'] for x in bound if x['status']=='typed kernel symbol'}==expected,bound
   run('bodies',['llvm-diff-18',a.out/'source.bc',a.out/'bound.bc',*[f'read_{x}' for x in sorted(expected)]])
   repeated=a.out/'repeated.btf';assert not run('repeat',[a.projector,complete,fresh,repeated]);assert repeated.read_bytes()==out.read_bytes()
   text=run('bound-ir',['llvm-dis-18',a.out/'bound.bc','-o','-']).decode();assert 'arg:trusted' not in text and 'arg:nonnull' not in text
   for name in expected:
    line=next(x for x in text.splitlines() if x.startswith('@'+name+' ='));assert '.ksyms' in line and 'external' in line,line
   # Incompatible source types and allocation tails keep the real binding refused.
   for label,change in [('source-prefix',lambda s:s.replace('unsigned long count;','long count;')),('source-fixed',lambda s:s.replace('tail[]','tail[4]')),('source-tail',lambda s:s.replace('7,{1,2,3,4}','7,{1,2,3,4,5}'))]:
    (a.out/(label+'.c')).write_text(change(source));run(label+'-cc',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',a.out/(label+'.c'),'-o',a.out/(label+'.bc')]);result=json.loads(run(label,[a.bind,a.out/(label+'.bc'),complete,a.out/(label+'-out.bc')]));target=next(x for x in result if x['symbol']=='four');assert target['status']!='typed kernel symbol',result;rows.append(dict(case=label,accepted=0,executed_original=False))
  rows.append(dict(case=mode,accepted=len(names),executed_original=False))
 # Direct tail accesses use the actual allocation bound, including extern declarations.
 for label,body,accepted in [('tail-inside','return two.tail[1];',True),('tail-overrun','return two.tail[2];',False),('tail-dynamic','return two.tail[i];',False),
     ('atomic-prefix','return __atomic_fetch_add(&two.count,i,__ATOMIC_SEQ_CST);',True),
     ('atomic-tail','return __atomic_fetch_add(&two.tail[1],i,__ATOMIC_SEQ_CST);',True),
     ('atomic-overrun','return __atomic_fetch_add(&two.tail[2],i,__ATOMIC_SEQ_CST);',False),
     ('atomic-dynamic','return __atomic_fetch_add(&two.tail[i],1,__ATOMIC_SEQ_CST);',False),
     ('cmpxchg-prefix','__atomic_compare_exchange_n(&two.count,&i,5,0,__ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST);return i;',True),
     ('cmpxchg-tail','__atomic_compare_exchange_n(&two.tail[1],&i,5,0,__ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST);return i;',True),
     ('cmpxchg-overrun','__atomic_compare_exchange_n(&two.tail[2],&i,5,0,__ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST);return i;',False),
     ('cmpxchg-dynamic','__atomic_compare_exchange_n(&two.tail[i],&i,5,0,__ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST);return i;',False)]:
  text='struct record_two { unsigned long count; unsigned long tail[]; }; extern struct record_two two; unsigned long observe(unsigned long i){'+body+'}\n'
  (a.out/(label+'.c')).write_text(text);run(label+'-cc',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',a.out/(label+'.c'),'-o',a.out/(label+'.bc')]);result=json.loads(run(label,[a.bind,a.out/(label+'.bc'),a.out/'complete.elf',a.out/(label+'-out.bc')]));bound=next(x for x in result if x['symbol']=='two')['status']=='typed kernel symbol';assert bound==accepted,(label,result)
  run(label+'-unchanged',['llvm-diff-18',a.out/(label+'.bc'),a.out/(label+'-out.bc'),'observe'])
  rows.append(dict(case=label,accepted=int(bound),executed_original=False,source_operations_unchanged=True))
 # An overlapping ELF alias must invalidate allocation identity, independently of BTF.
 alias=a.out/'alias.c';alias.write_text(source+'extern struct record_two alias_two __attribute__((alias("two")));\n');run('alias-cc',['clang-18','-O0','-g','-no-pie',alias,'-o',a.out/'alias']);run('alias-btf',[generator,a.out/'alias','positive',a.out/'alias.old',a.out/'alias.fresh']);run('alias-image',['llvm-objcopy-18','--add-section=.BTF='+str(a.out/'alias.old'),a.out/'alias',a.out/'alias.elf']);names=run('alias-project',[a.projector,a.out/'alias.elf',a.out/'alias.fresh',a.out/'alias.btf']);assert b'two\t' not in names;rows.append(dict(case='alias',accepted=5,executed_original=False))
 (a.out/'summary.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
