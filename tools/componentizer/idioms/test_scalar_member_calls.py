#!/usr/bin/env python3
"""Closed scalar member calls retain record extents, code and logical types."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections
SOURCE=r'''
typedef unsigned long word;
struct record { unsigned count; word value; unsigned array[3]; void *opaque; };
struct const_record { const unsigned count; };
struct tagged_record { unsigned count __attribute__((btf_decl_tag("owner"))); };
unsigned *saved;
extern void external(unsigned *);
__attribute__((noinline)) unsigned small(unsigned *p,unsigned n) { if(n&1)*p+=n; return *p; }
__attribute__((noinline)) word wide(volatile word *p,word n) { word old=*p; *p=old^n; return old; }
__attribute__((noinline)) unsigned atomic(unsigned *p,unsigned n) { return __atomic_fetch_add(p,n,__ATOMIC_SEQ_CST); }
__attribute__((noinline)) void optional(unsigned *p) { if(p)*p=7; }
__attribute__((noinline)) void escape(unsigned *p) { saved=p; *p=7; }
__attribute__((noinline)) void oversized(unsigned *p) { p[1]=7; }
__attribute__((noinline)) void tagged(unsigned *p __attribute__((btf_decl_tag("owner")))) { *p=7; }
unsigned first(struct record *p,unsigned n) { return small(&p->count,n); }
word member(struct record *p,word n) { return wide(&p->value,n); }
unsigned element(struct record *p,unsigned n) { return small(&p->array[2],n); }
unsigned atomic_member(struct record *p,unsigned n) { return atomic(&p->array[1],n); }
void pointer_slot(struct record *p) { wide((word *)&p->opaque,1); }
void padding(struct record *p) { small(&p->count+1,1); }
void outside(struct record *p) { small((unsigned *)(p+1),1); }
void optional_member(struct record *p) { optional(&p->count); }
void escaping_member(struct record *p) { escape(&p->count); }
void oversized_member(struct record *p) { oversized(&p->count); }
void tagged_member(struct record *p) { tagged(&p->count); }
void external_member(struct record *p) { external(&p->count); }
void const_member(struct const_record *p) { small((unsigned *)&p->count,1); }
void owned_member(struct tagged_record *p) { small(&p->count,1); }
'''
WRITERS=('first','member','element','atomic_member')
EXCLUDED=('pointer_slot','padding','outside','optional_member','escaping_member',
          'oversized_member','tagged_member','external_member','const_member','owned_member')
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--units',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 commands=[]
 def run(label,argv,env=None):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True,env=env)
  commands.append(dict(argv=argv,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
 def check(path):
  types=btf_types(path);functions={t['name']:i for i,t in types.items() if t['kind']==12}
  tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
  for name in WRITERS:assert (functions[name],'arg:nonnull',0) in tags,name
  for name in EXCLUDED:assert (functions[name],'arg:nonnull',0) not in tags,name
  for name in WRITERS:
   proto=types[types[functions[name]]['target']];pointer=types[struct.unpack_from('<II',proto['payload'])[1]]
   record=types[pointer['target']];assert record['kind']==4 and record['target']==40,name
  return sections(path.read_bytes())[1]
 (a.out/'source.c').write_text(SOURCE);(a.out/'unrelated.c').write_text('word_placeholder unrelated(void){return 0;}\n'.replace('word_placeholder','unsigned long'))
 common=['clang-18','-O2','-g','-fno-delete-null-pointer-checks','-target','bpf','-mcpu=v3']
 for n in ('source','unrelated'):run(n+'-image',[*common,'-c',a.out/(n+'.c'),'-o',a.out/(n+'.o')])
 run('source',[*common,'-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 original=sections((a.out/'source.o').read_bytes())[1]
 for profile in ('source','unrelated'):
  env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/(profile+'.o')).resolve()))
  for before,after in [('source',profile+'-typed'),(profile+'-typed',profile+'-twice')]:
   run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
   run(after+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(after+'.bc'),'-o',a.out/(after+'.o')])
   physical=check(a.out/(after+'.o'));assert all(data==physical[n][1] for n,(h,data) in original.items() if h[2]&4)
  assert sections((a.out/(profile+'-typed.o')).read_bytes())[1]['.BTF'][1]==physical['.BTF'][1]
  run(profile+'-instructions',['llvm-diff-18',a.out/'source.bc',a.out/(profile+'-typed.bc')])
  ir=run(profile+'-ir',['llvm-dis-18',a.out/(profile+'-typed.bc'),'-o','-']);assert 'null_pointer_is_valid' in ir and 'ebpfos.source.value-abi' in ir
  for line in ir.splitlines():
   if line.startswith('define ') and any('@'+n+'(' in line for n in WRITERS):assert 'nonnull' not in line,line
 run('prepare',[a.units.resolve(),'--prepare','--input',a.out/'source.bc','--out',a.out/'prepared'])
 run('inventory',[a.units.resolve(),'--inventory','--input',a.out/'prepared/linked.bc','--out',a.out/'inventory'])
 manifest=(a.out/'inventory/functions-0.tsv').read_text().splitlines()[1:]
 for name in WRITERS:
  idx=next(r.split('\t')[0] for r in manifest if r.split('\t')[1]==name);unit=a.out/('unit-'+name)
  run(name+'-extract',[a.units.resolve(),'--input',a.out/'prepared/linked.bc','--out',unit,'--start',idx,'--count','1'])
  run(name+'-lower',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=default<O2>,ebpfos-btf-types,verify',unit/(idx+'.bc'),'-o',unit/'typed.bc'],env)
  run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',unit/'typed.bc','-o',unit/'typed.o'])
  types=btf_types(unit/'typed.o');root=next(i for i,t in types.items() if t['kind']==12 and t['name']==name)
  assert any(t['kind']==17 and t['target']==root and t['name']=='arg:nonnull' and struct.unpack('<i',t['payload'])[0]==0 for t in types.values()),name
 # Check the compiler's derived-address non-null reasoning independently of
 # LLVM's optimizer facts, including Linux's valid-NULL-pointer semantics.
 (a.out/'probes.c').write_text(SOURCE+r'''
void probes(struct record *p __attribute__((btf_decl_tag("arg:nonnull"))),word n) {
 small(&p->count,n); small(&p->array[2],n);
 small((unsigned *)(p+1),n); small((unsigned *)((char *)p-4),n);
 small(&p->array[n],n); small(0,n);
}
''')
 run('probes',[*common,'-emit-llvm','-c',a.out/'probes.c','-o',a.out/'probes.bc'])
 (a.out/'wrong.c').write_text(SOURCE.replace('unsigned count;','int count;'))
 run('wrong',[*common,'-emit-llvm','-c',a.out/'wrong.c','-o',a.out/'wrong.bc'])
 (a.out/'check.cpp').write_text(r'''
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/Module.h"
#include "component_link/unit_types.h"
#include "component_link/memory_call_contracts.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 LLVMContext context;SMDiagnostic error;
 auto source=parseIRFile(argv[1],error,context),typed=parseIRFile(argv[2],error,context),
      wrong=parseIRFile(argv[3],error,context),probes=parseIRFile(argv[4],error,context);
 if(!source || !typed || !wrong || !probes)return 1;
 for(auto name:{"first","member","element","atomic_member"})
  if(!component_link::sameUnitSourceTypes(*source->getFunction(name),*typed->getFunction(name)))return 2;
 if(component_link::sameUnitSourceTypes(*wrong->getFunction("first"),*typed->getFunction("first")))return 3;
 unsigned checked=0;auto &function=*probes->getFunction("probes");
 for(Instruction &i:instructions(function))if(auto *call=dyn_cast<CallInst>(&i))
  if(call->getCalledFunction() && call->getCalledFunction()->getName()=="small") {
   bool expected=checked<2;
   if(component_link::nonnullMemoryMember(call->getArgOperand(0),function)!=expected)return 4;
   if(auto *gep=dyn_cast<GetElementPtrInst>(call->getArgOperand(0))) {
    gep->setIsInBounds(false);
    if(component_link::nonnullMemoryMember(gep,function))return 5;
   }
   ++checked;
  }
 return checked==6 ? 0 : 6;
}
''')
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','analysis'],text=True).split()
 run('check-build',['clang++-18',*flags,'-std=c++17','-I'+str(Path(__file__).resolve().parents[1]),a.out/'check.cpp','-o',a.out/'check'])
 run('check',[a.out.resolve()/'check',a.out/'source.bc',a.out/'source-typed.bc',a.out/'wrong.bc',a.out/'probes.bc'])
 summary=dict(member_writer_contracts=len(WRITERS),exclusions=len(EXCLUDED),source_extent_and_executable_bytes_retained=True,incompatible_source_layout_rejected=True,constant_member_nonnull_checks=6,idempotent=True,one_body_extraction_tested=True,llvm_nonnull_added=False,stock_admission_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
