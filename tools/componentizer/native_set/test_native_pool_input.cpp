// SPDX-License-Identifier: GPL-2.0-only
// Pick a real private constant with a file-static C declaration for the
// compiler fixture. This reads source metadata; it grants no storage rights.
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module)return 3;
 for(auto &global:module->globals()) {
  auto *type=dyn_cast<ArrayType>(global.getValueType());
  if(!global.hasPrivateLinkage()||!global.isConstant()||!global.hasInitializer()||
      global.isThreadLocal()||global.getAddressSpace()||global.hasSection()||!type||
      !type->getElementType()->isIntegerTy(8)||type->getNumElements()<4||type->getNumElements()>4096)continue;
  SmallVector<DIGlobalVariableExpression *,2> descriptions;global.getDebugInfo(descriptions);
  for(auto *description:descriptions) {
   auto *variable=description->getVariable();
   if(!variable->isLocalToUnit()||variable->getName().empty()||
       description->getExpression()->getNumElements()||
       (!isa_and_nonnull<DICompileUnit>(variable->getScope())&&
        !isa_and_nonnull<DIFile>(variable->getScope())))continue;
   outs()<<json::Value(json::Object{{"symbol",global.getName().str()},
       {"bytes",int64_t(type->getNumElements())},{"declaration",variable->getName().str()}})<<'\n';
   return 0;
  }
 }
 return 4;
}
