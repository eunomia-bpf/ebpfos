// SPDX-License-Identifier: GPL-2.0-only
#include SUFFIX_HEADER
#include "llvm/IR/Verifier.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Transforms/Utils/LowerMemIntrinsics.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=2 && argc!=3)return 2;LLVMContext c;Module m("suffix-controls",c);m.setTargetTriple("x86_64-unknown-linux-gnu");m.setDataLayout("e-p:64:64-i64:64-n32:64-S128");unsigned cases=0,accepted=0;
 SmallVector<std::pair<MemSetInst *,bool>,20> selected;
 for(StringRef mode:{"bounded","nonzero","empty","full","unknown_start","negative_start","wrong_end","wrong_difference","addition_length","volatile","global","argument","dynamic_alloca","address_space","interior_base","different_index","other_index_width"}) {
  auto *ft=FunctionType::get(Type::getVoidTy(c),{Type::getInt64Ty(c),Type::getInt8Ty(c),PointerType::getUnqual(c)},false);auto *fn=Function::Create(ft,GlobalValue::ExternalLinkage,"suffix_"+mode,m);IRBuilder<> b(BasicBlock::Create(c,"entry",fn));
  unsigned space=mode=="address_space"?1:0;Value *object=b.CreateAlloca(ArrayType::get(b.getInt8Ty(),24),space,mode=="dynamic_alloca"?fn->getArg(0):nullptr,"buffer");b.CreateMemSet(object,b.getInt8(165),24,MaybeAlign(1));
  if(mode=="global")object=new GlobalVariable(m,ArrayType::get(b.getInt8Ty(),24),false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(ArrayType::get(b.getInt8Ty(),24)),"buffer_global");
  if(mode=="argument")object=fn->getArg(2);
  if(mode=="interior_base")object=b.CreateGEP(b.getInt8Ty(),object,b.getInt64(1));
  Value *start=b.CreateIntrinsic(Intrinsic::umin,{b.getInt64Ty()},{fn->getArg(0),b.getInt64(24)});
  if(mode=="unknown_start")start=fn->getArg(0);
  if(mode=="negative_start")start=b.getInt64(-1);
  if(mode=="empty")start=b.getInt64(24);
  if(mode=="full")start=b.getInt64(0);
  Value *index=start;
  if(mode=="different_index")index=b.CreateXor(start,b.getInt64(1));
  if(mode=="other_index_width")index=b.CreateTrunc(start,b.getInt32Ty());
  auto *dest=b.CreateGEP(b.getInt8Ty(),object,index);Value *length=b.CreateSub(b.getInt64(mode=="wrong_end"?23:24),mode=="wrong_difference"?fn->getArg(0):start);
  if(mode=="addition_length")length=b.CreateAdd(start,b.getInt64(24));
  // Constants need an instruction too: the helper inspects the source subtraction.
  if(!isa<Instruction>(length))length=BinaryOperator::CreateSub(b.getInt64(24),start,"length",b.GetInsertBlock());
  auto *set=b.CreateMemSet(dest,mode=="nonzero"?static_cast<Value *>(fn->getArg(1)):static_cast<Value *>(b.getInt8(0)),length,MaybeAlign(1),mode=="volatile");set->setMetadata("ebpfos.source.write.function",MDTuple::get(c,{MDString::get(c,"source-authority")}));
  b.CreateMemCpy(fn->getArg(2),MaybeAlign(1),object,MaybeAlign(1),24);b.CreateRetVoid();bool expected=mode=="bounded"||mode=="nonzero"||mode=="empty"||mode=="full";selected.emplace_back(cast<MemSetInst>(set),expected);++cases;
 }
 if(verifyModule(m,&errs()))return 3;std::error_code e;raw_fd_ostream before(std::string(argv[1])+"-before.ll",e);if(e)return 4;m.print(before,nullptr);before.close();
 for(auto [set,expected]:selected){auto *fn=set->getFunction();bool actual;bool expanded=argc==3;Value *value=set->getValue();if(expanded){auto *owner=set->getMetadata("ebpfos.source.write.function");expandMemSetAsLoop(set);set->eraseFromParent();for(Instruction &i:instructions(fn))if(auto *store=dyn_cast<StoreInst>(&i))store->setMetadata("ebpfos.source.write.function",owner);actual=ebpfos::canonicalizeLocalSuffixSets(m)!=0;}else actual=ebpfos::expandLocalSuffixSet(*set);outs()<<fn->getName()<<'\t'<<actual<<'\n';if(actual!=expected)return 5;if(actual){unsigned stores=0;for(Instruction &i:instructions(fn))if(auto *store=dyn_cast<StoreInst>(&i)){++stores;if(!store->getMetadata("ebpfos.source.write.function")||store->getValueOperand()!=value)return 6;}if(stores!=1)return 7;if(!expanded)set->eraseFromParent();++accepted;}}
 if(ebpfos::canonicalizeLocalSuffixSets(m)!=0)return 10;
 if(verifyModule(m,&errs()))return 8;raw_fd_ostream after(std::string(argv[1])+"-after.ll",e);if(e)return 9;m.print(after,nullptr);outs()<<"LOCAL_SUFFIX_CONTROLS cases="<<cases<<" accepted="<<accepted<<" excluded="<<cases-accepted<<'\n';
}
