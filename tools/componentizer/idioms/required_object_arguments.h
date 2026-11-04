// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "image_nonnull_arguments.h"
#include "writable_source_record_arguments.h"

namespace ebpfos {
// Decoding and lowering can expose a mandatory source access after an
// inferred optional object contract was first emitted. Strengthen only that
// compiler-owned contract. The existing global call checker must establish
// the actual non-NULL object; this grants no pointer or lifetime fact.
inline unsigned requireInferredObjectArguments(llvm::Function &function) {
  using namespace llvm;
  auto *scope=function.getSubprogram();
  if(function.isDeclaration() || function.hasLocalLinkage() || !scope ||
      !scope->getType() || scope->getType()->getTypeArray().size()!=function.arg_size()+1)return 0;
  auto signature=scope->getType()->getTypeArray();
  DenseMap<DILocalVariable *,DILocalVariable *> replacements;
  unsigned changed=0;
  for(Argument &argument:function.args()) {
    if(!function.getAttributes().hasParamAttr(argument.getArgNo(),"ebpfos.typed.object"))continue;
    auto *source=dyn_cast_or_null<DIType>(signature[argument.getArgNo()+1]);
    auto *record=writableSourceRecordType(argument,source);
    auto retained=function.getAttributes().getParamAttr(argument.getArgNo(),RequiredMemoryAttribute);
    if(!record || !(requiresIncomingMemoryObject(argument,record->getSizeInBits()/8) ||
        (retained.isStringAttribute() && retained.getValueAsString()==
            std::to_string(record->getSizeInBits()/8))))continue;
    SmallPtrSet<DILocalVariable *,8> variables;
    bool valid=true;
    auto inspect=[&](DILocalVariable *variable) {
      if(variable->getScope()!=scope || variable->getArg()!=argument.getArgNo()+1)return;
      bool trusted=false,nullable=false;
      if(variable->getType()!=source || variable->getAnnotations().size()!=2) {valid=false;return;}
      for(Metadata *metadata:variable->getAnnotations()->operands()) {
        auto *tuple=dyn_cast<MDTuple>(metadata);
        auto *kind=tuple && tuple->getNumOperands()==2 ? dyn_cast<MDString>(tuple->getOperand(0)):nullptr;
        auto *value=kind ? dyn_cast<MDString>(tuple->getOperand(1)):nullptr;
        if(!kind || !value || kind->getString()!="btf_decl_tag") {valid=false;return;}
        if(value->getString()=="arg:trusted")trusted=true;
        else if(value->getString()=="arg:nullable")nullable=true;
        else valid=false;
      }
      valid&=trusted && nullable;variables.insert(variable);
    };
    for(DINode *node:scope->getRetainedNodes())
      if(auto *variable=dyn_cast<DILocalVariable>(node))inspect(variable);
    for(Instruction &instruction:instructions(function)) {
      if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(value->getVariable());
      for(DPValue &value:instruction.getDbgValueRange())inspect(value.getVariable());
    }
    if(!valid || variables.empty())continue;
    auto &context=function.getContext();
    auto *tags=MDTuple::get(context,{MDTuple::get(context,{
        MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:trusted")})});
    for(DILocalVariable *variable:variables)
      replacements[variable]=DILocalVariable::get(context,scope,variable->getName(),
          variable->getFile(),variable->getLine(),source,variable->getArg(),
          variable->getFlags(),variable->getAlignInBits(),tags);
    ++changed;
    errs()<<"REQUIRED_OBJECT_ARGUMENT "<<function.getName()<<" argument="<<argument.getArgNo()<<'\n';
  }
  if(replacements.empty())return 0;
  auto replace=[&](DILocalVariable *variable) {
    auto found=replacements.find(variable);return found==replacements.end()?variable:found->second;
  };
  SmallVector<Metadata *,8> retained;
  for(DINode *node:scope->getRetainedNodes())
    retained.push_back(isa<DILocalVariable>(node)?replace(cast<DILocalVariable>(node)):node);
  scope->replaceRetainedNodes(MDTuple::get(function.getContext(),retained));
  for(Instruction &instruction:instructions(function)) {
    if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(replace(value->getVariable()));
    for(DPValue &value:instruction.getDbgValueRange())value.setVariable(replace(value.getVariable()));
  }
  return changed;
}
} // namespace ebpfos
