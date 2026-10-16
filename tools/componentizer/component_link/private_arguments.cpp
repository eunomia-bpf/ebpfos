// SPDX-License-Identifier: GPL-2.0-only
// Remove unused trailing scalar formals from closed, compiler-private bodies.
// Keep pointer formals, source interfaces, checks and body computations intact.
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <fstream>
#include <set>
using namespace llvm;
static AttributeList prefix(AttributeList attrs,unsigned count,LLVMContext &context){
 SmallVector<AttributeSet,8> parameters;
 for(unsigned i=0;i<count;++i)parameters.push_back(attrs.getParamAttrs(i));
 return AttributeList::get(context,attrs.getFnAttrs(),attrs.getRetAttrs(),parameters);
}
int main(int argc,char **argv){
 if(argc!=5){errs()<<"usage: private-arguments INPUT.bc MEMBERS OUTPUT.bc REPORT.json\n";return 2;}
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],errs());return 3;}
 std::ifstream input(argv[2]);std::set<std::string> selected;std::string name;
 while(std::getline(input,name))if(!name.empty())selected.insert(name);
 if(!input.eof()||selected.empty())return 4;
 SmallVector<Function *,16> candidates;json::Array report;
 for(auto &function:*module){
  if(function.isDeclaration()||selected.count(function.getName().str())||!function.hasLinkOnceODRLinkage()||function.isVarArg()||function.use_empty())continue;
  SmallVector<std::pair<unsigned,MDNode *>,8> metadata;function.getAllMetadata(metadata);
  if(llvm::any_of(metadata,[](auto item){return item.first!=LLVMContext::MD_dbg;}))continue;
  if(function.hasFnAttribute("ebpfos.scalar-tail"))continue;
  auto *scope=function.getSubprogram();
  if(!scope||!scope->isDistinct()||!scope->getType()||scope->getType()->getTypeArray().size()!=function.arg_size()+1)continue;
  unsigned count=function.arg_size();
  while(count&&function.getArg(count-1)->getType()->isIntegerTy()&&function.getArg(count-1)->use_empty())--count;
  if(count==function.arg_size())continue;
  bool direct=llvm::all_of(function.users(),[&](User *user){
   auto *call=dyn_cast<CallInst>(user);
   return call&&call->getCalledOperand()==&function&&call->getFunctionType()==function.getFunctionType()&&
       call->getCallingConv()==function.getCallingConv()&&!call->isMustTailCall()&&!call->getNumOperandBundles();
  });
  if(direct)candidates.push_back(&function);
 }
 DIBuilder debug(*module,true);
 for(auto *before:candidates){
  unsigned oldCount=before->arg_size(),count=oldCount;
  while(count&&before->getArg(count-1)->getType()->isIntegerTy()&&before->getArg(count-1)->use_empty())--count;
  ValueToValueMapTy values;
  for(unsigned i=count;i<oldCount;++i)values[before->getArg(i)]=PoisonValue::get(before->getArg(i)->getType());
  auto *after=CloneFunction(before,values);after->setAttributes(prefix(before->getAttributes(),count,context));
  auto *scope=after->getSubprogram();auto *original=before->getSubprogram();SmallVector<Metadata *,8> types;
  for(unsigned i=0;i<=count;++i)types.push_back(original->getType()->getTypeArray()[i]);
  scope->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(types),original->getType()->getFlags(),original->getType()->getCC()));
  SmallVector<Metadata *,8> retained;
  for(auto *node:scope->getRetainedNodes()){
   auto *variable=dyn_cast<DILocalVariable>(node);if(!variable||!variable->isParameter()||variable->getArg()<=count)retained.push_back(node);
  }
  scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
  SmallVector<CallInst *,16> calls;for(auto *user:before->users())calls.push_back(cast<CallInst>(user));
  for(auto *call:calls){
   SmallVector<Value *,8> arguments;for(unsigned i=0;i<count;++i)arguments.push_back(call->getArgOperand(i));
   auto *next=CallInst::Create(after->getFunctionType(),after,arguments,"",call);
   next->setCallingConv(call->getCallingConv());next->setTailCallKind(call->getTailCallKind());
   next->setAttributes(prefix(call->getAttributes(),count,context));next->copyMetadata(*call);next->setDebugLoc(call->getDebugLoc());
   next->takeName(call);call->replaceAllUsesWith(next);call->eraseFromParent();
  }
  std::string symbol=before->getName().str();if(!before->use_empty())return 5;
  before->eraseFromParent();after->setName(symbol);scope->replaceLinkageName(MDString::get(context,symbol));
  report.push_back(json::Object{{"function",symbol},{"arguments_before",oldCount},{"arguments_after",count},{"calls",calls.size()}});
 }
 debug.finalize();if(verifyModule(*module,&errs()))return 6;
 std::error_code ec;raw_fd_ostream output(argv[3],ec,sys::fs::OF_None);if(ec)return 7;
 WriteBitcodeToFile(*module,output);raw_fd_ostream summary(argv[4],ec,sys::fs::OF_None);if(ec)return 7;
 summary<<json::Value(std::move(report));return 0;
}
