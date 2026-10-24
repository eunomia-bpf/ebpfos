// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../idioms/image_integer_contracts.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/TargetParser/Triple.h"

namespace component_link {
// Keep whole-image scalar facts for optimization, without requiring a BTF
// range extension at the compiled entry. Removing an inferred precondition
// makes the ordinary verifier check every scalar input. It changes neither
// instructions nor pointer contracts, and supplies no narrower initial state.
inline unsigned omitInferredScalarEntryBounds(llvm::Module &module) {
  using namespace llvm;
  if(!Triple(module.getTargetTriple()).isBPF())return 0;
  unsigned count=0;
  for(Function &function:module) {
    auto *scope=function.getSubprogram();
    if(function.isDeclaration() || function.getSection()==".ksyms" || !scope || !scope->getType())continue;
    auto signature=scope->getType()->getTypeArray();
    if(signature.size()!=function.arg_size()+1)continue;
    DenseMap<DILocalVariable *,DILocalVariable *> replacements;
    SmallPtrSet<DILocalVariable *,16> variables;
    auto collect=[&](DILocalVariable *variable){if(variable && variable->getScope()==scope)variables.insert(variable);};
    for(DINode *node:scope->getRetainedNodes())collect(dyn_cast<DILocalVariable>(node));
    for(Instruction &instruction:instructions(function)) {
      if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))collect(debug->getVariable());
      for(DPValue &debug:instruction.getDbgValueRange())collect(debug.getVariable());
    }
    for(auto *variable:variables) {
      unsigned index=variable->getArg();
      if(!index || index>function.arg_size() || variable->getScope()!=scope ||
          variable->getType()!=signature[index])continue;
      auto *argument=function.getArg(index-1);
      auto fact=function.getAttributes().getParamAttr(index-1,ebpfos::ClosedImageIntegerAttribute);
      if(!fact.isStringAttribute() || !argument->getType()->isIntegerTy())continue;
      auto pieces=fact.getValueAsString().split(':');unsigned width;uint32_t maximum;
      if(pieces.first.getAsInteger(10,width) || pieces.second.getAsInteger(10,maximum) ||
          (width!=32 && width!=64) || !argument->getType()->isIntegerTy(width))continue;
      SmallVector<Metadata *,4> annotations;bool removed=false;
      auto expected="arg:max:"+std::to_string(maximum);
      if(auto *tags=variable->getAnnotations().get())for(const MDOperand &operand:tags->operands()) {
        Metadata *annotation=operand.get();
        auto *pair=dyn_cast<MDTuple>(annotation);
        auto *kind=pair && pair->getNumOperands()==2?dyn_cast<MDString>(pair->getOperand(0)):nullptr;
        auto *value=kind?dyn_cast<MDString>(pair->getOperand(1)):nullptr;
        if(kind && value && kind->getString()=="btf_decl_tag" && value->getString()==expected)removed=true;
        else annotations.push_back(annotation);
      }
      if(!removed)continue;
      auto *next=DILocalVariable::get(module.getContext(),scope,variable->getName(),
          variable->getFile(),variable->getLine(),variable->getType(),index,
          variable->getFlags(),variable->getAlignInBits(),annotations.empty()?nullptr:MDTuple::get(module.getContext(),annotations));
      replacements[variable]=next;++count;
      outs()<<"unbounded_scalar_entry "<<function.getName()<<" argument="<<index-1<<" source_max="<<maximum<<'\n';
    }
    if(replacements.empty())continue;
    SmallVector<Metadata *,8> retained;
    for(DINode *node:scope->getRetainedNodes()) {
      auto *variable=dyn_cast<DILocalVariable>(node);auto *next=variable?replacements.lookup(variable):nullptr;
      retained.push_back(next?next:node);
    }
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
