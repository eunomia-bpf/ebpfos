// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../idioms/image_nonnull_arguments.h"
#include "../idioms/writable_source_record_arguments.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/Support/raw_ostream.h"

namespace component_link {
// A closed scalar-field writer needs its complete source byte extent, rather
// than nominal identity for unrelated pointer members. Complete NULL stores
// may clear unowned pointer representations without granting pointee access.
// Recheck every access; no retained extent substitutes for this use proof.
// Explicit source profiles stay intact. Real typed callers use the existing
// memory writer inliner, retaining field, stored-value and lifetime checks.
inline unsigned lowerScalarObjectWriters(llvm::Module &module) {
  using namespace llvm;
  unsigned count=0;
  for(Function &function:module) {
    auto *scope=function.getSubprogram();
    if(function.isDeclaration() || !scope || !scope->getType())continue;
    auto signature=scope->getType()->getTypeArray();
    if(signature.size()!=function.arg_size()+1)continue;
    DenseMap<DILocalVariable *,DILocalVariable *> replacements;
    SmallVector<Metadata *,8> retained;
    // An inferred required object has the same scalar-storage proof as an
    // inferred optional object. Explicit source roles remain untouched.
    for(DINode *node:scope->getRetainedNodes()) {
      auto *variable=dyn_cast<DILocalVariable>(node);
      unsigned index=variable ? variable->getArg():0;
      if(!index || index>function.arg_size() || variable->getScope()!=scope ||
          variable->getType()!=signature[index]) {retained.push_back(node);continue;}
      bool plain=variable->getAnnotations().empty();
      bool inferred=function.getAttributes().hasParamAttr(index-1,"ebpfos.typed.object") &&
          (variable->getAnnotations().size()==1 || variable->getAnnotations().size()==2);
      if(!plain && !inferred) {retained.push_back(node);continue;}
      Metadata *trusted=nullptr;bool nullable=false,ordinary=true;
      if(!plain)for(Metadata *annotation:variable->getAnnotations()->operands()) {
        auto *pair=dyn_cast<MDTuple>(annotation);
        auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast<MDString>(pair->getOperand(0)):nullptr;
        auto *value=kind ? dyn_cast<MDString>(pair->getOperand(1)):nullptr;
        if(!kind || !value || kind->getString()!="btf_decl_tag") {ordinary=false;break;}
        if(value->getString()=="arg:trusted")trusted=annotation;
        else if(value->getString()=="arg:nullable")nullable=true;
        else ordinary=false;
      }
      // Resolve the same complete source layout as the access proof. A
      // typedef is transparent; pointee qualifiers, tags and partial layouts
      // remain excluded by that shared resolver and the subsequent use walk.
      auto *record=ebpfos::writableSourceRecordType(*function.getArg(index-1),
          dyn_cast_or_null<DIType>(signature[index]));
      if(!ordinary || (!plain && (!trusted || (variable->getAnnotations().size()==2 && !nullable))) || !record || record->isForwardDecl() ||
          record->getTag()!=dwarf::DW_TAG_structure_type || !record->getSizeInBits() ||
          record->getSizeInBits()%8 ||
          !ebpfos::writableSourceRecordArgument(*function.getArg(index-1),dyn_cast<DIType>(signature[index]),true,{},true,true)) {
        retained.push_back(node);continue;
      }
      auto *argument=function.getArg(index-1);
      auto retainedRequirement=function.getAttributes().getParamAttr(index-1,ebpfos::RequiredMemoryAttribute);
      bool required=ebpfos::requiresIncomingMemoryObject(*argument,record->getSizeInBits()/8) ||
          (retainedRequirement.isStringAttribute() && retainedRequirement.getValueAsString()==
              std::to_string(record->getSizeInBits()/8));
      if(!required) {retained.push_back(node);continue;}
      SmallVector<Metadata *,1> annotations;
      if(required)annotations.push_back(MDTuple::get(module.getContext(),{
          MDString::get(module.getContext(),"btf_decl_tag"),MDString::get(module.getContext(),"arg:nonnull")}));
      auto *next=DILocalVariable::get(module.getContext(),scope,variable->getName(),
          variable->getFile(),variable->getLine(),variable->getType(),index,
          variable->getFlags(),variable->getAlignInBits(),MDTuple::get(module.getContext(),annotations));
      retained.push_back(next);replacements[variable]=next;++count;
      function.removeParamAttr(index-1,"ebpfos.typed.object");
      argument->addAttr(Attribute::get(module.getContext(),"ebpfos.record.writer.extent",
          std::to_string(record->getSizeInBits()/8)));
      llvm::errs()<<"scalar_object_writer "<<function.getName()<<" argument="<<index-1
          <<" extent="<<record->getSizeInBits()/8<<" required="<<required<<'\n';
    }
    if(replacements.empty())continue;
    scope->replaceRetainedNodes(MDTuple::get(module.getContext(),retained));
    for(Instruction &instruction:instructions(function)) {
      if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))
        if(auto *next=replacements.lookup(debug->getVariable()))debug->setVariable(next);
      for(DPValue &debug:instruction.getDbgValueRange())
        if(auto *next=replacements.lookup(debug.getVariable()))debug.setVariable(next);
    }
  }
  return count;
}
} // namespace component_link
