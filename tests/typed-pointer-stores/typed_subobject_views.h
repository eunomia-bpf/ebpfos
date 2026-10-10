// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Diagnostic physical arguments for source-selected zero-offset subobjects.
// The caller passes the same address; stock BTF global-call checks validate it.
// This grants no cast, storage, read trust waiver or function-specific exception.
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/ADT/SmallPtrSet.h"
struct SourceSubobjectViews {
  llvm::Function *function;
  size_t originalArguments;
  llvm::SmallVector<unsigned,4> origins;
};
inline SourceSubobjectViews sourceSubobjectViews(llvm::Function &old) {
  using namespace llvm;
  SourceSubobjectViews result{&old,old.arg_size(),{}};
  auto *sp=old.getSubprogram();if(!sp || !old.use_empty())return result;
  auto &module=*old.getParent();const auto &layout=module.getDataLayout();
  struct View { unsigned argument; StructType *ir; DICompositeType *debug; };
  SmallVector<View,4> views;
  for(auto &inst:instructions(old)) {
    auto *gep=dyn_cast<GetElementPtrInst>(&inst);if(!gep)continue;
    auto *root=dyn_cast<Argument>(gep->getPointerOperand());
    auto *record=dyn_cast<StructType>(gep->getSourceElementType());
    auto *zero=dyn_cast<ConstantInt>(gep->getOperand(1));
    if(!root || !record || !record->hasName() || !zero || !zero->isZero())continue;
    DIType *parent=nullptr;
    for(auto *n:sp->getRetainedNodes())if(auto *v=dyn_cast<DILocalVariable>(n))
      if(v->getArg()==root->getArgNo()+1)parent=v->getType();
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(parent))parent=derived->getBaseType();
    auto *parentRecord=dyn_cast_or_null<DICompositeType>(parent);if(!parentRecord)continue;
    StringRef wanted=record->getName();wanted.consume_front("struct.");
    if(parentRecord->getName()==wanted)continue;
    SmallVector<DIType *,8> todo{parentRecord};SmallPtrSet<DIType *,16> seen;
    DICompositeType *child=nullptr;
    while(!todo.empty()) {
      DIType *type=todo.pop_back_val();if(!type || !seen.insert(type).second)continue;
      auto *composite=dyn_cast<DICompositeType>(type);if(!composite)continue;
      if(composite->getTag()!=dwarf::DW_TAG_structure_type && composite->getTag()!=dwarf::DW_TAG_union_type)continue;
      if(composite!=parentRecord && composite->getName()==wanted &&
         composite->getSizeInBits()==layout.getTypeAllocSize(record).getFixedValue()*8){child=composite;break;}
      for(auto *element:composite->getElements())if(auto *member=dyn_cast<DIDerivedType>(element))
        if(member->getTag()==dwarf::DW_TAG_member && !member->getOffsetInBits() && !member->isBitField())
          todo.push_back(member->getBaseType());
    }
    if(!child)continue;
    bool found=false;for(auto &view:views)if(view.argument==root->getArgNo() && view.ir==record)found=true;
    if(!found)views.push_back({root->getArgNo(),record,child});
  }
  if(views.empty() || old.arg_size()+views.size()>5)return result;
  SmallVector<Type *,8> params(old.getFunctionType()->params());
  for(auto &v:views)params.push_back(old.getArg(v.argument)->getType());
  auto *next=Function::Create(FunctionType::get(old.getReturnType(),params,false),old.getLinkage(),"",module);
  next->copyAttributesFrom(&old);next->takeName(&old);
  next->setCallingConv(old.getCallingConv());
  ValueToValueMapTy map;unsigned i=0;for(auto &arg:old.args())map[&arg]=next->getArg(i++);
  SmallVector<ReturnInst *,8> returns;
  CloneFunctionInto(next,&old,map,CloneFunctionChangeType::LocalChangesOnly,returns);
  auto *newsp=next->getSubprogram();DIBuilder di(module);
  SmallVector<Metadata *,8> debugParams;
  for(auto *type:newsp->getType()->getTypeArray())debugParams.push_back(type);
  SmallVector<Metadata *,16> retained;for(auto *n:newsp->getRetainedNodes())retained.push_back(n);
  for(unsigned index=0;index<views.size();index++) {
    auto &view=views[index];auto *arg=next->getArg(result.originalArguments+index);
    auto *pointer=di.createPointerType(view.debug,layout.getPointerSizeInBits(0));
    debugParams.push_back(pointer);
    auto *variable=di.createParameterVariable(newsp,"source_subobject",arg->getArgNo()+1,
        newsp->getFile(),newsp->getLine(),pointer,false);
    retained.push_back(variable);
    di.insertDbgValueIntrinsic(arg,variable,di.createExpression(),
        DILocation::get(module.getContext(),newsp->getLine(),0,newsp),next->getEntryBlock().getFirstNonPHI());
    result.origins.push_back(view.argument);
    auto *root=next->getArg(view.argument);
    for(auto &inst:instructions(*next)) {
      if(auto *gep=dyn_cast<GetElementPtrInst>(&inst)) {
        if(gep->getPointerOperand()==root && gep->getSourceElementType()==view.ir)gep->setOperand(0,arg);
      }else if(auto *load=dyn_cast<LoadInst>(&inst)) {
        if(load->getPointerOperand()==root && load->getType()->isPointerTy())load->setOperand(0,arg);
      }else if(auto *store=dyn_cast<StoreInst>(&inst)) {
        if(store->getPointerOperand()==root && store->getValueOperand()->getType()->isPointerTy())store->setOperand(1,arg);
      }
    }
  }
  newsp->replaceType(di.createSubroutineType(di.getOrCreateTypeArray(debugParams)));
  newsp->replaceRetainedNodes(MDTuple::get(module.getContext(),retained));di.finalize();
  old.eraseFromParent();result.function=next;return result;
}
