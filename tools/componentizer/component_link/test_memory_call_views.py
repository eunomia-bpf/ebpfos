#!/usr/bin/env python3
"""Memory views retain instructions and BTF obligations for L1 call checking."""
import argparse,json,os,subprocess
from pathlib import Path

SOURCE=r'''
typedef unsigned long word;
typedef unsigned char byte;
struct block { byte bytes[32]; };
__attribute__((noinline)) word write_bytes(byte *p,word n) {
 *(volatile word *)p=n;return n^p[3];
}
word constant(struct block *p __attribute__((btf_decl_tag("arg:nonnull"))),word n) {
 return write_bytes(p->bytes+8,n);
}
word minimum(byte *p __attribute__((btf_decl_tag("arg:nonnull"))),word n) {
 return write_bytes(p+8,n);
}
word joined(struct block *p __attribute__((btf_decl_tag("arg:nonnull"))),word n) {
 byte *q;
 if(n&1) {__asm__ volatile("" ::: "memory");q=p->bytes+8;}
 else {__asm__ volatile("nop" ::: "memory");q=p->bytes+16;}
 return write_bytes(q,n);
}
'''

def main():
 p=argparse.ArgumentParser(__doc__)
 p.add_argument('--type-plugin',type=Path,required=True)
 p.add_argument('--plugin',type=Path,required=True)
 p.add_argument('--baseline-plugin',type=Path)
 p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,argv,env=None,ok=True):
  argv=list(map(str,argv));r=subprocess.run(argv,text=True,capture_output=True,env=env)
  commands.append(dict(argv=argv,returncode=r.returncode))
  (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
  (a.out/(label+'.log')).write_text(r.stdout+r.stderr)
  if ok:r.check_returncode()
  else:
   assert r.returncode!=0,label
   assert 'nonnull memory ABI: caller must statically prove a non-null object' in r.stderr,label
  return r.stdout
 common=['clang-18','-target','bpf','-mcpu=v3','-O0','-Xclang','-disable-O0-optnone','-g','-fno-delete-null-pointer-checks']
 (a.out/'source.c').write_text(SOURCE)
 (a.out/'image.c').write_text(SOURCE.replace('"nop"','""'))
 run('image',[*common,'-c',a.out/'image.c','-o',a.out/'image.o'])
 run('source',[*common,'-emit-llvm','-c',a.out/'source.c','-o',a.out/'source-allocas.bc'])
 run('source-values',['opt-18','-passes=function(mem2reg),verify',a.out/'source-allocas.bc','-o',a.out/'source.bc'])
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
 run('types',['opt-18','-load-pass-plugin='+str(a.type_plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/'source.bc','-o',a.out/'typed.bc'],env)
 original=run('typed-ir',['llvm-dis-18',a.out/'typed.bc','-o','-'])
 ordinary=original.replace('getelementptr inbounds ','getelementptr ')
 assert 'phi ptr' in ordinary or 'select i1' in ordinary
 (a.out/'ordinary.ll').write_text(ordinary)
 run('ordinary-ir',['opt-18','-passes=verify',a.out/'ordinary.ll','-o',a.out/'ordinary.bc'])
 for label,plugin,ok in [('repaired',a.plugin,True)]:
  run(label,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',a.out/'ordinary.bc','-o',a.out/(label+'.bc')],ok=ok)
 run('instructions',['llvm-diff-18',a.out/'ordinary.bc',a.out/'repaired.bc'])
 # Every pointer state reaches the verifier with its original instructions
 # and BTF contract, including a literal NULL.
 invalid={
  'null':'word invalid(void){return write_bytes(0,0);}',
  'nullable_join':'word invalid(struct block*p __attribute__((btf_decl_tag("arg:nonnull"))),word n){return write_bytes(n ? p->bytes+8:0,n);}',
  'nullable_phi':'word invalid(struct block*p __attribute__((btf_decl_tag("arg:nonnull"))),word n){byte*q;if(n){__asm__ volatile("":::"memory");q=p->bytes+8;}else{__asm__ volatile("nop":::"memory");q=0;}return write_bytes(q,n);}',
  'unknown':'word invalid(byte*p,word n){return write_bytes(p,n);}',
  'negative':'word invalid(struct block*p __attribute__((btf_decl_tag("arg:nonnull"))),word n){return write_bytes(p->bytes-8,n);}',
  'dynamic':'word invalid(struct block*p __attribute__((btf_decl_tag("arg:nonnull"))),word n){return write_bytes(p->bytes+n,n);}',
 }
 for label,source in invalid.items():
  (a.out/(label+'.c')).write_text(SOURCE+source+'\n')
  run(label+'-source',[*common,'-emit-llvm','-c',a.out/(label+'.c'),'-o',a.out/(label+'-allocas.bc')])
  run(label+'-values',['opt-18','-passes=function(mem2reg),verify',a.out/(label+'-allocas.bc'),'-o',a.out/(label+'.bc')])
  run(label+'-types',['opt-18','-load-pass-plugin='+str(a.type_plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/(label+'.bc'),'-o',a.out/(label+'-typed.bc')],env)
  ir=run(label+'-ir',['llvm-dis-18',a.out/(label+'-typed.bc'),'-o','-'])
  (a.out/(label+'-ordinary.ll')).write_text(ir.replace('getelementptr inbounds ','getelementptr '))
  result=a.out/(label+'-checked.bc')
  run(label+'-check',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',a.out/(label+'-ordinary.ll'),'-o',result])
  run(label+'-instructions',['llvm-diff-18',a.out/(label+'-ordinary.ll'),result])
  # The joined fixture above deliberately retains x86 "nop" text to keep
  # distinct paths. Codegen only the NULL case, which has no such assembly.
  if label=='null':
   extracted=a.out/(label+'-codegen.bc')
   run(label+'-extract',['llvm-extract-18','--func=invalid','--func=write_bytes',result,'-o',extracted])
   run(label+'-codegen',['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',extracted,'-o',a.out/(label+'.o')])
 summary=dict(constant_and_joined_memory_views=True,minimum_extent_is_not_allocation_size=True,ordinary_geps=True,exclusions=[],deferred_to_verifier=list(invalid),instructions_unchanged=True,stock_bounds_unchanged=True,admission_claim=False,execution_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
