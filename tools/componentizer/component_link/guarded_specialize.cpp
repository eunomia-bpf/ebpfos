// SPDX-License-Identifier: GPL-2.0-only
// Ordinary LLVM specialization. A scalar equality guard selects a constant
// clone; every other input executes the original body without new assumptions.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/Utils/CodeExtractor.h"
using namespace llvm;
static bool specialize(Function *root,unsigned index,uint64_t value) {
 LLVMContext &context=root->getContext();
 SmallVector<AllocaInst*,8> fixed;
 for(auto &instruction:root->getEntryBlock())
  if(auto *allocation=dyn_cast<AllocaInst>(&instruction))
   if(allocation->isStaticAlloca())fixed.push_back(allocation);
 ValueToValueMapTy mapping;
 auto *copy=CloneFunction(root,mapping);copy->setLinkage(GlobalValue::InternalLinkage);
 copy->setName(root->getName()+".scalar.specialization");
 auto *constant=ConstantInt::get(root->getArg(index)->getType(),value);
 copy->getArg(index)->replaceAllUsesWith(constant);
 auto *entry=BasicBlock::Create(context,"scalar.guard",root,&root->getEntryBlock());
 auto *hot=BasicBlock::Create(context,"scalar.hot",root);
 auto *general=entry->getNextNode();
 IRBuilder<> builder(entry);auto *guard=builder.CreateCondBr(builder.CreateICmpEQ(root->getArg(index),constant),hot,general);
 // These allocations already execute once on every original entry. Keep that
 // property when prepending the guard; never hoist conditional/loop allocations.
 for(auto *allocation:fixed)allocation->moveBefore(guard);
 builder.SetInsertPoint(hot);SmallVector<Value*,8> arguments;
 for(auto &arg:root->args())arguments.push_back(&arg);
 arguments[index]=constant;
 auto *call=builder.CreateCall(copy,arguments);call->setCallingConv(copy->getCallingConv());call->setAttributes(copy->getAttributes());
 if(auto *scope=root->getSubprogram())call->setDebugLoc(DILocation::get(context,0,0,scope));
 if(root->getReturnType()->isVoidTy())builder.CreateRetVoid();else builder.CreateRet(call);
 InlineFunctionInfo information;
 if(!InlineFunction(*call,information).isSuccess()||!copy->use_empty())return false;
 copy->eraseFromParent();return true;
}
int main(int argc,char **argv) {
 if(argc!=7){errs()<<"input.bc root argument|load:N constant output.bc report.json\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 1;}
 auto *root=module->getFunction(argv[2]);unsigned index=0;uint64_t value=0;
 std::string refusal;StringRef selector(argv[3]);bool loaded=selector.consume_front("load:");LoadInst *load=nullptr;Type *type=nullptr;
 if(selector.getAsInteger(10,index)||StringRef(argv[4]).getAsInteger(0,value))refusal="invalid scalar request";
 if(!root||root->isDeclaration()||root->isVarArg())refusal="missing fixed-ABI body";
 if(root&&!root->isDeclaration()) {
  if(loaded){unsigned n=0;for(auto &block:*root)for(auto &instruction:block)
    if(auto *candidate=dyn_cast<LoadInst>(&instruction))if(candidate->getType()->isIntegerTy()&&n++==index)load=candidate;
   if(load)type=load->getType();else refusal="integer load not found";
  }else if(index<root->arg_size()&&root->getArg(index)->getType()->isIntegerTy())type=root->getArg(index)->getType();
  else refusal="argument is not scalar integer";
  if(type) {
   unsigned width=type->getIntegerBitWidth();
   if(width>64||(width<64&&value>=(uint64_t(1)<<width)))refusal="constant outside argument width";
  }
  // These uncommon entry forms need a different ordinary LLVM transform.
  if(isa<PHINode>(root->getEntryBlock().begin()))refusal="entry PHI unsupported";
  for(auto &block:*root)for(auto &instruction:block)
   if(auto *call=dyn_cast<CallBase>(&instruction))
    if(call->getCalledOperand()->stripPointerCasts()==root)refusal="recursive root unsupported";
 }
 std::error_code error;raw_fd_ostream report(argv[6],error);if(error)return 1;
 json::Object result{{"root",argv[2]},{"selector",argv[3]},{"argument",int64_t(index)},
  {"constant",std::to_string(value)},{"accepted",refusal.empty()},
  {"refusal",refusal},{"fallback","original body on every unequal input"},
  {"scope","LLVM scalar equality specialization; ordinary verifier still required"}};
 if(!refusal.empty()){report<<json::Value(std::move(result))<<'\n';errs()<<refusal<<'\n';return 1;}
 Function *body=root;CallBase *continuation=nullptr;
 if(loaded){
  // Guard the existing SSA value after its one original read. Extract only a
  // closed, dominated continuation; no hoisting, rereading or assumed memory.
  auto *tail=SplitBlock(load->getParent(),load->getNextNode());DominatorTree dominators(*root);
  SmallVector<BasicBlock*,16> blocks{tail};
  for(auto &block:*root)if(&block!=tail&&dominators.dominates(tail,&block))blocks.push_back(&block);
  for(auto *block:blocks)for(auto *successor:successors(block))
   if(!dominators.dominates(tail,successor))refusal="load continuation has an external exit";
  if(refusal.empty()){
   CodeExtractorAnalysisCache cache(*root);CodeExtractor extractor(blocks,&dominators);
   body=extractor.extractCodeRegion(cache);
   if(!body)refusal="LLVM refused load continuation extraction";
   else {
    for(auto *user:body->users())if(auto *call=dyn_cast<CallBase>(user))if(call->getFunction()==root)continuation=call;
    bool found=false;
    if(continuation)for(unsigned n=0;n<continuation->arg_size();++n)if(continuation->getArgOperand(n)==load){index=n;found=true;break;}
    if(!found)refusal="loaded value is not a continuation input";
   }
  }
 }
 if(!refusal.empty()){result["accepted"]=false;result["refusal"]=refusal;report<<json::Value(std::move(result))<<'\n';errs()<<refusal<<'\n';return 1;}
 if(!specialize(body,index,value)){errs()<<"LLVM refused specialization inline\n";return 1;}
 if(continuation){
  if(auto *scope=root->getSubprogram())continuation->setDebugLoc(DILocation::get(context,0,0,scope));
  InlineFunctionInfo information;
  if(!InlineFunction(*continuation,information).isSuccess()||!body->use_empty()){errs()<<"LLVM refused continuation inline\n";return 1;}
  body->eraseFromParent();
 }
 if(verifyModule(*module,&errs()))return 1;
 raw_fd_ostream output(argv[5],error,sys::fs::OF_None);if(error)return 1;
 WriteBitcodeToFile(*module,output);report<<json::Value(std::move(result))<<'\n';return 0;
}
