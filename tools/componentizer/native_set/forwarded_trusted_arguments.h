// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "../btf_object_layout.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"

namespace ebpfos::native_set {
// A required native object argument is also a precondition of a compiled
// forwarder. This is an obligation at every ordinary BPF call, not a claim
// that an arbitrary source pointer is trusted. Only an unchanged formal and
// an unconditional entry-block call carry the requirement. Field reloads,
// integer addresses, nullable native arguments and scoped lifetimes do not.
template<class CompletePointer>
inline unsigned describeForwardedTrustedArguments(llvm::Module &module,
                                                  ImageTypes &types, CompletePointer completePointer) {
  using namespace llvm;
  std::map<Function *,std::map<unsigned,unsigned>> required;
  for(Function &function:module) {
    auto *record=function.getMetadata("ebpfos.native.entry");
    if(!function.isDeclaration() || function.isVarArg() || function.getSection()!=".ksyms" ||
        !record || record->getNumOperands()!=4)continue;
    auto *name=dyn_cast<MDString>(record->getOperand(1));
    auto *id=mdconst::dyn_extract<ConstantInt>(record->getOperand(2));
    auto *protoId=mdconst::dyn_extract<ConstantInt>(record->getOperand(3));
    auto ids=types.image.find(BTF_KIND_FUNC,function.getName());
    if(!name || name->getString()!=function.getName() || !id || !protoId ||
        ids.size()!=1 || id->getZExtValue()!=ids[0])continue;
    auto *native=types.image.type(ids[0]);
    auto *proto=types.image.type(native->type);
    if(protoId->getZExtValue()!=native->type || !btf_is_func_proto(proto) ||
        btf_vlen(proto)!=function.arg_size())continue;
    bool sized=false;
    for(unsigned i=0;i<btf_vlen(proto);++i)
      sized |= StringRef(btf__name_by_offset(types.image.data,btf_params(proto)[i].name_off)).ends_with("__sz");
    if(sized)continue;
    for(unsigned i=0;i<btf_vlen(proto);++i) {
      StringRef argumentName=btf__name_by_offset(types.image.data,btf_params(proto)[i].name_off);
      if(argumentName.ends_with("__nullable") || argumentName.ends_with("__opt"))continue;
      auto *pointer=types.image.type(types.image.strip(btf_params(proto)[i].type));
      auto *object=pointer && btf_is_ptr(pointer) ? types.image.type(types.image.strip(pointer->type)) : nullptr;
      if(!function.getArg(i)->getType()->isPointerTy() ||
          function.getArg(i)->getType()->getPointerAddressSpace() || !object ||
          !btf_is_struct(object) || !object->size)continue;
      bool tagged=false;
      // Parameter contracts need their own composition. Do not infer through
      // a declaration with any non-registration tag or qualified pointee.
      unsigned raw=btf_params(proto)[i].type;
      while(raw) {
        auto *type=types.image.type(raw);
        if(btf_is_type_tag(type)){tagged=true;break;}
        if(btf_is_ptr(type) || btf_is_const(type) || btf_is_volatile(type) ||
            btf_is_restrict(type) || btf_is_typedef(type))raw=type->type;
        else break;
      }
      if(!types.functionSignatureTags.count(ids[0]) && !tagged)
        required[&function][i]=btf_params(proto)[i].type;
    }
  }
  // Registration markers are intentionally not argument annotations.
  // Propagate only requirements actually emitted below, keeping source tags
  // intact and refusing ambiguous or incomplete source record descriptions.
  unsigned count=0;bool changed=true;
  while(changed) {
    changed=false;
    for(Function &function:module) {
      auto *scope=function.getSubprogram();
      if(function.isDeclaration() || function.hasLocalLinkage() || function.isVarArg() ||
          !scope || !scope->getType() || function.arg_size()>5)continue;
      auto signature=scope->getType()->getTypeArray();
      if(signature.size()!=function.arg_size()+1)continue;
      std::map<unsigned,unsigned> selected;
      for(Instruction &instruction:function.getEntryBlock()) {
        auto *call=dyn_cast<CallInst>(&instruction);
        auto *callee=call ? call->getCalledFunction() : nullptr;
        auto found=required.find(callee);
        if(!call || found==required.end() || call->isMustTailCall() ||
            call->hasOperandBundles() || call->getFunctionType()!=callee->getFunctionType() ||
            call->getCallingConv()!=callee->getCallingConv())continue;
        if(callee->isDeclaration() && call->getMetadata("ebpfos.native.entry")!=
            callee->getMetadata("ebpfos.native.entry"))continue;
        for(auto [i,nativeType]:found->second) {
          auto *argument=dyn_cast<Argument>(call->getArgOperand(i));
          if(argument && argument->getParent()==&function &&
              argument->getType()->isPointerTy() && !argument->getType()->getPointerAddressSpace())
          {
            auto [old,inserted]=selected.emplace(argument->getArgNo(),nativeType);
            if(!inserted && !types.equivalent(old->second,nativeType))old->second=0;
          }
        }
      }
      DenseMap<DILocalVariable *,DILocalVariable *> replacements;
      SmallVector<Metadata *,8> described(signature.begin(),signature.end());
      for(const auto &selection:selected) {
        unsigned index=selection.first,nativeType=selection.second;
        if(required[&function].count(index))continue;
        auto *source=dyn_cast_or_null<DIType>(signature[index+1]);
        unsigned id=nativeType;
        if(!id)continue;
        auto *pointer=id ? types.image.type(types.image.strip(id)) : nullptr;
        auto *object=pointer && btf_is_ptr(pointer) ? types.image.type(types.image.strip(pointer->type)) : nullptr;
        bool addressOnly=all_of(function.getArg(index)->users(),[&](User *user) {
          if(isa<DbgInfoIntrinsic>(user))return true;
          auto *call=dyn_cast<CallInst>(user);
          auto *callee=call ? call->getCalledFunction() : nullptr;
          auto contract=required.find(callee);
          if(!call || contract==required.end() || call->getCalledOperand()==function.getArg(index) ||
              call->isMustTailCall() || call->hasOperandBundles() ||
              call->getFunctionType()!=callee->getFunctionType() ||
              call->getCallingConv()!=callee->getCallingConv())return false;
          bool observed=false;
          for(unsigned i=0;i<call->arg_size();++i)if(call->getArgOperand(i)==function.getArg(index)) {
            auto found=contract->second.find(i);
            if(found==contract->second.end() || !types.equivalent(found->second,id))return false;
            observed=true;
          }
          return observed;
        });
        if(!object || !btf_is_struct(object) || !object->size || !source ||
            !(objectParameterLayout(types,id,source) ||
              (addressOnly && types.describesParameter(id,source))))continue;
        SmallVector<DILocalVariable *,4> variables;
        bool valid=true;
        for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))
          if(variable->getScope()==scope && variable->getArg()==index+1) {
            valid &= variable->getType()==source && variable->getAnnotations().empty();
            variables.push_back(variable);
          }
        if(!valid || variables.empty())continue;
        // Address-only opaque arguments need the complete matching-image
        // record in BTF: a FWD cannot satisfy the stock trusted resolver.
        // No source field access is retargeted by this description.
        if(addressOnly && !objectParameterLayout(types,id,source)) {
          auto *complete=completePointer(id);
          if(!complete)continue;
          source=complete;described[index+1]=source;
        }
        auto &context=module.getContext();
        auto *tag=MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:trusted")});
        for(auto *variable:variables)
          replacements[variable]=DILocalVariable::get(context,scope,variable->getName(),variable->getFile(),
              variable->getLine(),source,index+1,variable->getFlags(),variable->getAlignInBits(),MDTuple::get(context,{tag}));
        required[&function][index]=id;++count;changed=true;
      }
      if(replacements.empty())continue;
      SmallVector<Metadata *,8> retained;
      for(DINode *node:scope->getRetainedNodes()) {
        auto *variable=dyn_cast<DILocalVariable>(node);
        auto *replacement=variable ? replacements.lookup(variable) : nullptr;
        retained.push_back(replacement ? replacement : node);
      }
      scope->replaceType(DISubroutineType::get(module.getContext(),scope->getType()->getFlags(),
          scope->getType()->getCC(),MDTuple::get(module.getContext(),described)));
      scope->replaceRetainedNodes(MDTuple::get(module.getContext(),retained));
      for(Instruction &instruction:instructions(function)) {
        if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))
          if(auto *replacement=replacements.lookup(debug->getVariable()))debug->setVariable(replacement);
        for(DPValue &debug:instruction.getDbgValueRange())
          if(auto *replacement=replacements.lookup(debug.getVariable()))debug.setVariable(replacement);
      }
    }
  }
  return count;
}
} // namespace ebpfos::native_set
