#!/usr/bin/env python3
"""Whole source views repair opaque prototypes without changing the logical ABI."""
import argparse
import json
from pathlib import Path
import subprocess

SOURCE=r'''
typedef unsigned long word;
struct record { word value, spare; void *unused; };
struct other { word value, spare; void *unused; };
struct __attribute__((btf_decl_tag("owner"))) owned_record { word value; };
__attribute__((noinline)) void child(struct record *p,word n) { p->value=n; p->spare+=n; }
word forwarded(void *context,word n) { struct record *p=context; child(p,n); return n; }
word forwarded_opaque(void *context,word n) { struct record *p=context; return forwarded(p,n); }
word direct(void *context,word n) { struct record *p=context; p->value=n; return n; }
word nullable(void *context,word n) { if(!context)return 9; struct record *p=context; p->value=n; return n; }
void pointer_clear(void *context) { struct record *p=context; p->value=1; p->unused=0; }
void pointer_bits(void *context,word n) { struct record *p=context; *(word *)&p->unused=n; }
void pointer_chain(void *context) { struct record *p=context; ++*(word *)p->unused; p->value=1; }
word ambiguous(void *context,word n) { struct record *p=context; struct other *q=context; p->value=n; q->spare=n; return n; }
word readonly(void *context) { struct record *p=context; return p->value; }
word constant(const void *context,word n) { struct record *p=(struct record *)context; p->value=n; return n; }
extern void unknown(struct record *p);
word unresolved(void *context,word n) { struct record *p=context; unknown(p); p->value=n; return n; }
word annotated(void *context,word n) { struct owned_record *p=context; p->value=n; return n; }
'''
CHECK=r'''
#include "idioms/opaque_record_arguments.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/IR/Verifier.h"
using namespace llvm;
int main(int argc,char **argv) {
 LLVMContext context;SMDiagnostic error;
 auto original=parseIRFile(argv[1],error,context),module=parseIRFile(argv[1],error,context);
 if(!original || !module)return 1;
 auto &functions=module->getFunctionList();
 functions.splice(functions.begin(),functions,module->getFunction("forwarded_opaque")->getIterator());
 bool fragments=StringRef(argv[3])=="fragments",missing=StringRef(argv[3])=="missing";
 if(fragments)for(Function &f:*module)for(Instruction &i:instructions(f))
  if(auto *v=dyn_cast<DbgValueInst>(&i))if(!v->getVariable()->getArg())
   v->setExpression(DIExpression::get(context,{dwarf::DW_OP_LLVM_fragment,0,32}));
 unsigned count=ebpfos::normalizeOpaqueRecordArguments(*module);
 if(count!=(fragments || missing ? 0u : 3u))return 2;
 for(Function &f:*module)if(!f.isDeclaration()) {
  bool wanted=!fragments && !missing && (f.getName()=="forwarded" || f.getName()=="forwarded_opaque" || f.getName()=="direct");
  if(bool(f.getMetadata("ebpfos.source.value-abi"))!=wanted)return 3;
  if(!component_link::sameUnitSourceTypes(*original->getFunction(f.getName()),f))return 4;
  if(wanted) {
   auto *type=ebpfos::scalarArgumentSource(*f.getArg(0));
   if(!ebpfos::writableSourceRecordType(*f.getArg(0),type))return 5;
   if(f.getArg(0)->hasNonNullAttr() || f.getArg(0)->getDereferenceableBytes())return 6;
  }
 }
 if(ebpfos::normalizeOpaqueRecordArguments(*module))return 7;
 if(verifyModule(*module,&errs()))return 8;
 std::error_code ec;raw_fd_ostream out(argv[2],ec);if(ec)return 9;WriteBitcodeToFile(*module,out);
 outs()<<"opaque arguments="<<count<<" logical ABI retained; idempotent\n";
}
'''

def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,argv):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
  (a.out/(label+'.log')).write_text(r.stdout+r.stderr)
  commands.append(dict(label=label,argv=argv,rc=r.returncode))
  (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode()
 (a.out/'fixture.c').write_text(SOURCE);(a.out/'check.cpp').write_text(CHECK)
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter'],text=True).split()
 run('build',['clang++-18',*flags,'-std=c++17','-I'+str(Path(__file__).resolve().parents[1]),
   '-I'+str(Path(__file__).resolve().parents[3]/'kernel/tools/lib'),
   '-I'+str(Path(__file__).resolve().parents[3]/'kernel/tools/include'),a.out/'check.cpp',
   '-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',a.out/'check'])
 for variant in ('whole','fragments','missing'):
  source=a.out/(variant+'.bc');target=a.out/(variant+'-after.bc')
  run(variant+'-source',['clang-18','-O2','-g0' if variant=='missing' else '-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'fixture.c','-o',source])
  run(variant,[a.out.resolve()/'check',source,target,variant])
  run(variant+'-instructions',['llvm-diff-18',source,target])
 (a.out/'summary.json').write_text(json.dumps(dict(positive=3,negative=9,fragment_exclusions=3,missing_debug_exclusions=3,
   logical_abi_retained=True,instructions_unchanged=True,idempotent=True,stock_admission_claim=False),indent=2)+'\n')
 print((a.out/'summary.json').read_text())
if __name__=='__main__':main()
