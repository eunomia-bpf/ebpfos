// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../component_link/unit_types.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Operator.h"
#include "llvm/ADT/MapVector.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <functional>
#include <map>

namespace layout_metadata {
// Anonymous C aggregates still occupy one physical field. Identify that field
// by its promoted source members, rather than collapsing every empty spelling
// into one map entry or tying its identity to a byte offset that can move.
inline std::string memberName(const llvm::DIDerivedType *member) {
 if(!member->getName().empty())return member->getName().str();
 llvm::DIType *type=member->getBaseType();
 while(auto *alias=llvm::dyn_cast_or_null<llvm::DIDerivedType>(type)) {
  auto tag=alias->getTag();
  if(tag!=llvm::dwarf::DW_TAG_typedef && tag!=llvm::dwarf::DW_TAG_const_type &&
     tag!=llvm::dwarf::DW_TAG_volatile_type && tag!=llvm::dwarf::DW_TAG_restrict_type)break;
  type=alias->getBaseType();
 }
 std::string name="$anonymous";
 if(auto *record=llvm::dyn_cast_or_null<llvm::DICompositeType>(type)) {
  name+="."+std::to_string(record->getTag())+"{";
  for(auto *node:record->getElements())if(auto *field=llvm::dyn_cast<llvm::DIDerivedType>(node))
   if(field->getTag()==llvm::dwarf::DW_TAG_member) {
    auto part=memberName(field);
    name+=std::to_string(part.size())+":"+part;
   }
  name+="}";
 }
 return name;
}
// Decompose source GEPs once. Dynamic whole-record strides evolve with the
// allocation layout; indices within a retained field keep their byte stride.
struct RecordAddress {
 llvm::Value *base;
 llvm::APInt constant;
 llvm::MapVector<llvm::Value *,llvm::APInt> variables;
 RecordAddress(llvm::Value *pointer,const llvm::DataLayout &layout):base(pointer),constant(64,0) {
  while(auto *gep=llvm::dyn_cast<llvm::GEPOperator>(base)) {
   llvm::MapVector<llvm::Value *,llvm::APInt> terms;llvm::APInt offset(64,0);
   gep->collectOffset(layout,64,terms,offset);constant+=offset;
   for(auto &[index,coefficient]:terms) {
    auto found=variables.find(index);
    if(found==variables.end())variables.insert({index,coefficient});else found->second+=coefficient;
   }
   base=gep->getPointerOperand();
  }
 }
 int64_t within(int64_t bytes) const {auto offset=constant.getSExtValue();return (offset%bytes+bytes)%bytes;}
 llvm::Value *lower(llvm::IRBuilder<> &builder,int64_t field,int64_t oldBytes,int64_t newBytes) const {
  int64_t element=(constant.getSExtValue()-within(oldBytes))/oldBytes;
  llvm::Value *offset=builder.getInt64(element*newBytes+field);
  for(auto &[index,coefficient]:variables) {
   int64_t stride=coefficient.getSExtValue();if(stride%oldBytes==0)stride=stride/oldBytes*newBytes;
   auto *value=builder.CreateSExtOrTrunc(index,builder.getInt64Ty());
   offset=builder.CreateAdd(offset,builder.CreateMul(value,builder.getInt64(stride)));
  }
  return builder.CreateGEP(builder.getInt8Ty(),base,offset,"layout.field");
 }
};
// Unit extraction preserves a distinct copy of the original source signature.
// Evolving the instruction debug scope alone leaves that callable contract at
// the old layout. Reconcile only complete, structurally identical source types;
// qualifiers, annotations and different layouts remain distinct contracts.
inline void sourceCopies(llvm::Module &module,llvm::ValueToValueMapTy &mapped,
 const std::map<llvm::DIType *,llvm::DIType *> &types) {
 llvm::SmallPtrSet<llvm::Metadata *,32> visited;
 std::function<void(llvm::Metadata *)> visit=[&](llvm::Metadata *metadata){
  if(!metadata || !visited.insert(metadata).second)return;
  if(auto *record=llvm::dyn_cast<llvm::DICompositeType>(metadata))
   for(auto &[before,after]:types)if(auto *old=llvm::dyn_cast<llvm::DICompositeType>(before)) {
    if(record->getName()!=old->getName() || !record->getSizeInBits() || record->isForwardDecl())continue;
    std::set<std::pair<llvm::DIType *,llvm::DIType *>> seen;
    if(component_link::sameSourceType(old,record,seen,true,true))mapped.MD()[record].reset(after);
   }
  if(auto *node=llvm::dyn_cast<llvm::MDNode>(metadata))for(auto &operand:node->operands())visit(operand.get());
 };
 for(auto &function:module)if(auto *signature=function.getMetadata("ebpfos.source.value-abi"))visit(signature);
}
inline void function(llvm::Function &function,llvm::ValueToValueMapTy &mapped,
 llvm::RemapFlags flags) {
 llvm::SmallVector<std::pair<unsigned,llvm::MDNode *>,8> metadata;
 function.getAllMetadata(metadata);
 for(auto &[kind,node]:metadata)
  function.setMetadata(kind,llvm::cast<llvm::MDNode>(llvm::MapMetadata(node,mapped,flags)));
}
} // namespace layout_metadata
