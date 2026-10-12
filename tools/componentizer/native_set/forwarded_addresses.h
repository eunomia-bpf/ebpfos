// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../idioms/user_address_values.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include <map>
#include <set>
namespace ebpfos::native_set {
using NativeAddressParameters=std::map<llvm::Function *,std::set<unsigned>>;
// Global arg:address accepts user address bits, never kernel-memory authority.
// Every executable use must pass this exact value to an imported native
// parameter whose matching image carries the same address-only contract.
inline bool forwardsNativeAddress(llvm::Argument &argument,
    const NativeAddressParameters &parameters,unsigned nativeKind) {
  using namespace llvm;
  bool observed=false;
  for(Use &use:argument.uses()) {
    if(isa<DbgVariableIntrinsic>(use.getUser()))continue;
    auto *call=dyn_cast<CallBase>(use.getUser());
    auto *callee=call ? call->getCalledFunction() : nullptr;
    auto found=parameters.find(callee);
    if(!call || !callee || found==parameters.end() || !callee->isDeclaration() ||
        callee->getSection()!=".ksyms" || !callee->getMetadata(nativeKind) ||
        !call->isArgOperand(&use) || call->hasOperandBundles() ||
        call->getFunctionType()!=callee->getFunctionType() ||
        call->getCallingConv()!=callee->getCallingConv() ||
        !found->second.count(call->getArgOperandNo(&use)))return false;
    observed=true;
  }
  return observed;
}
inline unsigned describeForwardedUserAddresses(llvm::Module &module,
    const NativeAddressParameters &parameters) {
  using namespace llvm;
  if(parameters.empty() || module.getDataLayout().getPointerSizeInBits(0)!=64 ||
      module.getDataLayout().isNonIntegralAddressSpace(0))return 0;
  SmallVector<StringRef> kinds;module.getContext().getMDKindNames(kinds);
  unsigned nativeKind=~0U;
  for(unsigned kind=0;kind<kinds.size();++kind)
    if(kinds[kind]=="ebpfos.native.entry")nativeKind=kind;
  if(nativeKind==~0U)return 0;
  unsigned changed=0;
  for(Function &function:module) {
    auto *scope=function.getSubprogram();
    if(function.isDeclaration() || function.hasLocalLinkage() || function.isVarArg() ||
        !scope || !scope->getType())continue;
    auto signature=scope->getType()->getTypeArray();
    if(signature.size()!=function.arg_size()+1)continue;
    SmallPtrSet<DILocalVariable *,16> variables;
    auto collect=[&](DILocalVariable *variable) {
      if(variable->getScope()==scope && variable->getArg())variables.insert(variable);
    };
    for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))collect(variable);
    for(Instruction &instruction:instructions(function)) {
      if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))collect(debug->getVariable());
      for(DPValue &debug:instruction.getDbgValueRange())collect(debug.getVariable());
    }
    DenseMap<DILocalVariable *,DILocalVariable *> replacements;
    SmallVector<Metadata *,4> added;
    auto &context=function.getContext();
    for(Argument &argument:function.args()) {
      unsigned index=argument.getArgNo()+1;
      auto *source=dyn_cast_or_null<DIType>(signature[index]);
      if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
          argument.hasByValAttr() || argument.hasInAllocaAttr() || argument.hasPreallocatedAttr() ||
          argument.hasStructRetAttr() || argument.hasAttribute(Attribute::ByRef) ||
          !ebpfos::userAddressType(source) || !forwardsNativeAddress(argument,parameters,nativeKind))continue;
      bool supported=true,present=false;
      SmallVector<DILocalVariable *,4> selected;
      for(auto *variable:variables)if(variable->getArg()==index) {
        if(variable->getType()!=source)supported=false;
        selected.push_back(variable);
        if(auto *annotations=variable->getAnnotations().get())for(const MDOperand &operand:annotations->operands()) {
          auto *annotation=dyn_cast_or_null<MDNode>(operand.get());
          auto *kind=annotation && annotation->getNumOperands()==2 ? dyn_cast_or_null<MDString>(annotation->getOperand(0)) : nullptr;
          auto *tag=kind ? dyn_cast_or_null<MDString>(annotation->getOperand(1)) : nullptr;
          if(!kind || !tag || kind->getString()!="btf_decl_tag") {supported=false;continue;}
          if(tag->getString()=="arg:address")present=true;
          else if(tag->getString().starts_with("arg:"))supported=false;
        }
      }
      if(!supported || present)continue;
      auto *tag=MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:address")});
      if(selected.empty())
        added.push_back(DILocalVariable::get(context,scope,"forwarded_user_address",scope->getFile(),
            scope->getLine(),source,index,DINode::FlagArtificial,0,MDTuple::get(context,{tag})));
      for(auto *variable:selected) {
        SmallVector<Metadata *,4> annotations;
        if(auto *previous=variable->getAnnotations().get())
          for(const MDOperand &operand:previous->operands())annotations.push_back(operand.get());
        annotations.push_back(tag);
        replacements[variable]=DILocalVariable::get(context,scope,variable->getName(),variable->getFile(),
            variable->getLine(),variable->getType(),index,variable->getFlags(),variable->getAlignInBits(),
            MDTuple::get(context,annotations));
      }
      ++changed;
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
    for(auto &replacement:replacements)if(!retainedVariables.contains(replacement.first))retained.push_back(replacement.second);
    retained.append(added.begin(),added.end());
    scope->replaceRetainedNodes(MDTuple::get(context,retained));
    for(Instruction &instruction:instructions(function)) {
      if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))
        if(auto *replacement=replacements.lookup(debug->getVariable()))debug->setVariable(replacement);
      for(DPValue &debug:instruction.getDbgValueRange())
        if(auto *replacement=replacements.lookup(debug.getVariable()))debug.setVariable(replacement);
    }
  }
  return changed;
}
} // namespace ebpfos::native_set
