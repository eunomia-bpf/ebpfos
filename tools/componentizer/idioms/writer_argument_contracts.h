// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_source_record_arguments.h"
#include "image_nonnull_arguments.h"
#include "recovered_record_writers.h"
#include "../debug_linkage.h"
#include "llvm/IR/DIBuilder.h"

namespace ebpfos {
// Describe the numeric memory ABI before a transformation hides its source
// stores or decoded instruction footprint. This adds a checked requirement, not an LLVM
// pointer fact, allocation proof or permission to write a pointer field.
inline unsigned describeByteMemoryParameters(llvm::Function &function,
                                            bool includeLocal=false,bool instructionReaders=false,bool recoverRecordViews=false) {
  using namespace llvm;
  auto *scope=function.getSubprogram();
  if(function.isDeclaration() || (!includeLocal && function.hasLocalLinkage()) ||
      !scope || !scope->getType())return 0;
  auto signature=scope->getType()->getTypeArray();
  if(signature.size()!=function.arg_size()+1)return 0;
  struct Requirement {unsigned index;uint64_t extent;bool nonnull;DIType *source;bool byteWriter;bool sourceNonnull;};
  SmallVector<Requirement,4> writers;
  for(Argument &argument:function.args()) {
    // Checked fixed regions and generated writer spans already have their
    // complete byte ABI. A reader footprint must not erase that contract.
    if(instructionReaders && (function.getAttributes().hasParamAttr(
        argument.getArgNo(),"ebpfos.fixed.readonly.extent") ||
        function.getAttributes().hasParamAttr(argument.getArgNo(),"ebpfos.byte.writer.extent")))continue;
    auto *source=scalarArgumentSource(argument,false,instructionReaders,false,instructionReaders);
    auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(source));
    if (!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
        pointer->getDWARFAddressSpace())continue;
    // Readers run before writers too. A pending complete writer span must
    // survive a smaller read footprint, including reader-only preparation.
    uint64_t writerExtent=instructionReaders ? writableByteExtent(argument,source) : 0;
    uint64_t extent=instructionReaders ? instructionReaderByteExtent(argument,source) :
        writableEnclosingRecordExtent(argument,source);
    if(recoverRecordViews)extent=recoveredRecordWriterExtent(argument);
    bool byteWriter=recoverRecordViews && extent;
    if(instructionReaders && extent && writerExtent) {
      extent=std::max(extent,writerExtent);byteWriter=true;
    }
    if(!extent && !instructionReaders && !recoverRecordViews) {
      extent=writableByteExtent(argument,source,includeLocal);
      byteWriter=extent!=0;
    }
    if(instructionReaders) {
      auto existing=function.getAttributes().getParamAttr(argument.getArgNo(),"ebpfos.instruction.reader.extent");
      if(existing.isStringAttribute() && existing.getValueAsString()==std::to_string(extent))continue;
    }
    {
      // Existing object/size/context roles cannot become a byte-array ABI:
      // that could erase typed write authority at callers. Preserve the role
      // for its normal checker; it grants no new stored-value/lifetime fact.
      bool annotated=false;
      auto inspect=[&](DILocalVariable *variable) {
        if(variable->getScope()!=scope || variable->getArg()!=argument.getArgNo()+1 ||
            variable->getAnnotations().empty())return;
        // Ordinary memory qualifiers supply neither a byte extent nor an
        // object role. Keep them while describing the actual scalar reads.
        bool ordinary=instructionReaders;SmallPtrSet<MDString *,2> seen;
        for(const MDOperand &entry:variable->getAnnotations()->operands()) {
          auto *tag=dyn_cast<MDNode>(entry.get());
          auto *kind=tag && tag->getNumOperands()==2 ? dyn_cast<MDString>(tag->getOperand(0)):nullptr;
          auto *value=kind ? dyn_cast<MDString>(tag->getOperand(1)):nullptr;
          ordinary&=kind && value && kind->getString()=="btf_decl_tag" &&
              seen.insert(value).second && (value->getString()=="arg:readonly" ||
              (value->getString()=="arg:nonnull" && checkedNonnullArgument(argument)));
        }
        annotated|=!ordinary;
      };
      for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))
        inspect(variable);
      for(Instruction &instruction:instructions(function)) {
        if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(value->getVariable());
        for(DPValue &value:instruction.getDbgValueRange())inspect(value.getVariable());
      }
      if(annotated)continue;
    }
    if(extent)writers.push_back({argument.getArgNo()+1,extent,
        !instructionReaders || writerExtent || checkedNonnullArgument(argument) ||
            requiresIncomingMemoryObject(argument,extent),source,byteWriter,sourceNonnullArgument(argument)});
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
  DenseMap<unsigned,bool> nonnull;
  for(auto [index,extent,required,source,byteWriter,sourceNonnull]:writers) {
    DIType *storage=debug.createArrayType(extent*8,8,byte,
        debug.getOrCreateArray({debug.getOrCreateSubrange(0,extent)}));
    if(instructionReaders) {
      auto *pointer=cast<DIDerivedType>(mutableStorageType(source));
      SmallVector<unsigned,4> qualifiers;
      for(auto *type=pointer->getBaseType();auto *derived=dyn_cast_or_null<DIDerivedType>(type);) {
        auto tag=derived->getTag();
        if(tag==dwarf::DW_TAG_const_type || tag==dwarf::DW_TAG_volatile_type ||
            tag==dwarf::DW_TAG_restrict_type)qualifiers.push_back(tag);
        type=derived->getBaseType();
      }
      for(unsigned tag:llvm::reverse(qualifiers))storage=debug.createQualifiedType(tag,storage);
    }
    auto *pointer=debug.createPointerType(storage,function.getParent()->getDataLayout().getPointerSizeInBits(0));
    replacements[index]=pointer;physical[index]=pointer;nonnull[index]=required;
  }
  DenseMap<DILocalVariable *,DILocalVariable *> variables;
  auto remap=[&](DILocalVariable *variable) {
    auto type=replacements.find(variable->getArg());
    if(variable->getScope()!=scope || type==replacements.end())return variable;
    auto [found,inserted]=variables.try_emplace(variable,nullptr);
    if(inserted) {
      SmallVector<Metadata *,2> tags;
      if(nonnull[variable->getArg()])tags.push_back(MDTuple::get(context,{
          MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:nonnull")}));
      if(instructionReaders)
        if(auto *annotations=variable->getAnnotations().get())for(const MDOperand &entry:annotations->operands()) {
          auto *tag=cast<MDNode>(entry.get());
          if(cast<MDString>(tag->getOperand(1))->getString()=="arg:readonly")
            tags.push_back(entry.get());
        }
      // Existing scalar KOperation proof prototypes check both read and
      // write access. Keep that complete memory requirement at callers even
      // when the decoded source instruction itself only reads these bytes.
      found->second=DILocalVariable::get(context,scope,variable->getName(),
        variable->getFile(),variable->getLine(),type->second,variable->getArg(),
        variable->getFlags(),variable->getAlignInBits(),MDTuple::get(context,tags));
    }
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
  for(auto [index,extent,required,source,byteWriter,sourceNonnull]:writers) {
    // A generated entry requirement is not an original source non-NULL fact.
    if(required && !sourceNonnull)
      function.getArg(index-1)->addAttr(Attribute::get(context,InferredMemoryContractAttribute));
    if(instructionReaders)
      function.getArg(index-1)->addAttr(Attribute::get(context,"ebpfos.instruction.reader.extent",std::to_string(extent)));
    if(byteWriter)
      // Preserve this required numeric span when outlining hides the stores.
      // The emitted array prototype checks it at every call; the original
      // callee body remains independently verified.
      function.getArg(index-1)->addAttr(Attribute::get(context,"ebpfos.byte.writer.extent",std::to_string(extent)));
  }
  return writers.size();
}
inline unsigned describeByteWriterParameters(llvm::Function &function,bool includeLocal=false) {
  return describeByteMemoryParameters(function,includeLocal);
}
inline unsigned describeRecoveredRecordWriterParameters(llvm::Function &function) {
  return describeByteMemoryParameters(function,false,false,true);
}
inline unsigned describeInstructionReaderParameters(llvm::Function &function) {
  return describeByteMemoryParameters(function,false,true);
}
} // namespace ebpfos
