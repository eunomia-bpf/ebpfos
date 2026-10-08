// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_inline_constraints.h"
#include "llvm/IR/ValueHandle.h"

namespace asm_lifter {
struct IndirectOutputBinding {
  CallInst *call;
  WeakTrackingVH sourceResult;
};

// LLVM represents an indirect output as a pointer argument even when the
// constraint permits a register. Select that register allocation and expose
// its scalar result. Operand numbers and the source template stay unchanged;
// the selected instructions still go through MC and FunctionEmitter.
inline std::optional<IndirectOutputBinding>
bindIndirectRegisterOutputs(CallInst &source,const InlineAsm &assembly) {
  if (source.isMustTailCall()) return {};
  auto constraints=assembly.ParseConstraints();
  SmallVector<StringRef> spelling;
  StringRef(assembly.getConstraintString()).split(spelling,',');
  if (spelling.size()!=constraints.size()) return {};
  SmallVector<Type *> results,parameters;
  SmallVector<Value *> arguments;
  SmallVector<unsigned> originalResults,originalArguments;
  struct Store {unsigned result;Value *address;};
  SmallVector<Store> stores;
  std::string selected;
  unsigned argument=0,direct=0;
  for (unsigned index=0;index<constraints.size();++index) {
    const auto &constraint=constraints[index];
    if (constraint.isMultipleAlternative) return {};
    Value *value=nullptr;unsigned parameter=argument;
    if (constraint.hasArg()) {
      if (argument>=source.arg_size()) return {};
      value=source.getArgOperand(argument++);
    }
    std::string registerCode;
    if (constraint.Type==InlineAsm::isOutput && constraint.isIndirect)
      for (StringRef code:constraint.Codes)
        if (code=="r" || code=="q" || code=="R" || code=="l") {
          registerCode=code.str();break;
        }
    std::string code=spelling[index].str();
    if (!registerCode.empty()) {
      Type *type=source.getParamElementType(parameter);
      if (!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace() ||
          !type || ((!type->isIntegerTy() || type->getIntegerBitWidth()>64) &&
                    (!type->isPointerTy() || type->getPointerAddressSpace()))) return {};
      stores.push_back({unsigned(results.size()),value});results.push_back(type);
      code=constraint.isEarlyClobber?"=&":"=";code+=registerCode;
    } else {
      if (constraint.Type==InlineAsm::isOutput && !constraint.isIndirect) {
        Type *type=source.getType();
        if (auto *structure=dyn_cast<StructType>(type)) {
          if (direct>=structure->getNumElements()) return {};
          type=structure->getElementType(direct);
        } else if (direct || type->isVoidTy()) return {};
        ++direct;originalResults.push_back(results.size());results.push_back(type);
      }
      if (value) {
        arguments.push_back(value);parameters.push_back(value->getType());
        originalArguments.push_back(parameter);
      }
    }
    if (index) selected+=',';
    selected+=code;
  }
  unsigned expected=source.getType()->isVoidTy()?0:source.getType()->isStructTy()?
      source.getType()->getStructNumElements():1;
  if (stores.empty() || argument!=source.arg_size() || direct!=expected) return {};
  Type *resultType=results.size()==1?results.front():StructType::get(source.getContext(),results);
  auto *signature=FunctionType::get(resultType,parameters,false);
  auto *target=InlineAsm::get(signature,assembly.getAsmString(),selected,
      assembly.hasSideEffects(),assembly.isAlignStack(),assembly.getDialect(),assembly.canThrow());
  IRBuilder<> builder(&source);builder.SetCurrentDebugLocation(source.getDebugLoc());
  auto *call=builder.CreateCall(target,arguments);
  call->setCallingConv(source.getCallingConv());call->copyMetadata(source);
  SmallVector<AttributeSet> attributes;
  for (unsigned old:originalArguments) attributes.push_back(source.getAttributes().getParamAttrs(old));
  call->setAttributes(AttributeList::get(source.getContext(),source.getAttributes().getFnAttrs(),
      resultType==source.getType()?source.getAttributes().getRetAttrs():AttributeSet{},attributes));
  auto output=[&](unsigned index)->Value * {
    return results.size()==1?call:builder.CreateExtractValue(call,index);
  };
  for (const auto &store:stores) {
    auto *write=builder.CreateStore(output(store.result),store.address);
    // elementtype specifies the value width, not destination alignment.
    write->setAlignment(Align(1));
    write->setVolatile(assembly.hasSideEffects());
  }
  Value *sourceResult=nullptr;
  if (!source.getType()->isVoidTy()) {
    if (!source.getType()->isStructTy()) sourceResult=output(originalResults.front());
    else {
      sourceResult=PoisonValue::get(source.getType());
      for (unsigned index=0;index<originalResults.size();++index)
        sourceResult=builder.CreateInsertValue(sourceResult,output(originalResults[index]),index);
    }
  }
  return IndirectOutputBinding{call,sourceResult};
}
} // namespace asm_lifter
