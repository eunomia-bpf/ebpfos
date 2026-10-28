// SPDX-License-Identifier: GPL-2.0-only
// A negative control removes only the compiler's loop declaration.
#include "../debug_linkage.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module)return 2;
 for(Function &function:*module)if(auto *old=function.getSubprogram()) {
  SmallVector<Metadata *,4> tags;
  if(auto *annotations=dyn_cast_or_null<MDNode>(old->getRawAnnotations()))
   for(auto &operand:annotations->operands()) {
    auto *tag=dyn_cast_or_null<MDNode>(operand.get());
    auto *value=tag && tag->getNumOperands()==2 ? dyn_cast<MDString>(tag->getOperand(1)):nullptr;
    if(!value || value->getString()!="loop:kernel_protocol")tags.push_back(operand.get());
   }
  auto *revised=DISubprogram::getDistinct(context,old->getScope(),old->getName(),old->getLinkageName(),
   old->getFile(),old->getLine(),old->getType(),old->getScopeLine(),old->getContainingType(),
   old->getVirtualIndex(),old->getThisAdjustment(),old->getFlags(),old->getSPFlags(),old->getUnit(),
   old->getTemplateParams(),old->getDeclaration(),nullptr,old->getThrownTypes(),MDTuple::get(context,tags));
  ebpfos::rebaseDebugSubprogram(function,revised);
 }
 if(verifyModule(*module,&errs()))return 2;
 std::error_code code;raw_fd_ostream output(argv[2],code);if(code)return 2;
 WriteBitcodeToFile(*module,output);return 0;
}
