// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"
#include "../btf_image_types.h"
#include "../native_constant_formals.h"
#include "null_formal_name.h"
#include "llvm/IR/IRBuilder.h"
namespace ebpfos::native_set {
template<class Match>
inline unsigned bindConstantFormalCalls(llvm::Module &module,const List &list,ImageTypes &types,Match match) {
  using namespace llvm;unsigned changed=0;
  auto ordinary=[](AttributeList attrs) {
    if(attrs.hasFnAttr(Attribute::AllocSize))return false;
    for(unsigned index:attrs.indexes())for(Attribute a:attrs.getAttributes(index))
      if(a.hasAttribute(Attribute::ByVal) || a.hasAttribute(Attribute::ByRef) || a.hasAttribute(Attribute::StructRet) ||
          a.hasAttribute(Attribute::InAlloca) || a.hasAttribute(Attribute::Preallocated) || a.hasAttribute(Attribute::InReg) ||
          a.hasAttribute(Attribute::Nest) || a.hasAttribute(Attribute::SwiftSelf) || a.hasAttribute(Attribute::SwiftError))return false;
    return true;
  };
  for(auto &[name,target]:list.sources) {
    auto *source=module.getFunction(name);if(!source || source->hasAddressTaken() || !ordinary(source->getAttributes()))continue;
    auto *facts=ebpfos::sourceNativeConstantFormals(*source);
    auto *signature=facts && facts->getNumOperands()==2?dyn_cast_or_null<DISubroutineType>(facts->getOperand(0)):nullptr;
    auto *bindings=facts && facts->getNumOperands()==2?dyn_cast_or_null<MDNode>(facts->getOperand(1)):nullptr;
    StringRef original(target);bool packet=original.consume_front("__ebpfos_native_packet_");
    unsigned nullMask=0;bool nullProjection=nullFormalName(original,nullMask);
    if(!signature || !bindings || bindings->getNumOperands()<=source->arg_size() ||
       bindings->getNumOperands()>((packet || nullProjection)?ebpfos::nativeConstantFormalLimit:5) ||
       source->isVarArg() || source->getAddressSpace() || source->hasFnAttribute(Attribute::Naked) || source->hasFnAttribute("ebpfos.asm.register-abi") ||
       (source->getCallingConv()!=CallingConv::C && source->getCallingConv()!=CallingConv::Fast))continue;
    // Restore the original C interface before packing it. The following packet
    // pass separately validates the registered five-slot export and its record;
    // no widened call can become an import without that final ABI check.
    auto ids=types.image.find(BTF_KIND_FUNC,original);auto *proto=ids.size()==1?types.image.type(types.image.type(ids[0])->type):nullptr;
    auto logical=signature->getTypeArray();
    if(!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=bindings->getNumOperands() ||
       logical.size()!=btf_vlen(proto)+1 || !match(types,source->getReturnType(),proto->type))continue;
    SmallVector<Type *,5> parameters;SmallVector<int,5> indexes;SmallVector<Constant *,5> constants;
    SmallVector<bool,5> used(source->arg_size(),false);bool valid=true;
    for(unsigned i=0;i<bindings->getNumOperands();++i) {
      auto *row=dyn_cast_or_null<MDNode>(bindings->getOperand(i));auto *kind=row && row->getNumOperands()==2?mdconst::dyn_extract<ConstantInt>(row->getOperand(0)):nullptr;
      if(!kind || (!kind->isZero() && !kind->isOne())){valid=false;break;}
      Value *value=nullptr;int index=-1;Constant *constant=nullptr;
      if(kind->isZero()) {
        auto *id=mdconst::dyn_extract<ConstantInt>(row->getOperand(1));
        if(!id || id->getValue().getActiveBits()>32 || id->getZExtValue()>=source->arg_size() || used[id->getZExtValue()]){valid=false;break;}
        index=id->getZExtValue();used[index]=true;value=source->getArg(index);
      } else {
        auto *metadata=dyn_cast_or_null<ValueAsMetadata>(row->getOperand(1));constant=metadata?dyn_cast<Constant>(metadata->getValue()):nullptr;
        if(!constant || !ebpfos::nativeFormalConstant(constant) ||
            !types.describesParameter(btf_params(proto)[i].type,dyn_cast_or_null<DIType>(logical[i+1]))){valid=false;break;}
        value=constant;
      }
      if(!ebpfos::nativeFormalType(dyn_cast_or_null<DIType>(logical[i+1]),value->getType()) || !match(types,value->getType(),btf_params(proto)[i].type)){valid=false;break;}
      parameters.push_back(value->getType());indexes.push_back(index);constants.push_back(constant);
    }
    valid &= !llvm::any_of(used,[](bool value){return !value;});
    SmallVector<CallInst *,8> calls;
    for(User *user:source->users()) {
      auto *call=dyn_cast<CallInst>(user);
      if(!call || call->getCalledFunction()!=source || call->getFunctionType()!=source->getFunctionType() ||
          call->getCallingConv()!=source->getCallingConv() || call->isMustTailCall() || call->hasOperandBundles() || !ordinary(call->getAttributes())){valid=false;break;}
      calls.push_back(call);
    }
    if(!valid)continue;
    auto attrs=[&](AttributeList original){SmallVector<AttributeSet,5> args;for(int index:indexes)args.push_back(index<0?AttributeSet():original.getParamAttrs(index));return AttributeList::get(module.getContext(),original.getFnAttrs(),original.getRetAttrs(),args);};
    auto *entry=Function::Create(FunctionType::get(source->getReturnType(),parameters,false),source->getLinkage(),"",module);
    entry->copyAttributesFrom(source);entry->setLinkage(GlobalValue::ExternalLinkage);entry->setAttributes(attrs(source->getAttributes()));entry->setCallingConv(source->getCallingConv());
    // Source parameter/effect metadata uses the old physical indices. The
    // ordinary native importer regenerates contracts from the actual image.
    entry->setMetadata("ebpfos.source.value-abi",MDNode::get(module.getContext(),{signature}));entry->takeName(source);
    for(CallInst *call:calls) {
      IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());SmallVector<Value *,5> args;
      for(unsigned i=0;i<indexes.size();++i)args.push_back(indexes[i]<0?static_cast<Value *>(constants[i]):call->getArgOperand(indexes[i]));
      auto *replacement=builder.CreateCall(entry,args);replacement->setCallingConv(call->getCallingConv());replacement->setAttributes(attrs(call->getAttributes()));
      replacement->setTailCallKind(call->getTailCallKind());
      // A closed source binding describes the shortened callable, not this
      // restored native C boundary; its prototype is checked below instead.
      replacement->setMetadata("ebpfos.binding",nullptr);
      call->replaceAllUsesWith(replacement);call->eraseFromParent();++changed;
    }
    source->eraseFromParent();
  }
  return changed;
}
} // namespace ebpfos::native_set
