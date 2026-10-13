// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_scalar_arguments.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Operator.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/InlineAsm.h"

namespace ebpfos {
// A private array interface can receive its one selected source record instead
// of the array base. Keep the index calculation at every actual call; ordinary
// global argument checks must still prove the selected object's bounds and
// permissions. No index bound, allocation, non-null fact or trust is inferred.
inline unsigned selectIndexedObjectArguments(llvm::Module &module) {
  using namespace llvm;
  unsigned changed=0;
  SmallVector<StringRef,16> assembly;
  for(Function &function:module) {
    if(function.isMaterializable())return 0; // A closed caller graph needs all bodies.
    for(BasicBlock &block:function)for(Instruction &instruction:block)
      if(auto *call=dyn_cast<CallBase>(&instruction);call && call->isInlineAsm())
        assembly.push_back(cast<InlineAsm>(call->getCalledOperand())->getAsmString());
  }
  for(Function &function:module) {
    auto *scope=function.getSubprogram();
    if(function.isDeclaration() || function.isInterposable() || function.isVarArg() ||
        !scope || !scope->isLocalToUnit() ||
        StringRef(module.getModuleInlineAsm()).contains(function.getName()))continue;
    SmallVector<CallBase *,8> calls;bool closed=true;
    for(Use &use:function.uses()) {
      auto *call=dyn_cast<CallBase>(use.getUser());
      if(!call || !call->isCallee(&use) || call->getCalledFunction()!=&function ||
          call->getFunctionType()!=function.getFunctionType() ||
          call->getCallingConv()!=function.getCallingConv() || call->hasOperandBundles() ||
          call->isMustTailCall() || call->getFunction()==&function) {closed=false;break;}
      calls.push_back(call);
    }
    if(!closed || calls.empty())continue;
    for(Argument &argument:function.args()) {
      if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
          argument.hasByValAttr() || argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
          argument.hasPreallocatedAttr() || argument.hasAttribute(Attribute::Dereferenceable) ||
          argument.hasAttribute(Attribute::DereferenceableOrNull) ||
          function.getAttributes().hasParamAttr(argument.getArgNo(),"ebpfos.indexed.object.view"))continue;
      auto *source=scalarArgumentSource(argument);
      auto strip=[](DIType *type) {
        while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
          if(!derived->getAnnotations().empty())return static_cast<DIType *>(nullptr);
          auto tag=derived->getTag();
          if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
              tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
          type=derived->getBaseType();
        }
        return type;
      };
      auto *pointer=dyn_cast_or_null<DIDerivedType>(strip(source));
      auto *record=pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
          pointer->getSizeInBits()==64 && !pointer->getDWARFAddressSpace() &&
          pointer->getAnnotations().empty() ? dyn_cast_or_null<DICompositeType>(strip(pointer->getBaseType())) : nullptr;
      if(!record || record->getTag()!=dwarf::DW_TAG_structure_type ||
          record->isForwardDecl() || !record->getAnnotations().empty() ||
          !record->getSizeInBits() || record->getSizeInBits()%8)continue;
      if(auto alignment=argument.getParamAlign();alignment &&
          record->getSizeInBits()/8%alignment->value())continue;
      SmallVector<GetElementPtrInst *,8> views;Value *index=nullptr;Type *element=nullptr;
      bool valid=true;
      for(User *user:argument.users()) {
        if(isa<DbgInfoIntrinsic>(user))continue;
        auto *gep=dyn_cast<GetElementPtrInst>(user);
        if(!gep || gep->getPointerOperand()!=&argument || !gep->getNumIndices() ||
            isa<Constant>(gep->getOperand(1)) || !gep->getSourceElementType()->isStructTy()) {valid=false;break;}
        auto size=module.getDataLayout().getTypeAllocSize(gep->getSourceElementType());
        if(size.isScalable() || size.getFixedValue()!=record->getSizeInBits()/8 ||
            (index && index!=gep->getOperand(1)) ||
            (element && element!=gep->getSourceElementType())) {valid=false;break;}
        for(unsigned i=2;i<gep->getNumOperands();++i)
          if(!isa<ConstantInt>(gep->getOperand(i)))valid=false;
        if(!valid)break;
        index=gep->getOperand(1);element=gep->getSourceElementType();views.push_back(gep);
      }
      if(!valid || views.empty() || !index || !index->getType()->isIntegerTy() ||
          !llvm::any_of(views,[&](GetElementPtrInst *view){return view->getParent()==&function.getEntryBlock();}))continue;
      SmallVector<CastInst *,4> casts;Value *input=index;
      while(auto *cast=dyn_cast<CastInst>(input)) {
        if(cast->getParent()!=&function.getEntryBlock() ||
            (!isa<SExtInst>(cast) && !isa<ZExtInst>(cast) && !isa<TruncInst>(cast))) {valid=false;break;}
        casts.push_back(cast);input=cast->getOperand(0);
      }
      auto *count=dyn_cast<Argument>(input);
      if(!valid || !count || count->getParent()!=&function ||
          !count->getType()->isIntegerTy())continue;
      DominatorTree dominance(function);SmallVector<ReturnInst *,8> returns;
      for(BasicBlock &block:function)
        if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator());ret &&
            dominance.isReachableFromEntry(&block))returns.push_back(ret);
      bool required=false;
      for(GetElementPtrInst *view:views) {
        SmallVector<Value *,8> indices(view->indices());
        indices[0]=ConstantInt::get(index->getType(),0);
        int64_t offset=module.getDataLayout().getIndexedOffsetInType(element,indices);
        for(User *user:view->users()) {
          Instruction *access=nullptr;Type *type=nullptr;
          if(auto *load=dyn_cast<LoadInst>(user);load && load->getPointerOperand()==view)
            {access=load;type=load->getType();}
          if(auto *store=dyn_cast<StoreInst>(user);store && store->getPointerOperand()==view)
            {access=store;type=store->getValueOperand()->getType();}
          if(!access || access->getParent()!=&function.getEntryBlock() ||
              !type->isSized() || offset<0)continue;
          auto width=module.getDataLayout().getTypeStoreSize(type);
          uint64_t bytes=record->getSizeInBits()/8;
          if(width.isScalable() || uint64_t(offset)>=bytes ||
              width.getFixedValue()>bytes-uint64_t(offset))continue;
          bool pureEntry=true;
          for(Instruction &earlier:function.getEntryBlock()) {
            if(&earlier==access)break;
            if(!isa<DbgInfoIntrinsic>(earlier) &&
                (earlier.mayHaveSideEffects() || earlier.mayReadOrWriteMemory())) {pureEntry=false;break;}
          }
          required|=pureEntry && !returns.empty() && llvm::all_of(returns,
              [&](ReturnInst *ret){return dominance.dominates(access,ret);});
        }
      }
      if(!required)continue;
      // Hoist only a pure entry computation. Crossing an earlier effect or
      // alternate exit could make a previously unobserved poison address an
      // incoming noundef argument, or change where a fault occurs.
      for(Instruction &instruction:function.getEntryBlock()) {
        if(llvm::is_contained(views,&instruction))break;
        if(isa<DbgInfoIntrinsic>(instruction) || !instruction.mayHaveSideEffects())continue;
        valid=false;break;
      }
      if(!valid)continue;
      if(llvm::any_of(assembly,[&](StringRef text){return text.contains(function.getName());}))continue;
      for(CallBase *call:calls) {
        unsigned i=argument.getArgNo();
        if(call->paramHasAttr(i,Attribute::Dereferenceable) ||
            call->paramHasAttr(i,Attribute::DereferenceableOrNull))valid=false;
        if(auto alignment=call->getParamAlign(i);alignment &&
            record->getSizeInBits()/8%alignment->value())valid=false;
      }
      if(!valid)continue;
      for(CallBase *call:calls) {
        IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
        Value *selected=call->getArgOperand(count->getArgNo());
        for(CastInst *cast:llvm::reverse(casts))
          selected=builder.CreateCast(cast->getOpcode(),selected,cast->getType());
        auto *address=builder.CreateGEP(element,call->getArgOperand(argument.getArgNo()),selected);
        call->setArgOperand(argument.getArgNo(),address);
      }
      for(GetElementPtrInst *view:views)
        view->setOperand(1,ConstantInt::get(index->getType(),0));
      // This is a physical parameter view, not a new memory contract. Keep
      // its source descriptor and all original scalar uses of the index.
      argument.addAttr(Attribute::get(module.getContext(),"ebpfos.indexed.object.view",
          std::to_string(record->getSizeInBits()/8)));
      ++changed;
    }
  }
  return changed;
}
} // namespace ebpfos
