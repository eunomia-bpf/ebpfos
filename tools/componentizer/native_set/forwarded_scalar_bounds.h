// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/InstIterator.h"
#include <algorithm>
#include <cstdint>
#include <map>
#include <string>

namespace ebpfos::native_set {
using ScalarBounds = std::map<llvm::Function *,std::map<unsigned,uint32_t>>;

// A checked imported bound becomes an ordinary global-call precondition.
// This changes no instructions and supplies no range without the loader's
// paired caller check. Only unchanged formal operands carry the precondition.
inline unsigned describeForwardedScalarBounds(llvm::Module &module,
                                             ScalarBounds bounds,
                                             bool propagate=true) {
  using namespace llvm;
  bool changed=propagate;
  while(changed) {
    changed=false;
    for(Function &function:module) {
      auto *scope=function.getSubprogram();
      if(function.isDeclaration() || function.hasLocalLinkage() || function.isVarArg() ||
          !scope || !scope->getType() || function.arg_size()>5 ||
          scope->getType()->getTypeArray().size()!=function.arg_size()+1)continue;
      for(Instruction &instruction:instructions(function)) {
        auto *call=dyn_cast<CallInst>(&instruction);
        auto *callee=call ? call->getCalledFunction() : nullptr;
        auto found=bounds.find(callee);
        if(!call || !callee || found==bounds.end() || call->isMustTailCall() ||
            call->hasOperandBundles() || call->getFunctionType()!=callee->getFunctionType() ||
            call->getCallingConv()!=callee->getCallingConv())continue;
        for(auto [index,maximum]:found->second) {
          if(index>=call->arg_size())continue;
          auto *argument=dyn_cast<Argument>(call->getArgOperand(index));
          auto *type=argument ? dyn_cast<IntegerType>(argument->getType()) : nullptr;
          if(!argument || argument->getParent()!=&function || !type ||
              (type->getBitWidth()!=32 && type->getBitWidth()!=64))continue;
          auto &parameters=bounds[&function];
          auto previous=parameters.find(argument->getArgNo());
          if(previous==parameters.end() || maximum<previous->second) {
            parameters[argument->getArgNo()]=maximum;changed=true;
          }
        }
      }
    }
  }
  unsigned count=0;
  auto &context=module.getContext();
  for(auto &[function,parameters]:bounds) {
    if(function->isDeclaration())continue;
    auto *scope=function->getSubprogram();
    if(!scope || !scope->getType() || function->isVarArg() || function->arg_size()>5 ||
        scope->getType()->getTypeArray().size()!=function->arg_size()+1)continue;
    auto signature=scope->getType()->getTypeArray();
    SmallPtrSet<DILocalVariable *,16> variables;
    auto collect=[&](DILocalVariable *variable) {
      if(variable->getScope()==scope && variable->getArg())variables.insert(variable);
    };
    for(DINode *node:scope->getRetainedNodes())
      if(auto *variable=dyn_cast<DILocalVariable>(node))collect(variable);
    for(Instruction &instruction:instructions(*function)) {
      if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))collect(debug->getVariable());
      for(DPValue &debug:instruction.getDbgValueRange())collect(debug.getVariable());
    }
    DenseMap<DILocalVariable *,DILocalVariable *> replacements;
    SmallVector<Metadata *,8> added;
    for(auto [index,maximum]:parameters) {
      if(index>=function->arg_size() || !function->getArg(index)->getType()->isIntegerTy())continue;
      auto *source=dyn_cast_or_null<DIType>(signature[index+1]);
      DIType *scalar=source;SmallPtrSet<DIType *,8> seen;
      while(auto *alias=dyn_cast_or_null<DIDerivedType>(scalar)) {
        auto tag=alias->getTag();
        if(!seen.insert(scalar).second || (tag!=dwarf::DW_TAG_typedef &&
            tag!=dwarf::DW_TAG_const_type && tag!=dwarf::DW_TAG_volatile_type &&
            tag!=dwarf::DW_TAG_restrict_type)) {scalar=nullptr;break;}
        scalar=alias->getBaseType();
      }
      bool integer=false;
      if(auto *base=dyn_cast_or_null<DIBasicType>(scalar))
        integer=base->getEncoding()==dwarf::DW_ATE_signed ||
            base->getEncoding()==dwarf::DW_ATE_unsigned || base->getEncoding()==dwarf::DW_ATE_boolean;
      else if(auto *enumeration=dyn_cast_or_null<DICompositeType>(scalar))
        integer=enumeration->getTag()==dwarf::DW_TAG_enumeration_type;
      if(!integer || scalar->getSizeInBits()!=function->getArg(index)->getType()->getIntegerBitWidth())continue;
      SmallVector<DILocalVariable *,4> selected;
      bool valid=true;
      for(auto *variable:variables)if(variable->getArg()==index+1) {
        if(variable->getType()!=source)valid=false;
        selected.push_back(variable);
        if(auto *annotations=variable->getAnnotations().get())
          for(const MDOperand &operand:annotations->operands()) {
            auto *node=dyn_cast_or_null<MDNode>(operand.get());
            auto *kind=node && node->getNumOperands()==2 ? dyn_cast_or_null<MDString>(node->getOperand(0)) : nullptr;
            auto *tag=kind ? dyn_cast_or_null<MDString>(node->getOperand(1)) : nullptr;
            if(!kind || !tag || kind->getString()!="btf_decl_tag") {valid=false;continue;}
            if(tag->getString().starts_with("arg:max:")) {
              uint32_t old;
              if(tag->getString().drop_front(8).getAsInteger(10,old))valid=false;
              else maximum=std::min(maximum,old);
            } else if(tag->getString().starts_with("arg:"))valid=false;
          }
      }
      if(!valid)continue;
      auto spelling="arg:max:"+std::to_string(maximum);
      auto *tag=MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,spelling)});
      if(selected.empty())
        added.push_back(DILocalVariable::get(context,scope,"forwarded_scalar",scope->getFile(),
            scope->getLine(),source,index+1,DINode::FlagArtificial,0,MDTuple::get(context,{tag})));
      for(auto *variable:selected) {
        SmallVector<Metadata *,4> annotations;
        if(auto *previous=variable->getAnnotations().get())for(const MDOperand &operand:previous->operands()) {
          auto *node=cast<MDNode>(operand.get());
          if(!cast<MDString>(node->getOperand(1))->getString().starts_with("arg:max:"))
            annotations.push_back(node);
        }
        annotations.push_back(tag);
        replacements[variable]=DILocalVariable::get(context,scope,variable->getName(),variable->getFile(),
            variable->getLine(),variable->getType(),index+1,variable->getFlags(),variable->getAlignInBits(),
            MDTuple::get(context,annotations));
      }
      ++count;
    }
    if(replacements.empty() && added.empty())continue;
    SmallVector<Metadata *,8> retained;
    SmallPtrSet<DILocalVariable *,16> retainedVariables;
    for(DINode *node:scope->getRetainedNodes()) {
      auto *variable=dyn_cast<DILocalVariable>(node);
      if(variable)retainedVariables.insert(variable);
      auto *replacement=variable ? replacements.lookup(variable) : nullptr;
      retained.push_back(replacement ? replacement : node);
    }
    for(auto &replacement:replacements)
      if(!retainedVariables.contains(replacement.first))retained.push_back(replacement.second);
    retained.append(added.begin(),added.end());
    scope->replaceRetainedNodes(MDTuple::get(context,retained));
    for(Instruction &instruction:instructions(*function)) {
      if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))
        if(auto *replacement=replacements.lookup(debug->getVariable()))debug->setVariable(replacement);
      for(DPValue &debug:instruction.getDbgValueRange())
        if(auto *replacement=replacements.lookup(debug.getVariable()))debug.setVariable(replacement);
    }
  }
  return count;
}
} // namespace ebpfos::native_set
