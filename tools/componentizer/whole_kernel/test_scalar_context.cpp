// SPDX-License-Identifier: GPL-2.0-only
#include "trusted_entry.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
  assert(argc==2 || argc==3);LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[argc-1],error,context);assert(module);
  SmallVector<Function *,16> sources;
  for(Function &function:*module)if(!function.isDeclaration())sources.push_back(&function);
  if(argc==3) {
    DIBuilder debug(*module,true);
    for(Function *source:sources)
      for(Metadata *metadata:ebpfos::scalarContextAssumptions(*source,debug)->operands())
        outs()<<source->getName()<<','<<cast<MDString>(cast<MDTuple>(metadata)->getOperand(1))->getString()<<'\n';
    debug.finalize();return 0;
  }
  for(Function *source:sources) {
    unsigned before=source->getInstructionCount();
    DIBuilder debug(*module,true);
    auto tags=ebpfos::scalarContextAssumptions(*source,debug,true);
    debug.finalize();
    auto *entry=wk::appendTrustedEntry(*module,*source,"component/test",("_"+source->getName()).str());
    assert(entry==source && before==source->getInstructionCount());
    if(source->getName()=="scalar" || source->getName()=="increment") {
      assert(source->getAttributes().hasParamAttr(0,ebpfos::InferredMemoryContractAttribute));
      assert(!source->getArg(0)->hasNonNullAttr());
    }
    if(source->getName()=="tagged")
      assert(!source->getAttributes().hasParamAttr(0,ebpfos::InferredMemoryContractAttribute));
    for(Metadata *metadata:tags->operands()) {
      auto *tag=cast<MDTuple>(metadata);
      outs()<<source->getName()<<','<<cast<MDString>(tag->getOperand(1))->getString()<<'\n';
    }
  }
  assert(!verifyModule(*module,&errs()));
}
