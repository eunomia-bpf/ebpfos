// SPDX-License-Identifier: GPL-2.0-only
// Declare checked, non-NULL memory formals at outlined verification boundaries.
// No LLVM nonnull/dereferenceable promise, bytecode edit or verifier change.
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=3)return 2;
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 3;}
 unsigned tags=0;
 for(Function &function:*module){
  if(function.isDeclaration() || function.hasLocalLinkage() || function.getSection()=="syscall")continue;
  auto *scope=function.getSubprogram();if(!scope)continue;
  DenseMap<DILocalVariable *,DILocalVariable *> replacements;
  auto replace=[&](DILocalVariable *variable){
   unsigned arg=variable->getArg();
   if(variable->getScope()!=scope || !arg || arg>function.arg_size() ||
      !function.getArg(arg-1)->getType()->isPointerTy())return variable;
   auto found=replacements.find(variable);if(found!=replacements.end())return found->second;
   SmallVector<Metadata *,4> annotations;
   if(auto *existing=variable->getAnnotations().get())
    for(const MDOperand &operand:existing->operands())annotations.push_back(operand.get());
   annotations.push_back(MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:nonnull")}));
   auto *copy=DILocalVariable::get(context,scope,variable->getName(),variable->getFile(),variable->getLine(),
    variable->getType(),arg,variable->getFlags(),variable->getAlignInBits(),MDTuple::get(context,annotations));
   replacements[variable]=copy;++tags;outs()<<function.getName()<<','<<arg-1<<",arg:nonnull\n";return copy;
  };
  SmallVector<Metadata *,8> retained;
  for(DINode *node:scope->getRetainedNodes())retained.push_back(isa<DILocalVariable>(node)?replace(cast<DILocalVariable>(node)):node);
  for(Instruction &instruction:instructions(function)){
   if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(replace(value->getVariable()));
   for(DPValue &value:instruction.getDbgValueRange())value.setVariable(replace(value.getVariable()));
  }
  scope->replaceRetainedNodes(MDTuple::get(context,retained));
 }
 if(!tags || verifyModule(*module,&errs()))return 4;
 std::error_code error;raw_fd_ostream output(argv[2],error,sys::fs::OF_None);
 if(error)return 5;WriteBitcodeToFile(*module,output);return 0;
}
