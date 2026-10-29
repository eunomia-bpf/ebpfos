// SPDX-License-Identifier: GPL-2.0-only
#include "../idioms/readonly_argument_contracts.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
  assert(argc>=2 && argc<=4);LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[argc==4?2:argc-1],error,context);assert(module);
  if(argc==4) {
    ebpfos::readonly_arguments::retainPreparedPrimitiveReadContracts(*module,true);
    assert(!verifyModule(*module,&errs()));
    std::error_code ec;raw_fd_ostream output(argv[3],ec);assert(!ec);
    WriteBitcodeToFile(*module,output);return 0;
  }
  if(argc==3) {
    for(Function &function:*module)if(!function.isDeclaration())
      for(Argument &argument:function.args())
        if(ebpfos::readonly_arguments::primitiveReadContract(argument,true))
          outs()<<function.getName()<<','<<argument.getArgNo()<<'\n';
    return 0;
  }
  unsigned before=0;for(Function &function:*module)before+=function.getInstructionCount();
  assert(ebpfos::readonly_arguments::retainPreparedPrimitiveReadContracts(*module,true));
  assert(!ebpfos::readonly_arguments::retainPreparedPrimitiveReadContracts(*module,true));
  unsigned after=0;for(Function &function:*module)after+=function.getInstructionCount();
  assert(before==after && !verifyModule(*module,&errs()));
  for(Function &function:*module)if(auto *scope=function.getSubprogram())
    for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))
      if(variable->getScope()==scope && variable->getRawAnnotations())
        for(Metadata *metadata:cast<MDNode>(variable->getRawAnnotations())->operands()) {
          auto *pair=cast<MDTuple>(metadata);
          outs()<<function.getName()<<','<<variable->getArg()<<','<<
              cast<MDString>(pair->getOperand(1))->getString()<<'\n';
        }
}
