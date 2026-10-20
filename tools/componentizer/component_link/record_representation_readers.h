// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../idioms/record_representation_transfers.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/Support/raw_ostream.h"

namespace component_link {
// Whole-record representation copies need the original byte extent, not
// nominal field access. Recover only compiler-inferred roles and recheck the
// actual copy graph; ownership, qualifiers and explicit profiles stay intact.
static inline unsigned lowerRecordRepresentationReaders(llvm::Module &module) {
  using namespace llvm;
  unsigned count=0;
  for(Function &function:module) {
    auto *scope=function.getSubprogram();
    if(function.isDeclaration() || !scope || !scope->getType())continue;
    auto signature=scope->getType()->getTypeArray();
    if(signature.size()!=function.arg_size()+1)continue;
    DenseMap<DILocalVariable *,DILocalVariable *> replacements;
    SmallVector<Metadata *,8> retained;
    for(DINode *node:scope->getRetainedNodes()) {
      auto *variable=dyn_cast<DILocalVariable>(node);
      unsigned index=variable ? variable->getArg():0;
      if(!index || index>function.arg_size() || variable->getScope()!=scope ||
          variable->getType()!=signature[index]) {retained.push_back(node);continue;}
      auto *argument=function.getArg(index-1);
      bool plain=variable->getAnnotations().empty();
      bool inferred=function.getAttributes().hasParamAttr(index-1,"ebpfos.typed.object");
      bool trusted=false,nullable=false,untrusted=false,nonnull=false,ordinary=true;
      if(!plain)for(Metadata *annotation:variable->getAnnotations()->operands()) {
        auto *pair=dyn_cast<MDTuple>(annotation);
        auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast<MDString>(pair->getOperand(0)):nullptr;
        auto *value=kind ? dyn_cast<MDString>(pair->getOperand(1)):nullptr;
        if(!kind || !value || kind->getString()!="btf_decl_tag") {ordinary=false;break;}
        if(value->getString()=="arg:trusted")trusted=true;
        else if(value->getString()=="arg:nullable")nullable=true;
        else if(value->getString()=="arg:untrusted")untrusted=true;
        else if(value->getString()=="arg:nonnull")nonnull=true;
        else ordinary=false;
      }
      bool inferredRole=inferred && ordinary &&
          ((trusted && nullable && !untrusted && variable->getAnnotations().size()==2) ||
           (untrusted && !trusted && !nullable && variable->getAnnotations().size()==1 &&
            function.getAttributes().hasParamAttr(index-1,"ebpfos.inferred.read.object")));
      bool memoryProfile=plain || (ordinary && nonnull && variable->getAnnotations().size()==1);
      bool required=false;
      if((!memoryProfile && !inferredRole) ||
          !ebpfos::recordRepresentationReader(*argument,&required,false)) {retained.push_back(node);continue;}
      auto *record=ebpfos::representationRecord(argument,true);
      std::string extent=std::to_string(record->getSizeInBits()/8);
      auto previous=function.getAttributes().getParamAttr(index-1,"ebpfos.record.representation.reader.extent");
      bool changed=!previous.isStringAttribute() || previous.getValueAsString()!=extent;
      if(changed)argument->addAttr(Attribute::get(module.getContext(),"ebpfos.record.representation.reader.extent",extent));
      bool hadRequired=function.getAttributes().hasParamAttr(index-1,"ebpfos.record.representation.reader.required");
      if(required!=hadRequired) {
        changed=true;
        if(required)argument->addAttr(Attribute::get(module.getContext(),"ebpfos.record.representation.reader.required"));
        else function.removeParamAttr(index-1,"ebpfos.record.representation.reader.required");
      }
      bool rewrite=inferredRole || (plain && required) || (plain && inferred);
      if(!rewrite) {retained.push_back(node);count+=changed;continue;}
      SmallVector<Metadata *,1> annotations;
      if(required)annotations.push_back(MDTuple::get(module.getContext(),{
          MDString::get(module.getContext(),"btf_decl_tag"),MDString::get(module.getContext(),"arg:nonnull")}));
      auto *next=DILocalVariable::get(module.getContext(),scope,variable->getName(),
          variable->getFile(),variable->getLine(),variable->getType(),index,
          variable->getFlags(),variable->getAlignInBits(),MDTuple::get(module.getContext(),annotations));
      retained.push_back(next);replacements[variable]=next;
      function.removeParamAttr(index-1,"ebpfos.typed.object");
      function.removeParamAttr(index-1,"ebpfos.inferred.read.object");
      ++count;
      errs()<<"record_representation_reader "<<function.getName()<<" argument="<<index-1
          <<" required="<<required<<'\n';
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
