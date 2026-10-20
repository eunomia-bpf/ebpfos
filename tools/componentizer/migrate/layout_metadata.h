// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../component_link/unit_types.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/Module.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <functional>
#include <map>

namespace layout_metadata {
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
