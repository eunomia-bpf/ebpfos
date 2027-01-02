// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "llvm/IR/Constants.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Metadata.h"
#include <optional>
#include <string>

namespace ebpfos {
// Discovery must not register an absent metadata kind in LLVMContext.
// Inspect the instruction's actual tags, including when unrelated source
// metadata is present; getMetadata(StringRef) can change serialized input.
inline llvm::MDNode *existingKoperationMetadata(const llvm::Instruction &instruction,
                                               llvm::StringRef wanted) {
  if (!instruction.hasMetadataOtherThanDebugLoc()) return nullptr;
  llvm::SmallVector<std::pair<unsigned,llvm::MDNode *>,4> metadata;
  instruction.getAllMetadataOtherThanDebugLoc(metadata);
  llvm::SmallVector<llvm::StringRef,32> names;
  instruction.getContext().getMDKindNames(names);
  for (auto [kind,node] : metadata)
    if (names[kind] == wanted) return node;
  return nullptr;
}
// The native FUNC describes the logical result. The producer binds its
// architectural result register; tied argument outputs are register clobbers.
inline void describeKoperation(llvm::CallBase &call, unsigned function) {
  call.setMetadata("ebpfos.koperation.func", llvm::MDNode::get(
      call.getContext(), llvm::ConstantAsMetadata::get(llvm::ConstantInt::get(
          llvm::Type::getInt32Ty(call.getContext()), function))));
  // SimplifyCFG can merge identical calls and discard unknown metadata.
  // Equal call attributes survive that merge without changing the bytecode.
  call.addFnAttr(llvm::Attribute::get(call.getContext(),"ebpfos.koperation.func",std::to_string(function)));
}

inline unsigned koperationFunction(llvm::Instruction &value) {
  auto *call = llvm::dyn_cast<llvm::CallBase>(&value);
  if (auto *extract = llvm::dyn_cast<llvm::ExtractValueInst>(&value)) {
    if (extract->getNumIndices() != 1 || *extract->idx_begin() != 0) return 0;
    call = llvm::dyn_cast<llvm::CallBase>(extract->getAggregateOperand());
  }
  auto *assembly = call ? llvm::dyn_cast<llvm::InlineAsm>(call->getCalledOperand()) : nullptr;
  // Invocation identity comes from its compiler record, independently of
  // source purity. Pure arithmetic operations still need image ID rebinding.
  if (!assembly) return 0;
  auto *record = existingKoperationMetadata(*call, "ebpfos.koperation.func");
  auto *operand = record && record->getNumOperands() == 1 ?
      llvm::dyn_cast<llvm::ConstantAsMetadata>(record->getOperand(0)) : nullptr;
  auto *id = operand ? llvm::dyn_cast<llvm::ConstantInt>(operand->getValue()) : nullptr;
  unsigned durable=0;
  auto attribute=call->getFnAttr("ebpfos.koperation.func");
  if (attribute.isStringAttribute() &&
      attribute.getValueAsString().getAsInteger(10,durable))return 0;
  if (record && (!id || !id->getType()->isIntegerTy(32)))return 0;
  if (id && attribute.isStringAttribute() && id->getZExtValue()!=durable)return 0;
  return id ? id->getZExtValue():durable;
}

// emitKoperation returns the operation itself when the call has one result
// and an extract of its first element otherwise, so every reader that needs
// the call takes it through here rather than through a fixed shape.
inline llvm::CallInst *koperationOperation(llvm::Value *value) {
  auto *call = llvm::dyn_cast_or_null<llvm::CallInst>(value);
  if (call) return call;
  auto *extract = llvm::dyn_cast_or_null<llvm::ExtractValueInst>(value);
  if (!extract || extract->getNumIndices() != 1 || *extract->idx_begin() != 0) return nullptr;
  return llvm::dyn_cast<llvm::CallInst>(extract->getAggregateOperand());
}

inline std::optional<uint64_t> koperationPayload(llvm::CallBase &call) {
  auto *record=existingKoperationMetadata(call,"ebpfos.koperation.payload");
  auto *value=record && record->getNumOperands()==1?
      llvm::mdconst::dyn_extract<llvm::ConstantInt>(record->getOperand(0)):nullptr;
  auto attribute=call.getFnAttr("ebpfos.koperation.payload");
  uint64_t durable=0;
  if (attribute.isStringAttribute() && attribute.getValueAsString().getAsInteger(10,durable))return {};
  if (record && (!value || !value->getType()->isIntegerTy(64)))return {};
  if (value && attribute.isStringAttribute() && value->getZExtValue()!=durable)return {};
  if (value)return value->getZExtValue();
  if (attribute.isStringAttribute())return durable;
  return {};
}

// Compiler-emitted direct CALLs keep their actual compiled target as an
// operand, including through extraction. The result belongs to that callee,
// not to the exception annotation descriptor.
inline llvm::Function *protectedCallTarget(llvm::CallBase &call) {
  auto *branch=llvm::dyn_cast<llvm::CallBrInst>(&call);
  auto *assembly=llvm::dyn_cast<llvm::InlineAsm>(call.getCalledOperand());
  auto *record=existingKoperationMetadata(call,"ebpfos.asm.protected-call");
  if (!branch || !assembly || !assembly->hasSideEffects() || !record ||
      record->getNumOperands()!=2 || call.arg_empty()) return nullptr;
  auto *target=llvm::dyn_cast<llvm::ValueAsMetadata>(record->getOperand(0));
  auto *id=llvm::mdconst::dyn_extract<llvm::ConstantInt>(record->getOperand(1));
  auto *function=target?llvm::dyn_cast<llvm::Function>(target->getValue()):nullptr;
  if (!function || !id || !id->getType()->isIntegerTy(32) || !id->getZExtValue() ||
      call.getArgOperand(0)!=function || call.arg_size()!=function->arg_size()+1 ||
      call.getType()!=function->getReturnType()) return nullptr;
  for (unsigned i=0;i<function->arg_size();++i)
    if (call.getArgOperand(i+1)->getType()!=function->getArg(i)->getType()) return nullptr;
  return function;
}
// Retain a complete source fact for an argument-free instruction snapshot.
// Its memory clobber still orders the invocation; this marker only excludes
// writes from callback producer discovery and grants no pointer authority.
inline void describeReadOnlyKoperation(llvm::CallInst &call) {
  call.setMetadata("ebpfos.koperation.readonly", llvm::MDNode::get(call.getContext(), {}));
}
// A decoded source instruction can change machine state without accessing
// source storage, even when its proof consumes an opaque token. This changes
// no call attributes and grants no token, pointer or memory authority.
inline void describeSourceMemoryFreeKoperation(llvm::CallInst &call) {
  call.setMetadata("ebpfos.koperation.source-memory-free", llvm::MDNode::get(call.getContext(), {}));
  // SimplifyCFG can merge equal closes and discard unknown metadata. Keep
  // the same effect fact on the call, without changing memory attributes.
  call.addFnAttr(llvm::Attribute::get(call.getContext(),"ebpfos.koperation.source-memory-free","1"));
}
inline bool sourceMemoryFreeKoperation(llvm::CallBase &call) {
  auto *instruction = llvm::dyn_cast<llvm::CallInst>(&call);
  if (!instruction || call.hasOperandBundles()) return false;
  auto *source = existingKoperationMetadata(call, "ebpfos.koperation.source-memory-free");
  auto durable = call.getFnAttr("ebpfos.koperation.source-memory-free");
  if (source && source->getNumOperands()) return false;
  if (durable.isValid() && (!durable.isStringAttribute() || durable.getValueAsString()!="1")) return false;
  return (source || durable.isValid()) && koperationFunction(*instruction);
}
inline bool readOnlyKoperation(llvm::CallBase &call) {
  auto *instruction = llvm::dyn_cast<llvm::CallInst>(&call);
  if (!instruction || !call.arg_empty() || call.hasOperandBundles() ||
      !call.hasMetadataOtherThanDebugLoc()) return false;
  auto *record = existingKoperationMetadata(call, "ebpfos.koperation.readonly");
  return record && !record->getNumOperands() && koperationFunction(*instruction);
}
// Retain the decoded source instruction's fixed scalar memory footprint when
// the instruction is implemented by a single-instruction KOperation. This describes
// an access, not incoming pointer authority; callers still need the object.
inline void describeKoperationMemory(llvm::CallBase &call, unsigned argument,
                                     unsigned bytes, bool writes) {
  auto &context = call.getContext();
  call.setMetadata("ebpfos.koperation.memory", llvm::MDNode::get(context, {
      llvm::ConstantAsMetadata::get(llvm::ConstantInt::get(llvm::Type::getInt32Ty(context), argument)),
      llvm::ConstantAsMetadata::get(llvm::ConstantInt::get(llvm::Type::getInt32Ty(context), bytes)),
      llvm::ConstantAsMetadata::get(llvm::ConstantInt::get(llvm::Type::getInt1Ty(context), writes))}));
}
struct KoperationMemoryAccess { unsigned bytes; bool writes; };
inline std::optional<KoperationMemoryAccess> koperationMemoryAccess(
    llvm::CallBase &call, llvm::Use &use) {
  auto *instruction = llvm::dyn_cast<llvm::CallInst>(&call);
  auto *branch = llvm::dyn_cast<llvm::CallBrInst>(&call);
  auto *assembly = llvm::dyn_cast<llvm::InlineAsm>(call.getCalledOperand());
  auto *store = existingKoperationMetadata(call, "ebpfos.asm.protected-store");
  bool ordinaryStore = branch && assembly && assembly->hasSideEffects() &&
      store && !store->getNumOperands() && call.getType()->isVoidTy() &&
      (call.arg_size()==1 || call.arg_size()==2) && branch->getNumIndirectDests()==1;
  if ((!ordinaryStore && (!instruction || !koperationFunction(*instruction))) ||
      !call.isArgOperand(&use) || call.hasOperandBundles()) return {};
  auto *record = existingKoperationMetadata(call, "ebpfos.koperation.memory");
  if (!record || record->getNumOperands() != 3) return {};
  auto number = [&](unsigned index, unsigned bits) -> llvm::ConstantInt * {
    auto *operand = llvm::dyn_cast<llvm::ConstantAsMetadata>(record->getOperand(index));
    auto *value = operand ? llvm::dyn_cast<llvm::ConstantInt>(operand->getValue()) : nullptr;
    return value && value->getType()->isIntegerTy(bits) ? value : nullptr;
  };
  auto *argument = number(0, 32), *bytes = number(1, 32), *writes = number(2, 1);
  if (!argument || !bytes || !writes ||
      argument->getZExtValue() != call.getArgOperandNo(&use) ||
      (bytes->getZExtValue() != 1 && bytes->getZExtValue() != 2 &&
       bytes->getZExtValue() != 4 && bytes->getZExtValue() != 8) ||
      !use->getType()->isPointerTy() || use->getType()->getPointerAddressSpace()) return {};
  if (ordinaryStore && (argument->getZExtValue()!=0 || writes->isZero() ||
      (call.arg_size()==2 && !call.getArgOperand(1)->getType()->isIntegerTy(bytes->getZExtValue()*8))))
    return {};
  return KoperationMemoryAccess{unsigned(bytes->getZExtValue()), !writes->isZero()};
}
}
