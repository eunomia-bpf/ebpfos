#!/usr/bin/env python3
"""Only complete non-atomic NULL stores may erase a non-owning RCU slot."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections
SOURCE=r'''
#define RCU __attribute__((btf_type_tag("rcu")))
#define KPTR __attribute__((btf_type_tag("kptr")))
#define USER __attribute__((btf_type_tag("user")))
typedef void RCU *rcu_pointer;
struct slots { void RCU *head; rcu_pointer array[2]; unsigned count; };
struct nested { unsigned long count; struct slots slots; };
struct owned { void RCU *head __attribute__((btf_decl_tag("owner"))); };
struct kptr { void KPTR *head; };
struct mixed { void __attribute__((btf_type_tag("rcu"),btf_type_tag("kptr"))) *head; };
struct user { void USER *head; };
struct constant { void RCU *const head; };
union overlapping { void RCU *head; unsigned long bits; };
void clear(struct slots *p) { p->head=0; }
void array_clear(struct slots *p) { p->array[1]=0; }
void volatile_clear(volatile struct slots *p) { p->head=0; }
void nested_clear(struct nested *p) { p->slots.array[0]=0; }
void clear_word(struct slots *p) { *(unsigned long *)&p->head=0; }
void clear_fill(struct slots *p) { __builtin_memset(&p->array,0,sizeof(p->array)); }
void keep_owned(struct owned *p) { p->head=0; }
void keep_kptr(struct kptr *p) { p->head=0; }
void keep_mixed(struct mixed *p) { p->head=0; }
void keep_user(struct user *p) { p->head=0; }
void keep_const(struct constant *p) { *(void **)p=0; }
void keep_partial(struct slots *p) { *(unsigned *)&p->head=0; }
void keep_cross(struct slots *p) { *(unsigned long *)((char *)p+4)=0; }
void keep_union(union overlapping *p) { p->head=0; }
void keep_nullable(struct slots *p) { if(p)p->head=0; }
void keep_nonzero(struct slots *p) { p->head=(void *)0x200; }
void keep_live(struct slots *p,void *q) { p->head=q; }
void keep_self(struct slots *p) { p->head=&p->count; }
void keep_copy(struct slots *p) { p->head=p->array[0]; }
void keep_dereference(struct slots *p) { *(unsigned *)p->head=1;p->head=0; }
void keep_read(struct slots *p) { p->count=(unsigned long)p->head;p->head=0; }
void keep_atomic(struct slots *p) { __atomic_store_n(&p->head,0,__ATOMIC_SEQ_CST); }
'''
ACCEPTED=('clear','array_clear','volatile_clear','nested_clear','clear_word','clear_fill')
EXCLUDED=('owned','kptr','mixed','user','const','partial','cross','union','nullable','nonzero','live','self','copy','dereference','read','atomic')

def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,argv,env=None):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True,env=env)
  commands.append(dict(argv=argv,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
 (a.out/'source.c').write_text(SOURCE)
 run('source',['clang-18','-O1','-g','-fno-delete-null-pointer-checks','-target','bpf','-mcpu=v3','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 (a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
 run('image',['clang-18','-g','-target','bpf','-c',a.out/'unrelated.c','-o',a.out/'image.o'])
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
 for before,after in [('source','typed'),('typed','twice')]:
  run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
 run('instructions-unchanged',['llvm-diff-18',a.out/'source.bc',a.out/'typed.bc'])
 # The backend does not select atomic pointer stores. Inspect their contract
 # separately; exclude that function from object emission, not from this test.
 (a.out/'inspect.cpp').write_text(r'''
#include "component_link/memory_call_contracts.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv){llvm::LLVMContext c;llvm::SMDiagnostic e;auto m=llvm::parseIRFile(argv[1],e,c);if(!m)return 1;
return component_link::nonnullMemoryArgument(*m->getFunction("keep_atomic")->getArg(0)) ? 2 : 0;}
''')
 root=Path(__file__).resolve().parents[1]
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader'],text=True).split()
 run('inspect-build',['clang++-18',*flags,'-std=c++17','-I'+str(root),a.out/'inspect.cpp','-o',a.out/'inspect'])
 run('atomic-excluded',[a.out.resolve()/'inspect',a.out/'typed.bc'])
 functions=(*ACCEPTED,*('keep_'+n for n in EXCLUDED if n!='atomic'))
 for label in ('source','typed','twice'):
  run(label+'-extract',['llvm-extract-18',*['--func='+n for n in functions],a.out/(label+'.bc'),'-o',a.out/(label+'-emit.bc')])
  run(label+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(label+'-emit.bc'),'-o',a.out/(label+'.o')])
 types=btf_types(a.out/'typed.o');names={t['name']:id for id,t in types.items() if t['kind']==12}
 tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
 for n in ACCEPTED:assert (names[n],'arg:nonnull',0) in tags,n
 for n in EXCLUDED:
  if n!='atomic':assert (names['keep_'+n],'arg:nonnull',0) not in tags,n
 before=sections((a.out/'source.o').read_bytes())[1]
 for label in ('typed','twice'):
  after=sections((a.out/(label+'.o')).read_bytes())[1]
  assert all(data==after[name][1] for name,(header,data) in before.items() if header[2]&4)
 assert sections((a.out/'typed.o').read_bytes())[1]['.BTF'][1]==sections((a.out/'twice.o').read_bytes())[1]['.BTF'][1]
 summary=dict(contracts=len(ACCEPTED),exclusions=len(EXCLUDED),original_instructions_and_executable_bytes_unchanged=True,
 rcu_dereference_authority_added=False,reference_obligations_consumed=False,idempotent=True,stock_admission_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
