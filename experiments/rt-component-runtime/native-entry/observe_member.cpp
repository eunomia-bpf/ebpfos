// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic hooks around an original compiled member, before verification.
// The member remains a direct caller-context subprogram. No source instruction
// or result is substituted; all hooks are C definitions in the same module.
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <set>
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=5&&argc!=6&&argc!=7){errs()<<"usage: observe-member INPUT OUTPUT MEMBER (--retain-only | ENTER EXIT [ROOT])\n";return 2;}
 LLVMContext c;SMDiagnostic diag;auto m=parseIRFile(argv[1],diag,c);
 if(!m){diag.print(argv[0],errs());return 1;}
 auto *f=m->getFunction(argv[3]);if(!f||f->isDeclaration()||f->isVarArg()){errs()<<"missing defined member\n";return 2;}
 f->removeFnAttr(Attribute::AlwaysInline);f->addFnAttr(Attribute::NoInline);
 if(argc==5){if(StringRef(argv[4])!="--retain-only")return 2;}
 else{
  if(argc==7){
   auto *root=m->getFunction(argv[6]);if(!root||root->isDeclaration())return 2;
   std::set<Function *> reachable{root};SmallVector<Function *> work{root};
   while(!work.empty()){auto *caller=work.pop_back_val();for(auto &i:instructions(caller))if(auto *call=dyn_cast<CallBase>(&i))if(auto *target=call->getCalledFunction())if(!target->isDeclaration()&&target!=f&&reachable.insert(target).second)work.push_back(target);}
   ValueToValueMapTy mapping;auto *copy=CloneFunction(f,mapping);copy->setName(f->getName()+".observed");copy->setLinkage(GlobalValue::ExternalLinkage);copy->setVisibility(GlobalValue::DefaultVisibility);unsigned redirected=0;
   for(auto *caller:reachable)for(auto &i:instructions(caller))if(auto *call=dyn_cast<CallBase>(&i))if(call->getCalledFunction()==f){call->setCalledFunction(copy);++redirected;}
   if(!redirected){errs()<<"member not called by selected root closure\n";return 2;}
   errs()<<"member_observation_root "<<root->getName()<<" redirected="<<redirected<<'\n';f=copy;
  }
  auto *enter=m->getFunction(argv[4]),*leave=m->getFunction(argv[5]);
  SmallVector<Type *> input,output;for(auto &a:f->args())input.push_back(a.getType());output=input;
  if(!f->getReturnType()->isIntegerTy()||f->getReturnType()->getIntegerBitWidth()>64)return 2;
  output.push_back(f->getReturnType());output.push_back(Type::getInt32Ty(c));
  if(!enter||!leave||enter->isDeclaration()||leave->isDeclaration()||
     enter->getFunctionType()!=FunctionType::get(Type::getInt32Ty(c),input,false)||
     leave->getFunctionType()!=FunctionType::get(Type::getVoidTy(c),output,false)){errs()<<"hook prototype does not match actual member\n";return 2;}
  // New observation effects invalidate purity only for the member and callers.
  std::set<Function *> affected{f};bool changed;
  do{changed=false;for(auto &caller:*m)for(auto &i:instructions(caller))if(auto *call=dyn_cast<CallBase>(&i))if(auto *target=call->getCalledFunction())if(affected.count(target))changed|=affected.insert(&caller).second;}while(changed);
  for(auto *fn:affected){fn->removeFnAttr(Attribute::Memory);fn->removeFnAttr(Attribute::NoSync);fn->removeFnAttr(Attribute::Speculatable);}
  for(auto &fn:*m)for(auto &i:instructions(fn))if(auto *call=dyn_cast<CallBase>(&i))if(auto *target=call->getCalledFunction())if(affected.count(target)){call->removeFnAttr(Attribute::Memory);call->removeFnAttr(Attribute::NoSync);call->removeFnAttr(Attribute::Speculatable);}
  SmallVector<Value *> args;for(auto &a:f->args())args.push_back(&a);
  IRBuilder<> at(&*f->getEntryBlock().getFirstInsertionPt());auto *token=at.CreateCall(enter,args,"observation.token");token->setCallingConv(enter->getCallingConv());
  SmallVector<ReturnInst *> exits;for(auto &i:instructions(f))if(auto *ret=dyn_cast<ReturnInst>(&i))exits.push_back(ret);
  if(exits.empty())return 2;
  for(auto *ret:exits){IRBuilder<> end(ret);auto values=args;values.push_back(ret->getReturnValue());values.push_back(token);auto *call=end.CreateCall(leave,values);call->setCallingConv(leave->getCallingConv());}
  errs()<<"observed_member "<<f->getName()<<" exits="<<exits.size()<<" callers="<<affected.size()-1<<'\n';
 }
 std::error_code error;raw_fd_ostream out(argv[2],error,sys::fs::OF_None);if(error){errs()<<error.message();return 1;}WriteBitcodeToFile(*m,out);return 0;
}
