// SPDX-License-Identifier: GPL-2.0-only
#include "../../tools/componentizer/btf_container_pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
 if(argc!=5)return 2;
 LLVMContext context;SMDiagnostic error;
 if(StringRef(argv[1])=="--mutate") {
  auto module=parseIRFile(argv[2],error,context);if(!module)return 2;
  ImageTypes types(argv[4],module->getDataLayout());unsigned changed=0;
  for(Function &f:*module) {
   if(f.isDeclaration() || f.arg_size()!=3)continue;
   if(f.getName()=="bpf_rdonly_cast")continue;
   LoadInst *target=nullptr;
   for(Instruction &i:instructions(f))if(auto *load=dyn_cast<LoadInst>(&i)) {
    auto raw=rawAddress(types,load->getPointerOperand());
    if(raw && raw->root==f.getArg(0) && raw->offset==16) {
     if(target)return 1;target=load;
    }
   }
   if(!target)return 1;
   auto *predecessor=target->getParent();
   auto *block=predecessor->splitBasicBlock(target,"view.bridge");
   auto *alias=PHINode::Create(f.getArg(0)->getType(),1,"enclosing.alias",&block->front());
   alias->addIncoming(f.getArg(0),predecessor);
   IRBuilder<> at(target);Value *base=alias;int64_t offset=16;
   auto *pick=at.CreateICmpNE(f.getArg(2),at.getInt32(0));
   if(f.getName()=="nested") {
    auto *second=PHINode::Create(alias->getType(),1,"second.alias",&block->front());
    second->addIncoming(f.getArg(0),predecessor);base=at.CreateSelect(pick,alias,second);
   } else if(f.getName()=="equal_offset") {
    base=at.CreateSelect(pick,at.CreateGEP(at.getInt8Ty(),alias,at.getInt64(8)),
        at.CreateGEP(at.getInt8Ty(),f.getArg(0),at.getInt64(8)));offset-=8;
   } else if(f.getName()=="different_roots")base=at.CreateSelect(pick,alias,f.getArg(1));
   else if(f.getName()=="different_offsets")base=at.CreateSelect(pick,alias,
       at.CreateGEP(at.getInt8Ty(),f.getArg(0),at.getInt64(8)));
   else if(f.getName()=="nullable")base=at.CreateSelect(pick,alias,ConstantPointerNull::get(at.getPtrTy()));
   else if(f.getName()=="unknown_offset")base=at.CreateGEP(at.getInt8Ty(),alias,at.CreateSExt(f.getArg(2),at.getInt64Ty()));
   else if(f.getName()=="narrowed")base=at.CreateIntToPtr(at.CreateZExt(
       at.CreateTrunc(at.CreatePtrToInt(alias,at.getInt64Ty()),at.getInt32Ty()),at.getInt64Ty()),at.getPtrTy());
   else if(f.getName()=="cyclic") {
    // A valid self-backedge retains an unresolved identity root.
    auto *exit=block->splitBasicBlock(target,"cycle.exit");
    block->getTerminator()->eraseFromParent();at.SetInsertPoint(block);
    at.CreateCondBr(pick,block,exit);alias->addIncoming(alias,block);at.SetInsertPoint(target);
   }
   target->setOperand(0,at.CreateGEP(at.getInt8Ty(),base,at.getInt64(offset)));++changed;
  }
  if(changed!=11 || verifyModule(*module,&errs()))return 1;
  std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 2;WriteBitcodeToFile(*module,out);return 0;
 }
 LLVMContext afterContext;
 auto before=parseIRFile(argv[1],error,context),after=parseIRFile(argv[2],error,afterContext);
 if(!before || !after)return 2;
 ImageTypes left(argv[3],before->getDataLayout()),right(argv[3],after->getDataLayout());
 bool candidate=StringRef(argv[4])=="candidate";unsigned casts=0;
 for(Function &f:*before) {
  if(f.isDeclaration())continue;auto *next=after->getFunction(f.getName());if(!next)return 1;
  bool positive=f.getName()=="one" || f.getName()=="nested" || f.getName()=="equal_offset" || f.getName()=="volatile_read";
  SmallVector<LoadInst *,4> loads,lowered;SmallVector<StoreInst *,4> stores,newStores;
  SmallVector<ICmpInst *,4> guards,newGuards;
  for(Instruction &i:instructions(f)) {
   if(auto *p=dyn_cast<LoadInst>(&i))loads.push_back(p);
   if(auto *p=dyn_cast<StoreInst>(&i))stores.push_back(p);
   if(auto *p=dyn_cast<ICmpInst>(&i))guards.push_back(p);
  }
  for(Instruction &i:instructions(next)) {
   if(auto *p=dyn_cast<LoadInst>(&i))lowered.push_back(p);
   if(auto *p=dyn_cast<StoreInst>(&i))newStores.push_back(p);
   if(auto *p=dyn_cast<ICmpInst>(&i))newGuards.push_back(p);
  }
  if(loads.size()!=lowered.size() || stores.size()!=newStores.size() || guards.size()!=newGuards.size())return 1;
  for(unsigned n=0;n<guards.size();++n) {
   if(guards[n]->getPredicate()!=newGuards[n]->getPredicate())return 1;
   for(Value *operand:newGuards[n]->operands())if(auto *call=dyn_cast<CallInst>(operand))
    if(call->getCalledFunction() && call->getCalledFunction()->getName()=="bpf_rdonly_cast")return 1;
  }
  for(unsigned n=0;n<stores.size();++n) {
   auto a=rawAddress(left,stores[n]->getPointerOperand()),b=rawAddress(right,newStores[n]->getPointerOperand());
   if(!a || !b || a->offset!=b->offset || cast<Argument>(a->root)->getArgNo()!=cast<Argument>(b->root)->getArgNo() ||
       stores[n]->isVolatile()!=newStores[n]->isVolatile() || stores[n]->getOrdering()!=newStores[n]->getOrdering())return 1;
  }
  unsigned seen=0;
  for(unsigned n=0;n<loads.size();++n) {
   auto *old=loads[n],*load=lowered[n];
   if(old->isVolatile()!=load->isVolatile() || old->getOrdering()!=load->getOrdering() ||
       old->getAlign()!=load->getAlign() || old->getSyncScopeID()!=load->getSyncScopeID())return 1;
   auto *gep=dyn_cast<GetElementPtrInst>(load->getPointerOperand());
   auto *call=gep?dyn_cast<CallInst>(gep->getPointerOperand()):nullptr;
   if(!call || !call->getCalledFunction() || call->getCalledFunction()->getName()!="bpf_rdonly_cast")continue;
   if(!candidate || !positive || old->isAtomic())return 1;++casts;++seen;
   auto original=rawAddress(left,old->getPointerOperand()),base=rawAddress(right,call->getArgOperand(0));APInt offset(64,0);
   if(!original || !base || !gep->accumulateConstantOffset(right.layout,offset) ||
       original->offset!=base->offset+offset.getSExtValue() ||
       cast<Argument>(original->root)->getArgNo()!=cast<Argument>(base->root)->getArgNo())return 1;
   auto *id=dyn_cast<ConstantInt>(call->getArgOperand(1));
   if(!id || right.image.name(id->getZExtValue())!="parent")return 1;
  }
  if(seen!=(candidate && positive?1u:0u))return 1;
 }
 return casts==(candidate?4u:0u)?0:1;
}
