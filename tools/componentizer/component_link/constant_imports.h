// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "unit_types.h"
#include "../abi/native_constant_formals.h"
#include "llvm/IR/Constants.h"

namespace component_link::compiled_import {
// A C export can retain an optimized source interface with constant formals
// removed. Require the same complete original signature AND the same mapping
// of every original formal to a physical argument or scalar/null constant.
// DW_CC_nocall describes the private implementation, not the public C export.
inline llvm::MDNode *constantSourceCImport(llvm::Function &caller,
                                         const llvm::Function &provider) {
 using namespace llvm;
 auto signature=[](const Function &function) {
  auto *record=function.getMetadata("ebpfos.source.value-abi");
  return record && record->getNumOperands()==1?
   dyn_cast_or_null<DISubroutineType>(record->getOperand(0)):nullptr;
 };
 auto *a=signature(caller),*b=signature(provider);
 if(!a || !b || (a->getCC()!=0 && a->getCC()!=dwarf::DW_CC_nocall) || b->getCC()!=0 ||
    caller.arg_size()!=provider.arg_size() ||
    a->getTypeArray().size()<=caller.arg_size()+1 ||
    a->getTypeArray().size()!=b->getTypeArray().size())return nullptr;
 auto cType=[](DISubroutineType *type) {
  return type->getCC()==dwarf::DW_CC_nocall?
   DISubroutineType::get(type->getContext(),type->getFlags(),0,type->getTypeArray()):type;
 };
 auto same=[&](DIType *left,DIType *right) {
  std::set<std::pair<DIType *,DIType *>> seen;
  return sameSourceType(left,right,seen,
   zeroBasedSourceArrays(caller) && zeroBasedSourceArrays(provider));
 };
 if(!same(cType(a),b))return nullptr;
 auto projection=[&](const Function &function,DISubroutineType *logical)->MDNode * {
  auto *record=function.getMetadata("ebpfos.native.constant-formals");
  auto *original=record && record->getNumOperands()==2?
   dyn_cast_or_null<DISubroutineType>(record->getOperand(0)):nullptr;
  auto *bindings=record && record->getNumOperands()==2?
   dyn_cast_or_null<MDNode>(record->getOperand(1)):nullptr;
  if(!original || (original->getCC()!=0 && original->getCC()!=dwarf::DW_CC_nocall) ||
     !bindings || bindings->getNumOperands()+1!=logical->getTypeArray().size() ||
     !same(cType(original),cType(logical)))return nullptr;
  SmallVector<bool,8> used(function.arg_size(),false);
  for(unsigned i=0;i<bindings->getNumOperands();++i) {
   auto *row=dyn_cast_or_null<MDNode>(bindings->getOperand(i));
   auto *kind=row && row->getNumOperands()==2?
    mdconst::dyn_extract<ConstantInt>(row->getOperand(0)):nullptr;
   if(!kind || (!kind->isZero() && !kind->isOne()))return nullptr;
   Type *physical=nullptr;
   if(kind->isZero()) {
    auto *index=mdconst::dyn_extract<ConstantInt>(row->getOperand(1));
    if(!index || index->getValue().getActiveBits()>32 ||
       index->getZExtValue()>=used.size() || used[index->getZExtValue()])return nullptr;
    used[index->getZExtValue()]=true;physical=function.getArg(index->getZExtValue())->getType();
   } else {
    auto *value=dyn_cast_or_null<ValueAsMetadata>(row->getOperand(1));
    auto *constant=value?dyn_cast<Constant>(value->getValue()):nullptr;
    if(!constant || (!isa<ConstantInt>(constant) && !isa<ConstantPointerNull>(constant)))return nullptr;
    physical=constant->getType();
   }
   if(!ebpfos::nativeFormalType(dyn_cast_or_null<DIType>(logical->getTypeArray()[i+1]),physical))return nullptr;
  }
  return llvm::all_of(used,[](bool value){return value;})?bindings:nullptr;
 };
 auto *left=projection(caller,a),*right=projection(provider,b);
 if(!left || !right || left->getNumOperands()!=right->getNumOperands())return nullptr;
 for(unsigned i=0;i<left->getNumOperands();++i) {
  auto *x=cast<MDNode>(left->getOperand(i)),*y=cast<MDNode>(right->getOperand(i));
  // Constants and integer indices are uniqued in this shared LLVM context.
  if(x->getOperand(0)!=y->getOperand(0) || x->getOperand(1)!=y->getOperand(1))return nullptr;
 }
 return MDNode::get(caller.getContext(),cType(a));
}
} // namespace component_link::compiled_import
