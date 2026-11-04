// SPDX-License-Identifier: GPL-2.0-only
#include "../idioms/readonly_record_arguments.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
  bool sourceProgram=argc==5 && StringRef(argv[1])=="--source-program";
  assert(sourceProgram || argc==3 || argc==4);LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[sourceProgram?2:1],error,context);assert(module);
  if(sourceProgram) {
    // Production exposes the actual C entry. Restore only this fixture's
    // program section; retain its source bodies, prototypes and metadata.
    auto *program=module->getFunction(argv[3]);assert(program && !program->isDeclaration());
    assert(program->getSection().starts_with("component/") ||
           program->getSection().starts_with("component.s/"));
    program->setSection("syscall");assert(!verifyModule(*module,&errs()));
    std::error_code ec;raw_fd_ostream output(argv[4],ec);assert(!ec);
    WriteBitcodeToFile(*module,output);return 0;
  }
  ebpfos::ImageTypes types(argv[2],module->getDataLayout());
  unsigned before=0;for(Function &function:*module)before+=function.getInstructionCount();
  ebpfos::readonly_arguments::retainRecordReadContracts(*module,types);
  assert(!ebpfos::readonly_arguments::retainRecordReadContracts(*module,types));
  unsigned after=0;for(Function &function:*module)after+=function.getInstructionCount();
  assert(before==after && !verifyModule(*module,&errs()));
  if(argc==4) {
    std::error_code ec;raw_fd_ostream output(argv[3],ec);assert(!ec);WriteBitcodeToFile(*module,output);return 0;
  }
  for(Function &function:*module)if(auto *scope=function.getSubprogram())
    for(DINode *node:scope->getRetainedNodes())if(auto *v=dyn_cast<DILocalVariable>(node))
      if(v->getScope()==scope && v->getRawAnnotations())
        for(Metadata *md:cast<MDNode>(v->getRawAnnotations())->operands()) {
          auto *tag=cast<MDTuple>(md);
          outs()<<function.getName()<<','<<v->getArg()<<','<<cast<MDString>(tag->getOperand(1))->getString()<<'\n';
        }
}
