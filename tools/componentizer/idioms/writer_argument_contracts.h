// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_source_record_arguments.h"
#include "../debug_linkage.h"
#include "llvm/IR/DIBuilder.h"

namespace ebpfos {
// Describe the existing numeric writer ABI before a transformation hides its
// source stores. This adds a checked incoming object requirement, not an LLVM
// pointer fact, allocation proof or permission to write a pointer field.
inline unsigned describeByteWriterParameters(llvm::Function &function,
                                            bool includeLocal=false) {
  using namespace llvm;
  auto *scope=function.getSubprogram();
  if(function.isDeclaration() || (!includeLocal && function.hasLocalLinkage()) ||
      !scope || !scope->getType())return 0;
  auto signature=scope->getType()->getTypeArray();
  if(signature.size()!=function.arg_size()+1)return 0;
  SmallVector<std::pair<unsigned,uint64_t>,4> writers;
  for(Argument &argument:function.args()) {
    auto *source=scalarArgumentSource(argument);
    auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(source));
    if (!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
        pointer->getDWARFAddressSpace())continue;
    uint64_t extent=writableEnclosingRecordExtent(argument,source);
    if(!extent)extent=writableByteExtent(argument,source,includeLocal);
    if(extent)writers.push_back({argument.getArgNo()+1,extent});
  }
  if(writers.empty())return 0;
  auto &context=function.getContext();
  if(!function.getMetadata("ebpfos.source.value-abi"))
    function.setMetadata("ebpfos.source.value-abi",MDNode::get(context,{scope->getType()}));
  auto *revised=MDNode::replaceWithDistinct(scope->clone());
  rebaseDebugSubprogram(function,revised);scope=revised;
  DIBuilder debug(*function.getParent(),true);
  SmallVector<Metadata *,8> physical;
  for(Metadata *type:signature)physical.push_back(type);
  auto *byte=debug.createBasicType("unsigned char",8,dwarf::DW_ATE_unsigned_char);
  DenseMap<unsigned,DIType *> replacements;
  for(auto [index,extent]:writers) {
    auto *storage=debug.createArrayType(extent*8,8,byte,
        debug.getOrCreateArray({debug.getOrCreateSubrange(0,extent)}));
    auto *pointer=debug.createPointerType(storage,function.getParent()->getDataLayout().getPointerSizeInBits(0));
    replacements[index]=pointer;physical[index]=pointer;
  }
  DenseMap<DILocalVariable *,DILocalVariable *> variables;
  auto remap=[&](DILocalVariable *variable) {
    auto type=replacements.find(variable->getArg());
    if(variable->getScope()!=scope || type==replacements.end())return variable;
    auto [found,inserted]=variables.try_emplace(variable,nullptr);
    if(inserted)found->second=DILocalVariable::get(context,scope,variable->getName(),
        variable->getFile(),variable->getLine(),type->second,variable->getArg(),
        variable->getFlags(),variable->getAlignInBits(),MDTuple::get(context,{
            MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:nonnull")})}));
    return found->second;
  };
  SmallVector<Metadata *,8> retained;
  for(DINode *node:scope->getRetainedNodes())
    retained.push_back(isa<DILocalVariable>(node) ? remap(cast<DILocalVariable>(node)) : node);
  for(Instruction &instruction:instructions(function)) {
    if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(remap(value->getVariable()));
    for(DPValue &value:instruction.getDbgValueRange())value.setVariable(remap(value.getVariable()));
  }
  scope->replaceType(DISubroutineType::get(context,scope->getType()->getFlags(),
      scope->getType()->getCC(),debug.getOrCreateTypeArray(physical).get()));
  scope->replaceRetainedNodes(debug.getOrCreateArray(retained));debug.finalize();
  return writers.size();
}
} // namespace ebpfos
