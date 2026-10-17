// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "variadic_words.h"
#include "program_string_storage.h"
#include "llvm/IR/InstIterator.h"
namespace ebpfos::native_set {
struct FormattedListWords {
  llvm::CallInst *call=nullptr;
  unsigned formatIndex=0,listIndex=0;
  llvm::SmallVector<llvm::Value *,8> words;
  llvm::AllocaInst *list=nullptr,*saved=nullptr,*overflow=nullptr;
  std::string format,profile,savedPrefix,reason;
};
// Recover a disposable compiler-built SysV list without loading or encoding
// pointer words. Every address escape and every competing write refuses.
inline FormattedListWords recoverFormattedListWords(llvm::CallInst &call,unsigned formatIndex,unsigned listIndex) {
  using namespace llvm;FormattedListWords out;out.call=&call;out.formatIndex=formatIndex;out.listIndex=listIndex;
  auto refuse=[&](StringRef reason){out.reason=reason.str();return out;};
  if(!call.getCalledFunction() || call.getCallingConv()!=CallingConv::C || call.isMustTailCall() ||
      call.hasOperandBundles() || formatIndex>=call.arg_size() || listIndex>=call.arg_size() || formatIndex==listIndex)
    return refuse("unsupported formatted-list call");
  const auto &layout=call.getModule()->getDataLayout();
  if(!layout.isLittleEndian() || layout.getPointerSizeInBits()!=64)return refuse("not the SysV GP layout");
  auto *list=dyn_cast<AllocaInst>(call.getArgOperand(listIndex)->stripPointerCasts());
  Type *allocated=list?list->getAllocatedType():nullptr;
  if(auto *array=dyn_cast_or_null<ArrayType>(allocated);array && array->getNumElements()==1)allocated=array->getElementType();
  auto *record=dyn_cast_or_null<StructType>(allocated);
  if(!record || record->isPacked() || record->getNumElements()!=4 ||
      !record->getElementType(0)->isIntegerTy(32) || !record->getElementType(1)->isIntegerTy(32) ||
      !record->getElementType(2)->isPointerTy() || !record->getElementType(3)->isPointerTy() ||
      layout.getTypeAllocSize(record)!=24 || !list->isStaticAlloca() || list->isArrayAllocation() || list->getAddressSpace() ||
      record->getElementType(2)->getPointerAddressSpace() || record->getElementType(3)->getPointerAddressSpace())return refuse("missing local SysV list");
  auto stores=[&](AllocaInst *root,std::map<int64_t,StoreInst *> &found) {
    if(!root || !root->isStaticAlloca() || root->isArrayAllocation() || root->getAddressSpace())return false;
    SmallVector<Value *,16> pending{root};SmallPtrSet<Value *,32> seen;
    while(!pending.empty()) {
      Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
      for(User *user:value->users()) {
        if(isa<GetElementPtrInst>(user) || isa<BitCastInst>(user)){pending.push_back(cast<Value>(user));continue;}
        if(auto *intrinsic=dyn_cast<IntrinsicInst>(user);intrinsic &&
            (intrinsic->isLifetimeStartOrEnd() || isa<DbgInfoIntrinsic>(intrinsic)))continue;
        if(user==&call && root==list && call.getArgOperand(listIndex)==value)continue;
        auto *store=dyn_cast<StoreInst>(user);
        if(!store || store->isVolatile() || store->isAtomic() || store->getParent()!=call.getParent() || !store->comesBefore(&call))return false;
        int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(store->getPointerOperand(),offset,layout);
        if(store->getValueOperand()==value) {
          if(root==list || base!=list || (offset!=8 && offset!=16))return false;
        } else if(base!=root || !found.emplace(offset,store).second)return false;
      }
    }
    return true;
  };
  std::map<int64_t,StoreInst *> state;
  if(!stores(list,state) || state.size()!=4 || !state.count(0) || !state.count(4) || !state.count(8) || !state.count(16))return refuse("escaped or competing list writes");
  auto *gp=dyn_cast<ConstantInt>(state[0]->getValueOperand());auto *fp=dyn_cast<ConstantInt>(state[4]->getValueOperand());
  if(!gp || !fp || gp->getBitWidth()!=32 || fp->getBitWidth()!=32 || gp->getValue().ugt(48) || gp->getZExtValue()%8 || !fp->equalsInt(48))return refuse("unknown GP offsets");
  auto *saved=dyn_cast<AllocaInst>(state[16]->getValueOperand()->stripPointerCasts());
  auto *overflow=dyn_cast<AllocaInst>(state[8]->getValueOperand()->stripPointerCasts());
  std::map<int64_t,StoreInst *> registers,tail;
  if(!stores(saved,registers) || !stores(overflow,tail))return refuse("escaped or competing save-area writes");
  unsigned first=gp->getZExtValue()/8;
  if(registers.size()<first || registers.size()>6 || (!tail.empty() && registers.size()!=6))return refuse("incomplete register save area");
  for(unsigned i=0;i<registers.size();++i)if(!registers.count(i*8))return refuse("noncontiguous register save area");
  for(unsigned i=0;i<tail.size();++i)if(!tail.count(i*8))return refuse("noncontiguous overflow save area");
  for(unsigned i=0;i<first;++i) {
    Value *value=registers[i*8]->getValueOperand();bool found=false;
    if(!value->getType()->isIntegerTy(64) && !value->getType()->isPointerTy())return refuse("non-word saved prefix");
    for(unsigned j=0;j<call.arg_size();++j)if(j!=listIndex && value==call.getArgOperand(j)) {
      if(j>9)return refuse("wide fixed-argument prefix");out.savedPrefix+=char('0'+j);found=true;break;
    }
    if(!found)return refuse("saved prefix is not an unchanged fixed argument");
  }
  for(unsigned i=first;i<registers.size();++i)out.words.push_back(registers[i*8]->getValueOperand());
  for(unsigned i=0;i<tail.size();++i)out.words.push_back(tail[i*8]->getValueOperand());
  for(unsigned i=0;i<call.arg_size();++i)if(i!=listIndex) {
    auto *value=call.getArgOperand(i);
    if(value->getType()->isPointerTy()) {
      auto *root=getUnderlyingObject(value);if(root==list || root==saved || root==overflow)return refuse("fixed formal aliases disposable frame");
    }
  }
  auto constantString=[&](Value *value,StringRef &text) {
    int64_t offset=0;auto *global=dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(value,offset,layout));
    auto *data=global && global->hasDefinitiveInitializer()?dyn_cast<ConstantDataArray>(global->getInitializer()):nullptr;
    return global && global->isConstant() && anonymousKernelConstant(*global) && data && data->isCString() && !offset && getConstantStringInfo(value,text);
  };
  StringRef format;if(!constantString(call.getArgOperand(formatIndex),format))return refuse("format is not an anonymous immutable whole C string");
  out.format=format.str();
  for(Value *value:out.words) {
    if(value->getType()->isIntegerTy(64))out.profile+='w';
    else if(value->getType()->isPointerTy() && !value->getType()->getPointerAddressSpace()) {
      StringRef text;if(!constantString(value,text))return refuse("pointer word is not an anonymous immutable C string");out.profile+='s';
    } else return refuse("non-word GP value");
  }
  if(!variadicFormatMatches(format,out.profile))return refuse("format requires another value contract");
  out.list=list;out.saved=saved;out.overflow=overflow;return out;
}
// The reader proved that all these writes initialize only disposable local
// storage, and the old call was its only consumer. Remove that dead transport
// explicitly; do not leave GP-frame stores for the BPF backend to execute.
inline void eraseFormattedListFrame(const FormattedListWords &words) {
  using namespace llvm;SmallVector<Value *,32> pending{words.list,words.saved,words.overflow};
  SmallPtrSet<Value *,32> visited;SmallPtrSet<Instruction *,32> erase;
  while(!pending.empty()) {
    Value *value=pending.pop_back_val();if(!value || !visited.insert(value).second)continue;
    auto *instruction=dyn_cast<Instruction>(value);if(!instruction)return;erase.insert(instruction);
    for(User *user:value->users()) {
      auto *next=dyn_cast<Instruction>(user);if(!next)return;
      if(isa<GetElementPtrInst>(next) || isa<BitCastInst>(next))pending.push_back(next);
      else if(isa<StoreInst>(next))erase.insert(next);
      else if(auto *intrinsic=dyn_cast<IntrinsicInst>(next);intrinsic && (intrinsic->isLifetimeStartOrEnd() || isa<DbgInfoIntrinsic>(intrinsic)))erase.insert(next);
      else return;
    }
  }
  for(Instruction *i:erase)for(User *user:i->users())if(!erase.count(dyn_cast<Instruction>(user)))return;
  for(Instruction *i:erase)i->dropAllReferences();
  for(Instruction *i:erase)i->eraseFromParent();
}
}
