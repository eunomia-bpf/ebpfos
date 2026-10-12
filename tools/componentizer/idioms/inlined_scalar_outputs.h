// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_scalar_arguments.h"
#include "llvm/IR/DebugProgramInstruction.h"

namespace ebpfos {
// Register adapters can pass an address as an integer to an inlined source
// pointer parameter. Recover only the existing complete scalar output ABI.
// This is a required caller object, not an inferred pointer or nonnull fact:
// stock call checking must supply its extent, writability and nonnullness.
// The LLVM register signature, casts, stores and calling convention stay put.
inline unsigned describeInlinedScalarOutputs(llvm::Module &module) {
  using namespace llvm;
  const auto &layout=module.getDataLayout();
  if(layout.getPointerSizeInBits(0)!=64 || layout.isNonIntegralAddressSpace(0))return 0;
  unsigned changed=0;
  for(Function &function:module) {
    auto *scope=function.getSubprogram();
    if(function.isDeclaration() || function.hasLocalLinkage() || function.isVarArg() ||
        !scope || !scope->getType() || !scope->getAnnotations().empty())continue;
    auto signature=scope->getType()->getTypeArray();
    if(signature.size()!=function.arg_size()+1)continue;
    SmallVector<Metadata *,8> types(signature.begin(),signature.end());
    DenseMap<unsigned,DIType *> outputs;
    for(Argument &argument:function.args()) {
      if(!argument.getType()->isIntegerTy(64))continue;
      auto *original=scalarArgumentSource(argument);
      auto *integer=original;
      while(auto *derived=dyn_cast_or_null<DIDerivedType>(integer)) {
        if(!derived->getAnnotations().empty() || derived->getTag()!=dwarf::DW_TAG_typedef) {
          integer=nullptr;break;
        }
        integer=derived->getBaseType();
      }
      auto *basic=dyn_cast_or_null<DIBasicType>(integer);
      if(!basic || basic->getSizeInBits()!=64 ||
          (basic->getEncoding()!=dwarf::DW_ATE_signed &&
           basic->getEncoding()!=dwarf::DW_ATE_unsigned))continue;
      SmallVector<IntToPtrInst *,4> casts;bool closed=true;
      for(User *user:argument.users()) {
        if(isa<DbgVariableIntrinsic>(user))continue;
        auto *cast=dyn_cast<IntToPtrInst>(user);
        if(!cast || cast->getAddressSpace()) {closed=false;break;}
        casts.push_back(cast);
      }
      if(!closed || casts.empty())continue;
      DIType *source=nullptr;
      for(IntToPtrInst *cast:casts) {
        DIType *view=nullptr;bool conflict=false;
        auto observe=[&](DILocalVariable *variable,DIExpression *expression,
                         Value *value,DILocation *location) {
          if(value!=cast || !variable->getArg() || expression->getNumElements())return;
          auto *callee=variable->getScope()->getSubprogram();
          if(callee==scope || !callee || !callee->getType() ||
              !location || !location->getInlinedAt())return;
          auto *outer=location;
          while(outer->getInlinedAt())outer=outer->getInlinedAt();
          auto logical=callee->getType()->getTypeArray();
          auto *type=variable->getType();
          if(location->getScope()->getSubprogram()!=callee ||
              outer->getScope()->getSubprogram()!=scope ||
              variable->getArg()>=logical.size() || logical[variable->getArg()]!=type ||
              !variable->getAnnotations().empty() || !callee->getAnnotations().empty() ||
              !writableScalarSourceExtent(type,layout)) {conflict=true;return;}
          if(view && view!=type)conflict=true;
          view=type;
        };
        // Debug locations reference values through metadata, not Value users.
        for(Instruction &instruction:instructions(function)) {
          if(auto *value=dyn_cast<DbgValueInst>(&instruction))
            if(value->getNumVariableLocationOps()==1)
              observe(value->getVariable(),value->getExpression(),value->getValue(),value->getDebugLoc());
          for(DPValue &value:instruction.getDbgValueRange())
            if(value.isDbgValue() && value.getNumVariableLocationOps()==1)
              observe(value.getVariable(),value.getExpression(),value.getVariableLocationOp(0),value.getDebugLoc());
        }
        if(conflict || !view || (source && source!=view) ||
            !writableScalarView(*cast,function,writableScalarSourceExtent(view,layout))) {
          closed=false;break;
        }
        source=view;
      }
      if(closed && source)outputs[argument.getArgNo()]=source;
    }
    if(outputs.empty())continue;
    auto &context=module.getContext();
    if(!function.getMetadata("ebpfos.source.value-abi"))
      function.setMetadata("ebpfos.source.value-abi",MDNode::get(context,{scope->getType()}));
    for(auto [index,type]:outputs)types[index+1]=type;
    scope->replaceType(DISubroutineType::get(context,scope->getType()->getFlags(),
        scope->getType()->getCC(),MDTuple::get(context,types)));
    DenseMap<DILocalVariable *,DILocalVariable *> replacements;
    auto replace=[&](DILocalVariable *variable) {
      if(variable->getScope()!=scope || !variable->getArg() ||
          !outputs.count(variable->getArg()-1))return variable;
      auto [found,inserted]=replacements.try_emplace(variable,nullptr);
      if(inserted)found->second=DILocalVariable::get(context,scope,variable->getName(),
          variable->getFile(),variable->getLine(),outputs[variable->getArg()-1],
          variable->getArg(),variable->getFlags(),variable->getAlignInBits(),
          MDTuple::get(context,{MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),
              MDString::get(context,"arg:nonnull")})}));
      return found->second;
    };
    SmallVector<Metadata *,8> retained;
    for(DINode *node:scope->getRetainedNodes())
      retained.push_back(isa<DILocalVariable>(node)?replace(cast<DILocalVariable>(node)):node);
    for(Instruction &instruction:instructions(function)) {
      if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(replace(value->getVariable()));
      for(DPValue &value:instruction.getDbgValueRange())value.setVariable(replace(value.getVariable()));
    }
    scope->replaceRetainedNodes(MDTuple::get(context,retained));
    changed+=outputs.size();
    errs()<<"INLINED_SCALAR_OUTPUT "<<function.getName()<<" arguments="<<outputs.size()<<'\n';
  }
  return changed;
}
}
