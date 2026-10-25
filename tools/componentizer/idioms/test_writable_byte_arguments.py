#!/usr/bin/env python3
"""Fixed array outputs use bounded memory while retaining their source ABI."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections
SOURCE=r'''
typedef unsigned u32;
typedef unsigned long word;
struct record { u32 fields[8]; };
u32 *saved;
extern void external(u32 *);
__attribute__((noinline)) u32 array_outputs(u32 *p,word n) { p[0]=(u32)n; if(n&1)p[4]=(u32)(n>>32); return p[0]; }
word byte_outputs(unsigned char *p,word n) { *(word *)p=n; *(volatile word *)(p+8)=n+1; return *(word *)(p+8); }
void void_outputs(void *p,u32 n) { *(u32 *)((char *)p+3)=n; }
void optional(u32 *p) { if(p)p[3]=1; }
void negative(u32 *p) { p[-1]=1; }
void dynamic(u32 *p,word n) { p[n]=1; }
void escape(u32 *p) { p[3]=1; saved=p; }
void call(u32 *p) { external(p); p[3]=1; }
void pointer_store(void *p,void *q) { *(void **)p=q; }
void const_output(const u32 *p) { ((u32 *)p)[3]=1; }
void tagged(u32 *p __attribute__((btf_decl_tag("owner")))) { p[3]=1; }
void record_output(struct record *p) { p->fields[3]=1; }
word identity(u32 *p) { p[3]=1; return (word)p; }
u32 joined(u32 *p,word n) { u32 *q=n ? p:p+2; *q=1; return *q; }
void fill(u32 *p,u32 value) { __builtin_memset(p+2,value,32); }
void move(u32 *p) { __builtin_memmove(p+2,p,32); }
void copy(u32 *p) { __builtin_memcpy(p+2,p+16,32); }
void void_fill(void *p,u32 value) { __builtin_memset((char *)p+3,value,40); }
void optional_move(u32 *p) { if(p)__builtin_memmove(p+2,p,32); }
void negative_move(u32 *p) { __builtin_memmove(p-2,p,32); }
void const_fill(const u32 *p) { __builtin_memset((void *)p,0,32); }
void pointer_slots(void **p) { __builtin_memset(p,0,32); }
void source_only(const u32 *p,u32 *out) { __builtin_memcpy(out,p,32); }
void zero_only(u32 *p) { __builtin_memset(p,0,0); }
u32 bounded_index(u32 *p,word n) { p[n&3]=n; return p[(n+1)&3]; }
void bounded_fill(unsigned char *p,word n) { __builtin_memset(p+8+(n&3),n,32); }
void negative_index(u32 *p,word n) { p[(n&3)-1]=n; }
u32 guarded_index(u32 *p,word n) { if(n>=4)return 0; p[n]+=n; return p[n]; }
void unguarded_join(u32 *p,word n) { if(n<4)p[0]=0; p[n]=1; }
word loop_outputs(unsigned char *p,word n) {
 unsigned char *q=p;
 #pragma clang loop unroll(disable)
 for(unsigned i=0;i<8;++i) { *q++=(unsigned char)(n>>i);if((n>>i)&1)*q++=(unsigned char)i; }
 *q=0;return p[0]^p[7];
}
unsigned char *loop_result(unsigned char *p,word n) {
 unsigned char *q=p;
 #pragma clang loop unroll(disable)
 for(unsigned i=0;i<8;++i) { *q++=(unsigned char)(n>>i);if((n>>i)&1)*q++=(unsigned char)i; }
 *q=0;return q;
}
void unknown_loop(unsigned char *p,word n) {
 #pragma clang loop unroll(disable)
 for(word i=0;i<n;++i)*p++=(unsigned char)i;
}
void negative_loop(unsigned char *p,word n) {
 #pragma clang loop unroll(disable)
 for(unsigned i=0;i<8;++i)*--p=(unsigned char)n;
}
void foreign_loop(unsigned char *p,unsigned char *other,word n) {
 #pragma clang loop unroll(disable)
 for(unsigned i=0;i<8;++i) { p=(n>>i)&1 ? other:p+1;*p=(unsigned char)i; }
}
void loop_escape(unsigned char *p,word n) {
 #pragma clang loop unroll(disable)
 for(unsigned i=0;i<8;++i)*p++=(unsigned char)n;
 saved=(u32 *)p;
}
void invariant_loop(unsigned char *p,word n) {
 #pragma clang loop unroll(disable)
 for(word i=0;i<n;++i) {unsigned char *q=i&1 ? p:p+2;*q=(unsigned char)i;}
}
void address_adjust(void *a,void *b) {
 u32 delta=(u32)((word)a-(word)b), old=*(u32 *)a;
 *(u32 *)a=*(u32 *)b-delta;
 *(u32 *)b=old+delta;
 *(u32 *)((char *)a+4)^=delta;
 *(u32 *)((char *)b+4)^=delta;
}
void address_rebuild(void *a,void *b) {
 word delta=(word)a-(word)b;
 *(u32 *)a=1; *(u32 *)delta=2;
}
void address_escape(void *a,void *b) {
 word delta=(word)a-(word)b;
 *(u32 *)a=1; external((u32 *)delta);
}
void address_owned(void *a,void *b,u32 *out __attribute__((btf_decl_tag("owner")))) {
 word delta=(word)a-(word)b;
 *(u32 *)a=1; *out=(u32)delta;
}
void address_const(void *a,void *b,const u32 *out) {
 word delta=(word)a-(word)b;
 *(u32 *)a=1; *(u32 *)out=(u32)delta;
}
void address_slot(void *a,void *b,void **out) {
 word delta=(word)a-(word)b;
 *(u32 *)a=1; *(word *)out=delta;
}
void address_atomic(void *a,void *b,u32 *out) {
 word delta=(word)a-(word)b;
 *(u32 *)a=1; __atomic_fetch_xor(out,(u32)delta,__ATOMIC_SEQ_CST);
}
void oversized_loop(unsigned char *p,word n) {
 #pragma clang loop unroll(disable)
 for(unsigned i=0;i<512;++i) {
  *(volatile unsigned char *)p++=(unsigned char)n;
  if((n>>(i&7))&1)*p++=(unsigned char)i;
 }
 *p=0;
}
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--component-plugin',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 commands=[]
 def run(label,argv,env=None,success=True):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True,env=env)
  commands.append(dict(argv=argv,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log')).write_text(r.stdout+r.stderr)
  if success:r.check_returncode()
  else:assert r.returncode!=0,r.stdout+r.stderr
  return r.stdout+r.stderr
 (a.out/'source.c').write_text(SOURCE)
 common=['clang-18','-O2','-g','-fno-delete-null-pointer-checks','-target','bpf','-mcpu=v3']
 run('image',[*common,'-c',a.out/'source.c','-o',a.out/'image.o'])
 run('source',[*common,'-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
 for before,after in [('source','typed'),('typed','twice')]:
  run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
 for n in ('source','typed','twice'):run(n+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(n+'.bc'),'-o',a.out/(n+'.o')])
 types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
 tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
 extents=[('array_outputs',20),('byte_outputs',16),('void_outputs',7),
          ('fill',40),('move',40),('copy',96),('void_fill',43),
          ('bounded_index',16),('bounded_fill',43),('joined',12),('guarded_index',16),
          ('loop_outputs',17),('loop_result',17),('invariant_loop',3),('address_adjust',8)]
 for name,extent in extents:
  assert (functions[name],'arg:nonnull',0) in tags,name
  proto=types[types[functions[name]]['target']]
  pointer=types[struct.unpack_from('<II',proto['payload'])[1]]
  assert pointer['kind']==2
  array=types[pointer['target']];assert array['kind']==3
  element,index,count=struct.unpack('<III',array['payload']);assert count==extent,(name,count,extent)
  assert types[element]['kind']==1 and types[element]['target']==1
 # Both relocation inputs keep independent complete writable extents.
 proto=types[types[functions['address_adjust']]['target']]
 pointer=types[struct.unpack_from('<II',proto['payload'],8)[1]]
 assert (functions['address_adjust'],'arg:nonnull',1) in tags
 assert struct.unpack('<III',types[pointer['target']]['payload'])[2]==8
 for name in ('optional','negative','dynamic','escape','call','pointer_store','const_output','tagged','identity',
              'optional_move','negative_move','const_fill','pointer_slots','source_only','zero_only','negative_index','unguarded_join',
              'unknown_loop','negative_loop','foreign_loop','loop_escape','oversized_loop',
              'address_rebuild','address_escape','address_owned','address_const','address_slot','address_atomic'):
  assert (functions[name],'arg:nonnull',0) not in tags,name
 # Complete source records retain their existing record contract.
 proto=types[types[functions['record_output']]['target']]
 pointer=types[struct.unpack_from('<II',proto['payload'])[1]]
 assert types[pointer['target']]['kind']==4
 assert (functions['tagged'],'owner',0) in tags
 before=sections((a.out/'source.o').read_bytes())[1];after=sections((a.out/'typed.o').read_bytes())[1]
 assert all(data==after[n][1] for n,(h,data) in before.items() if h[2]&4)
 assert after['.BTF'][1]==sections((a.out/'twice.o').read_bytes())[1]['.BTF'][1]
 run('instructions',['llvm-diff-18',a.out/'source.bc',a.out/'typed.bc'])
 # This backend cannot codegen a dynamic memset. Its writer contract must
 # still stay excluded in LLVM; retain the intrinsic for another lowering.
 (a.out/'dynamic.c').write_text(SOURCE+'\nvoid variable_fill(u32 *p,word n) { __builtin_memset(p,0,n); }\n')
 run('dynamic-source',[*common,'-emit-llvm','-c',a.out/'dynamic.c','-o',a.out/'dynamic.bc'])
 run('dynamic-types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/'dynamic.bc','-o',a.out/'dynamic-typed.bc'],env)
 (a.out/'dynamic-check.cpp').write_text(r'''
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/Module.h"
#include "component_link/memory_call_contracts.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
 llvm::LLVMContext c;llvm::SMDiagnostic e;auto m=llvm::parseIRFile(argv[1],e,c);
 return !m || component_link::nonnullMemoryArgument(*m->getFunction("variable_fill")->getArg(0));
}
''')
 ir=run('ir',['llvm-dis-18',a.out/'typed.bc','-o','-'])
 assert 'null_pointer_is_valid' in ir
 assert 'ebpfos.source.value-abi' in ir
 for line in ir.splitlines():
  if line.startswith('define ') and any('@'+name+'(' in line for name,_ in extents):assert 'nonnull' not in line,line
 # Literal NULL remains excluded even when the data selects an inactive path.
 (a.out/'null.c').write_text(SOURCE+'\nu32 invalid(void) {return array_outputs(0,0);}\n')
 run('null-source',[*common,'-emit-llvm','-c',a.out/'null.c','-o',a.out/'null.bc'])
 run('null-lower',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/'null.bc','-o',a.out/'null-typed.bc'],env)
 error=run('null-check',['opt-18','-load-pass-plugin='+str(a.component_plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',a.out/'null-typed.bc','-disable-output'],success=False)
 assert 'nonnull memory ABI: caller must statically prove a non-null object' in error
 # The physical byte view must not coalesce incompatible logical pointer types.
 (a.out/'wrong.c').write_text('typedef unsigned u32; typedef unsigned long word; u32 array_outputs(word *p,word n){p[0]=n;return p[0];}\n')
 run('wrong-source',[*common,'-emit-llvm','-c',a.out/'wrong.c','-o',a.out/'wrong.bc'])
 (a.out/'check.cpp').write_text(r'''
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/Module.h"
#include "component_link/unit_types.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 LLVMContext context;SMDiagnostic error;
 auto source=parseIRFile(argv[1],error,context),typed=parseIRFile(argv[2],error,context),wrong=parseIRFile(argv[3],error,context);
 if(!source || !typed || !wrong)return 1;
 for(auto name:{"array_outputs","byte_outputs","void_outputs","fill","move","copy","void_fill","bounded_index","bounded_fill","joined","guarded_index","loop_outputs","loop_result","invariant_loop","address_adjust"})
  if(!component_link::sameUnitSourceTypes(*source->getFunction(name),*typed->getFunction(name)))return 2;
 return component_link::sameUnitSourceTypes(*wrong->getFunction("array_outputs"),*typed->getFunction("array_outputs")) ? 3 : 0;
}
''')
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader'],text=True).split()
 run('dynamic-check-build',['clang++-18',*flags,'-std=c++17','-I'+str(Path(__file__).resolve().parents[1]),a.out/'dynamic-check.cpp','-o',a.out/'dynamic-check'])
 run('dynamic-check',[a.out.resolve()/'dynamic-check',a.out/'dynamic-typed.bc'])
 run('build-check',['clang++-18',*flags,'-std=c++17','-I'+str(Path(__file__).resolve().parents[1]),a.out/'check.cpp','-o',a.out/'check'])
 run('source-types',[a.out.resolve()/'check',a.out/'source.bc',a.out/'typed.bc',a.out/'wrong.bc'])
 summary=dict(fixed_byte_extents=[n for _,n in extents],exclusions=29,bounded_pointer_recurrences=True,
     numeric_address_difference_extents=[8,8],pointer_reconstruction_and_qualified_outputs_excluded=True,
     bounded_returned_views_keep_existing_result_abi=True,unknown_negative_foreign_and_escaping_loops_excluded=True,
     source_types_and_instructions_retained=True,executable_bytes_unchanged=True,incompatible_source_type_rejected=True,literal_null_rejected=True,idempotent=True,llvm_nonnull_added=False,stock_admission_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
