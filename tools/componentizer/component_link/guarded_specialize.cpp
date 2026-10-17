// SPDX-License-Identifier: GPL-2.0-only
// Ordinary LLVM specialization. A scalar equality guard selects a constant
// clone; every other input executes the original body without new assumptions.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=7){errs()<<"input.bc root argument constant output.bc report.json\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 1;}
 auto *root=module->getFunction(argv[2]);unsigned index=0;uint64_t value=0;
 std::string refusal;
 if(StringRef(argv[3]).getAsInteger(10,index)||StringRef(argv[4]).getAsInteger(0,value))refusal="invalid scalar request";
 if(!root||root->isDeclaration()||root->isVarArg())refusal="missing fixed-ABI body";
 if(root&&!root->isDeclaration()) {
  if(index>=root->arg_size()||!root->getArg(index)->getType()->isIntegerTy())refusal="argument is not scalar integer";
  else {
   unsigned width=root->getArg(index)->getType()->getIntegerBitWidth();
   if(width>64||(width<64&&value>=(uint64_t(1)<<width)))refusal="constant outside argument width";
  }
  // These uncommon entry forms need a different ordinary LLVM transform.
  if(isa<PHINode>(root->getEntryBlock().begin()))refusal="entry PHI unsupported";
  for(auto &block:*root)for(auto &instruction:block)
   if(auto *call=dyn_cast<CallBase>(&instruction))
    if(call->getCalledOperand()->stripPointerCasts()==root)refusal="recursive root unsupported";
 }
 std::error_code error;raw_fd_ostream report(argv[6],error);if(error)return 1;
 json::Object result{{"root",argv[2]},{"argument",int64_t(index)},
  {"constant",std::to_string(value)},{"accepted",refusal.empty()},
  {"refusal",refusal},{"fallback","original body on every unequal input"},
  {"scope","LLVM scalar equality specialization; ordinary verifier still required"}};
 if(!refusal.empty()){report<<json::Value(std::move(result))<<'\n';errs()<<refusal<<'\n';return 1;}
 ValueToValueMapTy mapping;
 auto *copy=CloneFunction(root,mapping);copy->setLinkage(GlobalValue::InternalLinkage);
 copy->setName(root->getName()+".scalar.specialization");
 auto *constant=ConstantInt::get(root->getArg(index)->getType(),value);
 copy->getArg(index)->replaceAllUsesWith(constant);
 auto *entry=BasicBlock::Create(context,"scalar.guard",root,&root->getEntryBlock());
 auto *hot=BasicBlock::Create(context,"scalar.hot",root);
 auto *general=entry->getNextNode();
 IRBuilder<> builder(entry);builder.CreateCondBr(builder.CreateICmpEQ(root->getArg(index),constant),hot,general);
 builder.SetInsertPoint(hot);SmallVector<Value*,8> arguments;
 for(auto &arg:root->args())arguments.push_back(&arg);
 arguments[index]=constant;
 auto *call=builder.CreateCall(copy,arguments);call->setCallingConv(copy->getCallingConv());call->setAttributes(copy->getAttributes());
 if(auto *scope=root->getSubprogram())call->setDebugLoc(DILocation::get(context,0,0,scope));
 if(root->getReturnType()->isVoidTy())builder.CreateRetVoid();else builder.CreateRet(call);
 InlineFunctionInfo information;
 if(!InlineFunction(*call,information).isSuccess()){errs()<<"LLVM refused specialization inline\n";return 1;}
 if(!copy->use_empty()){errs()<<"unexpected specialization escape\n";return 1;}
 copy->eraseFromParent();
 if(verifyModule(*module,&errs()))return 1;
 raw_fd_ostream output(argv[5],error,sys::fs::OF_None);if(error)return 1;
 WriteBitcodeToFile(*module,output);report<<json::Value(std::move(result))<<'\n';return 0;
}
