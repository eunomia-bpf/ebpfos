// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/IRBuilder.h"
#include <set>

namespace ebpfos::native_set {
// Reverse only the complete decoder emitted by lowerFiniteSymbolResults.
// The native pointer replaces that pointer view directly; no integer becomes
// an address, and no selector value is guessed when an actual argument is NULL.
// The caller must separately check the matching native result and arguments.
inline llvm::Function *restoreNullableArgumentResult(llvm::Function &old) {
  using namespace llvm;
  auto contract=old.getFnAttribute("ebpfos.symbol.results");
  if(!old.isDeclaration() || !contract.isStringAttribute() ||
      !old.getReturnType()->isIntegerTy(32) || old.isVarArg() ||
      old.hasAddressTaken() || old.getAddressSpace() ||
      (old.getCallingConv()!=CallingConv::C && old.getCallingConv()!=CallingConv::Fast))return nullptr;
  StringRef code=contract.getValueAsString();bool nullFirst=code.consume_front("N;");
  if(!nullFirst && !code.consume_back("N;"))return nullptr;
  if(!code.consume_front("A") || !code.consume_back(";"))return nullptr;
  unsigned argument=0;
  if(code.getAsInteger(10,argument) || argument>=old.arg_size() ||
      !old.getArg(argument)->getType()->isPointerTy() ||
      old.getArg(argument)->getType()->getPointerAddressSpace())return nullptr;
  auto ordinary=[](AttributeList attrs) {
    for(unsigned index:attrs.indexes())for(Attribute a:attrs.getAttributes(index))
      if(a.hasAttribute(Attribute::ByVal) || a.hasAttribute(Attribute::ByRef) ||
          a.hasAttribute(Attribute::StructRet) || a.hasAttribute(Attribute::InAlloca) ||
          a.hasAttribute(Attribute::Preallocated) || a.hasAttribute(Attribute::InReg) ||
          a.hasAttribute(Attribute::Nest) || a.hasAttribute(Attribute::SwiftSelf) ||
          a.hasAttribute(Attribute::SwiftError))return false;
    return true;
  };
  if(!ordinary(old.getAttributes()))return nullptr;
  auto *saved=old.getMetadata("ebpfos.source.value-abi");
  auto *signature=saved && saved->getNumOperands()==1 ?
      dyn_cast_or_null<DISubroutineType>(saved->getOperand(0)) : nullptr;
  if(!signature || !signature->getTypeArray().size())return nullptr;
  // IPO can erase source formals independently of encoding this result. The
  // native importer checks every remaining physical argument before calling us.
  auto *result=dyn_cast_or_null<DIType>(signature->getTypeArray()[0]);
  std::set<DIType *> seen;
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(result)) {
    if(!seen.insert(result).second || !derived->getAnnotations().empty())return nullptr;
    auto tag=derived->getTag();
    if(tag==dwarf::DW_TAG_pointer_type)break;
    if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)return nullptr;
    result=derived->getBaseType();
  }
  auto *pointer=dyn_cast_or_null<DIDerivedType>(result);
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      pointer->getSizeInBits()!=64 || pointer->getDWARFAddressSpace() ||
      !pointer->getAnnotations().empty())return nullptr;
  struct Decoder {CallInst *call;SmallVector<ICmpInst *,2> compares;SmallVector<SelectInst *,2> views;};
  SmallVector<Decoder,8> decoders;
  for(User *user:old.users()) {
    auto *call=dyn_cast<CallInst>(user);
    if(!call || call->getCalledFunction()!=&old || call->hasOperandBundles() ||
        call->isMustTailCall() || call->getFunctionType()!=old.getFunctionType() ||
        call->getCallingConv()!=old.getCallingConv() || !ordinary(call->getAttributes()))return nullptr;
    Decoder decoder{call,{},{}};
    for(User *use:call->users()) {
      auto *compare=dyn_cast<ICmpInst>(use);
      if(!compare || compare->getPredicate()!=ICmpInst::ICMP_EQ ||
          compare->getOperand(0)!=call)return nullptr;
      auto *index=dyn_cast<ConstantInt>(compare->getOperand(1));
      if(!index || !index->isOne())return nullptr;
      decoder.compares.push_back(compare);
      for(User *use:compare->users()) {
        auto *view=dyn_cast<SelectInst>(use);
        if(!view || view->getCondition()!=compare)return nullptr;
        auto *null=ConstantPointerNull::get(cast<PointerType>(call->getArgOperand(argument)->getType()));
        Value *actual=call->getArgOperand(argument);
        if(view->getTrueValue()!=(nullFirst?actual:null) ||
            view->getFalseValue()!=(nullFirst?null:actual))return nullptr;
        decoder.views.push_back(view);
      }
    }
    decoders.push_back(std::move(decoder));
  }
  auto &module=*old.getParent();auto &context=module.getContext();
  auto attributes=[&](AttributeList attrs) {
    SmallVector<AttributeSet,8> args;
    for(unsigned i=0;i<old.arg_size();++i)args.push_back(attrs.getParamAttrs(i));
    return AttributeList::get(context,attrs.getFnAttrs(),AttributeSet(),args);
  };
  SmallVector<Type *,8> parameters;
  for(Argument &arg:old.args())parameters.push_back(arg.getType());
  auto *next=Function::Create(FunctionType::get(PointerType::get(context,0),parameters,false),
      old.getLinkage(),old.getAddressSpace(),"",&module);
  next->copyAttributesFrom(&old);next->setAttributes(attributes(old.getAttributes()));
  SmallVector<std::pair<unsigned,MDNode *>,8> metadata;old.getAllMetadata(metadata);
  for(auto [kind,node]:metadata)next->setMetadata(kind,node);
  next->removeFnAttr("ebpfos.symbol.results");next->takeName(&old);
  for(auto &decoder:decoders) {
    auto *call=decoder.call;IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
    SmallVector<Value *,8> args(call->args());auto *replacement=builder.CreateCall(next,args);
    replacement->setCallingConv(call->getCallingConv());replacement->setAttributes(attributes(call->getAttributes()));
    replacement->copyMetadata(*call);replacement->setMetadata(LLVMContext::MD_range,nullptr);
    replacement->setMetadata("ebpfos.binding",nullptr);
    for(auto *view:decoder.views){view->replaceAllUsesWith(replacement);view->eraseFromParent();}
    for(auto *compare:decoder.compares)compare->eraseFromParent();
    call->eraseFromParent();
  }
  old.setSubprogram(nullptr);old.eraseFromParent();
  errs()<<"NATIVE_NULLABLE_ARGUMENT_RESULT "<<next->getName()<<'\n';return next;
}
} // namespace ebpfos::native_set
