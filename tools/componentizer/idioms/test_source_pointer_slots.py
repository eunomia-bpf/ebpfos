#!/usr/bin/env python3
"""Full source pointer slots preserve NULL writes without granting pointers."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections
from test_writable_record_arguments import SOURCE as RECORD_SOURCE
SOURCE=RECORD_SOURCE+r'''
struct slots { void *array[2]; void (*callback)(void); const char *name; };
struct nested { unsigned count; struct slots slots; };
struct constant_slot { void *const pointer; };
struct owned_slot { void *pointer __attribute__((btf_decl_tag("owner"))); };
void array_clear(struct slots *p) { p->array[1]=0; }
void callback_clear(struct slots *p) { p->callback=0; }
void const_target_clear(struct slots *p) { p->name=0; }
void nested_clear(struct nested *p) { p->slots.array[0]=0; }
void volatile_clear(volatile struct slots *p) { p->array[0]=0; }
void const_slot(struct constant_slot *p) { *(void **)p=0; }
void owned_slot(struct owned_slot *p) { p->pointer=0; }
void cross_slots(struct slots *p) { *(unsigned long *)((char *)p+4)=0; }
void partial_slot(struct slots *p) { *(unsigned *)p=0; }
void nullable_clear(struct slots *p) { if(p)p->array[0]=0; }
void live_slot(struct slots *p,void *q) { p->array[0]=q; }
'''
WRITERS=('pointer_read','pointer_null_test','pointer_comparison','pointer_clear','pointer_word_clear',
         'array_clear','callback_clear','const_target_clear','nested_clear','volatile_clear','pointer_write','pointer_word_nonzero','live_slot','pointer_union_clear')
EXCLUDED=('pointer_partial_clear',
          'pointer_dereference_write','pointer_roundtrip_write','pointer_escape',
          'const_slot','owned_slot','cross_slots','partial_slot','nullable_clear')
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
  return sections(path.read_bytes())[1]
 (a.out/'source.c').write_text(SOURCE);(a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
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
  ir=run(profile+'-ir',['llvm-dis-18',a.out/(profile+'-typed.bc'),'-o','-']);assert 'null_pointer_is_valid' in ir
  for line in ir.splitlines():
   if line.startswith('define ') and any('@'+n+'(' in line for n in WRITERS):assert 'nonnull' not in line,line
 run('prepare',[a.units.resolve(),'--prepare','--input',a.out/'source.bc','--out',a.out/'prepared'])
 run('inventory',[a.units.resolve(),'--inventory','--input',a.out/'prepared/linked.bc','--out',a.out/'inventory'])
 manifest=(a.out/'inventory/functions-0.tsv').read_text().splitlines()[1:]
 for name in ('pointer_clear','array_clear','nested_clear','volatile_clear'):
  idx=next(r.split('\t')[0] for r in manifest if r.split('\t')[1]==name);unit=a.out/('unit-'+name)
  run(name+'-extract',[a.units.resolve(),'--input',a.out/'prepared/linked.bc','--out',unit,'--start',idx,'--count','1'])
  run(name+'-lower',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=default<O2>,ebpfos-btf-types,verify',unit/(idx+'.bc'),'-o',unit/'typed.bc'],env)
  run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',unit/'typed.bc','-o',unit/'typed.o'])
  types=btf_types(unit/'typed.o');root=next(i for i,t in types.items() if t['kind']==12 and t['name']==name)
  assert any(t['kind']==17 and t['target']==root and t['name']=='arg:nonnull' and struct.unpack('<i',t['payload'])[0]==0 for t in types.values()),name
 # An equal-width pointer representation cannot erase its logical pointee.
 (a.out/'wrong.c').write_text(SOURCE.replace('void *opaque;','unsigned *opaque;'))
 run('wrong',[*common,'-emit-llvm','-c',a.out/'wrong.c','-o',a.out/'wrong.bc'])
 # LLVM can describe an atomic pointer store that this BPF backend cannot
 # select. Check its excluded contract in LLVM without claiming codegen.
 (a.out/'atomic.c').write_text(SOURCE+'\nvoid atomic_slot(struct slots *p) { __atomic_store_n(&p->array[0],0,__ATOMIC_SEQ_CST); }\n')
 run('atomic-source',[*common,'-emit-llvm','-c',a.out/'atomic.c','-o',a.out/'atomic.bc'])
 run('atomic-types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/'atomic.bc','-o',a.out/'atomic-typed.bc'],env)
 (a.out/'check.cpp').write_text(r'''
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/Module.h"
#include "component_link/unit_types.h"
#include "component_link/memory_call_contracts.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
 llvm::LLVMContext c;llvm::SMDiagnostic e;auto a=llvm::parseIRFile(argv[1],e,c),b=llvm::parseIRFile(argv[2],e,c),w=llvm::parseIRFile(argv[3],e,c),atomic=llvm::parseIRFile(argv[4],e,c);if(!a || !b || !w || !atomic)return 1;
 if(component_link::nonnullMemoryArgument(*atomic->getFunction("atomic_slot")->getArg(0)))return 4;
 for(auto name:{"pointer_clear","array_clear","nested_clear","volatile_clear"})
  if(!component_link::sameUnitSourceTypes(*a->getFunction(name),*b->getFunction(name)))return 2;
 return component_link::sameUnitSourceTypes(*w->getFunction("pointer_clear"),*b->getFunction("pointer_clear")) ? 3 : 0;
}
''')
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader'],text=True).split()
 run('check-build',['clang++-18',*flags,'-std=c++17','-I'+str(Path(__file__).resolve().parents[1]),a.out/'check.cpp','-o',a.out/'check'])
 run('check',[a.out.resolve()/'check',a.out/'source.bc',a.out/'unrelated-typed.bc',a.out/'wrong.bc',a.out/'atomic-typed.bc'])
 summary=dict(source_slot_contracts=len(WRITERS),exclusions=len(EXCLUDED),atomic_pointer_store_excluded_in_llvm=True,source_types_and_executable_bytes_retained=True,incompatible_pointee_rejected=True,idempotent=True,one_body_extraction_tested=True,llvm_nonnull_added=False,stock_admission_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
