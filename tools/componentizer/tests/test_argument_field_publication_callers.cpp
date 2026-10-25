// SPDX-License-Identifier: GPL-2.0-only
// Negative/NULL measurement callers; never modify the selected original body.
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/IR/DIBuilder.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=7)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module)return 3;
  auto *root=module->getFunction(argv[2]);unsigned index=atoi(argv[3]),packet=atoi(argv[4]);
  if(!root || index>=root->arg_size() || packet>=root->arg_size())return 4;
  StringRef mode=argv[5];SmallVector<CallBase *,4> sites;
  for(Function &function:*module)if(&function!=root)for(Instruction &instruction:instructions(function))
    if(auto *call=dyn_cast<CallBase>(&instruction);call && call->getCalledFunction()==root)sites.push_back(call);
  Function *forward=nullptr;
  if(mode=="untrusted") {
    auto *scope=root->getSubprogram();if(!scope || !scope->getType())return 5;
    forward=Function::Create(root->getFunctionType(),GlobalValue::ExternalLinkage,
        "__publication_untrusted_forward",*module);
    forward->setAttributes(root->getAttributes());forward->setSection(".text");
    DIBuilder debug(*module,true);auto *file=debug.createFile("untrusted-publication-caller","/");
    auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"diagnostic only",true,"",0);
    auto *subprogram=debug.createFunction(file,forward->getName(),forward->getName(),file,1,
        scope->getType(),1,DINode::FlagZero,DISubprogram::SPFlagDefinition);
    subprogram->replaceUnit(unit);forward->setSubprogram(subprogram);
    SmallVector<Metadata *,8> retained;
    for(DINode *node:scope->getRetainedNodes())if(auto *parameter=dyn_cast<DILocalVariable>(node)) {
      unsigned arg=parameter->getArg();if(!arg || arg>root->arg_size())continue;
      auto *annotations=parameter->getAnnotations().get();
      if(arg==index+1)annotations=MDTuple::get(context,{MDTuple::get(context,{
          MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:untrusted")})});
      retained.push_back(DILocalVariable::get(context,subprogram,parameter->getName(),file,1,
          parameter->getType(),arg,parameter->getFlags(),parameter->getAlignInBits(),annotations));
    }
    subprogram->replaceRetainedNodes(debug.getOrCreateArray(retained));
    auto *body=BasicBlock::Create(context,"entry",forward);IRBuilder<> builder(body);
    builder.SetCurrentDebugLocation(DILocation::get(context,1,1,subprogram));
    SmallVector<Value *,8> values;for(auto &arg:forward->args())values.push_back(&arg);
    auto *call=builder.CreateCall(root,values);if(root->getReturnType()->isVoidTy())builder.CreateRetVoid();else builder.CreateRet(call);
    debug.finalize();
  }
  unsigned changed=0;
  for(CallBase *call:sites) {
    if(mode=="null")call->setArgOperand(index,ConstantPointerNull::get(cast<PointerType>(root->getArg(index)->getType())));
    else if(mode=="bytes")call->setArgOperand(index,call->getArgOperand(packet));
    else if(mode=="untrusted")call->setCalledFunction(forward);
    else return 6;
    ++changed;
  }
  if(!changed)return 7;
  std::error_code ec;raw_fd_ostream out(argv[6],ec,sys::fs::OF_None);if(ec)return 8;
  WriteBitcodeToFile(*module,out);return 0;
}
