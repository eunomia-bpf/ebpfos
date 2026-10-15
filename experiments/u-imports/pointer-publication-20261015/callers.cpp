// SPDX-License-Identifier: GPL-2.0-only
// Load-only callers; no target body is executed.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Operator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 1;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 2;
 auto *root=m->getFunction("try_release_thread_stack_to_cache");if(!root)return 3;
 SmallVector<CallInst *,2> sites;
 for(Function &f:*m)for(Instruction &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i))
  if(call->getCalledFunction()==root)sites.push_back(call);
 if(sites.size()!=1)return 4;auto *call=sites.front();IRBuilder<> builder(call);StringRef mode=argv[2];
 Value *actual=call->getArgOperand(0),*replacement=nullptr;
 if(mode=="null")replacement=ConstantPointerNull::get(builder.getPtrTy());
 if(mode=="scalar")replacement=ConstantExpr::getIntToPtr(builder.getInt64(19),builder.getPtrTy());
 if(mode=="map") {
  auto *type=ArrayType::get(builder.getInt8Ty(),72);
  replacement=new GlobalVariable(*m,type,false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(type),"invalid_map");
 }
 if(mode=="interior")replacement=builder.CreateGEP(builder.getInt8Ty(),actual,builder.getInt64(1));
 if(mode=="wrong-record") {
  auto *load=dyn_cast<LoadInst>(actual);auto *address=load ? dyn_cast<GEPOperator>(load->getPointerOperand()):nullptr;
  if(!address)return 5;replacement=address->getPointerOperand();
 }
 if(mode=="untrusted") {
  auto *wrapper=Function::Create(root->getFunctionType(),GlobalValue::ExternalLinkage,"untrusted_publication_caller",*m);
  wrapper->setCallingConv(root->getCallingConv());wrapper->setSection(".text");wrapper->addFnAttr(Attribute::NoInline);
  auto *source=root->getSubprogram();DIBuilder debug(*m,true);
  auto *scope=debug.createFunction(source->getScope(),wrapper->getName(),wrapper->getName(),source->getFile(),source->getLine(),source->getType(),source->getLine(),DINode::FlagZero,DISubprogram::SPFlagDefinition);
  scope->replaceUnit(source->getUnit());
  wrapper->setSubprogram(scope);
  auto *description=cast<DIType>(source->getType()->getTypeArray()[1]);
  auto tags=debug.getOrCreateArray({MDTuple::get(c,{MDString::get(c,"btf_decl_tag"),MDString::get(c,"arg:untrusted")})});
  auto *variable=debug.createParameterVariable(scope,"object",1,source->getFile(),source->getLine(),description,true,DINode::FlagZero,tags);
  IRBuilder<> body(BasicBlock::Create(c,"entry",wrapper));
  body.SetCurrentDebugLocation(DILocation::get(c,source->getLine(),0,scope));
  debug.insertDbgValueIntrinsic(wrapper->getArg(0),variable,debug.createExpression(),
      DILocation::get(c,source->getLine(),0,scope),body.GetInsertBlock());
  auto *forward=body.CreateCall(root,{wrapper->getArg(0)});
  forward->setCallingConv(root->getCallingConv());body.CreateRet(forward);debug.finalizeSubprogram(scope);debug.finalize();call->setCalledFunction(wrapper);
  replacement=actual;
 }
 if(!replacement)return 6;call->setArgOperand(0,replacement);
 if(verifyModule(*m,&errs()))return 7;
 std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);
}
