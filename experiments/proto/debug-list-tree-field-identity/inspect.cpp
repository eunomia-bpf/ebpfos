// SPDX-License-Identifier: GPL-2.0-only
// A named source-layout counterexample, read lazily from the canonical image.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/ModuleSlotTracker.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=2)return 2;LLVMContext c;SMDiagnostic e;
  auto m=parseIRFile(argv[1],e,c);if(!m)return 3;
  auto *f=m->getFunction("__vector_schedule_cleanup");if(!f)return 4;
  if(auto error=f->materialize()){logAllUnhandledErrors(std::move(error),errs());return 5;}
  ModuleSlotTracker slots(m.get());slots.incorporateFunction(*f);
  for(auto name:{"struct.list_head","struct.hlist_node"}) {
    outs()<<name<<": ";if(auto *t=StructType::getTypeByName(c,name))t->print(outs());else outs()<<"absent";outs()<<'\n';
  }
  unsigned ordinal=0;
  for(auto &i:instructions(f)) {
    unsigned site=ordinal++;
    if(isa<DbgVariableIntrinsic>(i)){i.print(outs(),slots);outs()<<"\n";if(auto *d=dyn_cast<DbgVariableIntrinsic>(&i)){d->getVariable()->print(outs());outs()<<"\n";if(auto *t=d->getVariable()->getType()){t->print(outs());outs()<<"\n";}}}
    if(auto *s=dyn_cast<StoreInst>(&i))if(auto *loc=i.getDebugLoc().get())
      if(auto *sp=loc->getScope()->getSubprogram();sp && sp->getName()=="hlist_add_head") {
        outs()<<"function="<<f->getName()<<" site="<<site<<" source="<<loc->getFilename()<<':'<<loc->getLine()<<" scope="<<sp->getName()<<'\n';
        i.print(outs(),slots);outs()<<'\n';s->getPointerOperand()->print(outs(),slots);outs()<<'\n';
      }
  }
}
