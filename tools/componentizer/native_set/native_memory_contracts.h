// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/Module.h"

namespace ebpfos::native_set {
inline void describeUnusedNativeAddresses(llvm::Function &function) {
  using namespace llvm;
  if (none_of(function.args(), [](const Argument &argument) {
        return argument.getType()->isPointerTy() && argument.use_empty();
      })) return;
  auto *scope = function.getSubprogram();
  auto signature = scope->getType()->getTypeArray();
  SmallPtrSet<DILocalVariable *, 16> variables;
  auto collect = [&](DILocalVariable *variable) {
    if (variable->getScope() == scope && variable->isParameter()) variables.insert(variable);
  };
  for (auto *node : scope->getRetainedNodes())
    if (auto *variable = dyn_cast<DILocalVariable>(node)) collect(variable);
  for (Instruction &instruction : instructions(function)) {
    if (auto *debug = dyn_cast<DbgVariableIntrinsic>(&instruction)) collect(debug->getVariable());
    for (DPValue &debug : instruction.getDbgValueRange()) collect(debug.getVariable());
  }
  DenseMap<DILocalVariable *, DILocalVariable *> replacements;
  SmallVector<Metadata *, 8> retained;
  auto &context = function.getContext();
  auto *tag = MDTuple::get(context, {MDString::get(context, "btf_decl_tag"),
                                   MDString::get(context, "arg:address")});
  for (Argument &argument : function.args()) {
    if (!argument.getType()->isPointerTy() || !argument.use_empty()) continue;
    unsigned index = argument.getArgNo() + 1;
    bool found = false;
    for (auto *variable : variables) if (variable->getArg() == index) {
      replacements[variable] = DILocalVariable::get(context, scope, variable->getName(),
          variable->getFile(), variable->getLine(), variable->getType(), index,
          variable->getFlags(), variable->getAlignInBits(), MDTuple::get(context, {tag}));
      found = true;
    }
    if (!found) retained.push_back(DILocalVariable::get(context, scope, "unused_native_address",
        scope->getFile(), scope->getLine(), signature[index], index,
        DINode::FlagArtificial, 0, MDTuple::get(context, {tag})));
  }
  SmallPtrSet<DILocalVariable *, 16> included;
  for (auto *node : scope->getRetainedNodes()) {
    auto *variable = dyn_cast<DILocalVariable>(node);
    auto *replacement = replacements.lookup(variable);
    retained.push_back(replacement ? replacement : node);
    if (variable) included.insert(variable);
  }
  for (auto [original, replacement] : replacements)
    if (!included.contains(original)) retained.push_back(replacement);
  scope->replaceRetainedNodes(MDTuple::get(context, retained));
  for (Instruction &instruction : instructions(function)) {
    if (auto *debug = dyn_cast<DbgVariableIntrinsic>(&instruction))
      if (auto *replacement = replacements.lookup(debug->getVariable())) debug->setVariable(replacement);
    for (DPValue &debug : instruction.getDbgValueRange())
      if (auto *replacement = replacements.lookup(debug.getVariable())) debug.setVariable(replacement);
  }
}
// A provider, rather than its caller, describes the complete native memory
// interface. Observed inputs permit only bounded scalar reads; unobserved
// inputs follow the zero-input case, excluding opaque machine/frame reads.
// Missing facts withhold this annotation; they never prevent compilation.
inline unsigned inferNativeMemoryContracts(llvm::Module &module) {
  using namespace llvm;
  if (StringRef(module.getTargetTriple()).starts_with("bpf")) return 0;
  auto unqualified = [](DIType *type) {
    while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
      if (!derived->getAnnotations().empty()) return static_cast<DIType *>(nullptr);
      auto tag = derived->getTag();
      if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
          tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type)
        break;
      type = derived->getBaseType();
    }
    if (auto *record = dyn_cast_or_null<DICompositeType>(type))
      if (!record->getAnnotations().empty()) return static_cast<DIType *>(nullptr);
    return type;
  };
  unsigned changed = 0;
  for (Function &function : module) {
    auto *scope = function.getSubprogram();
    if (function.isDeclaration() || function.isVarArg() || function.hasPersonalityFn() ||
        function.getCallingConv() != CallingConv::C ||
        !scope || !scope->getType() ||
        !(function.getReturnType()->isVoidTy() ||
          (function.getReturnType()->isIntegerTy() &&
           function.getReturnType()->getIntegerBitWidth() <= 64)))
      continue;
    auto types = scope->getType()->getTypeArray();
    if (types.size() != function.arg_size() + 1) continue;
    SmallVector<Metadata *, 4> tags;
    // LLVM annotations contain tuples, not DINodes. Preserve every explicit
    // provider protocol rather than iterating or replacing those annotations.
    bool existing = !scope->getAnnotations().empty();
    auto explicitArgument = [](const DILocalVariable *variable) {
      // Stock kfunc parameter-name roles can replace the ordinary pointee
      // extent (for example a following __sz count). Do not infer a nominal
      // object contract while retaining a different explicit call contract.
      return variable->isParameter() && (!variable->getAnnotations().empty() ||
                                        variable->getName().contains("__"));
    };
    for (auto *node : scope->getRetainedNodes())
      if (auto *variable = dyn_cast<DILocalVariable>(node))
        existing |= explicitArgument(variable);
    for (Instruction &instruction : instructions(function)) {
      if (auto *debug = dyn_cast<DbgVariableIntrinsic>(&instruction))
        existing |= explicitArgument(debug->getVariable());
      for (DPValue &value : instruction.getDbgValueRange())
        existing |= explicitArgument(value.getVariable());
    }
    if (existing) continue;
    bool unusedInputs = !function.arg_empty();
    for (Argument &argument : function.args()) unusedInputs &= argument.use_empty();
    bool valid = true;
    SmallVector<uint64_t, 8> bounds;
    for (Argument &argument : function.args()) {
      auto *type = argument.getType();
      uint64_t size = 0;
      if (type->isPointerTy() && !type->getPointerAddressSpace()) {
        auto *pointer = dyn_cast_or_null<DIDerivedType>(unqualified(types[argument.getArgNo()+1]));
        auto *declaredPointee = pointer && pointer->getTag() == dwarf::DW_TAG_pointer_type ?
            pointer->getBaseType() : nullptr;
        auto *pointee = pointer && pointer->getTag() == dwarf::DW_TAG_pointer_type ?
            unqualified(declaredPointee) : nullptr;
        if (!pointer || pointer->getTag() != dwarf::DW_TAG_pointer_type ||
            (declaredPointee && !pointee))
          valid = false;
        else if (!argument.use_empty() && (!pointee || !pointee->getSizeInBits() || pointee->getSizeInBits() % 8))
          valid = false;
        else if (pointee) size = pointee->getSizeInBits() / 8;
      } else if (!type->isIntegerTy() || type->getIntegerBitWidth() > 64) valid = false;
      if (argument.hasByValAttr() || argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
          argument.hasPreallocatedAttr() || argument.hasAttribute(Attribute::ByRef) ||
          argument.hasAttribute(Attribute::Nest) || argument.hasAttribute(Attribute::InReg) ||
          argument.hasAttribute(Attribute::SwiftSelf) || argument.hasAttribute(Attribute::SwiftError) ||
          argument.hasAttribute(Attribute::SwiftAsync))
        valid = false;
      bounds.push_back(size);
    }
    if (!valid) continue;
    if (unusedInputs) for (Instruction &instruction : instructions(function)) {
      auto *call = dyn_cast<CallBase>(&instruction);
      if (!call || isa<DbgInfoIntrinsic>(call)) continue;
      auto *target = call->getCalledFunction();
      // Inline assembly and introspection intrinsics can observe incoming
      // ABI registers or stack arguments without an SSA argument use.
      if (!target || !target->isIntrinsic() || (target->isIntrinsic() &&
          target->getIntrinsicID() != Intrinsic::lifetime_start &&
          target->getIntrinsicID() != Intrinsic::lifetime_end &&
          (!call->doesNotAccessMemory() || call->getType()->isPointerTy() ||
           !isSafeToSpeculativelyExecute(call)))) {
        valid = false; break;
      }
    }
    if (!valid) continue;
    // With no observed inputs, the memory interface is the same as the
    // already-supported zero-input Native ABI. Body and implicit context
    // effects retain their existing C/D assumptions and resource checks.
    if (!unusedInputs) for (Instruction &instruction : instructions(function)) {
      if (isa<DbgInfoIntrinsic>(instruction)) continue;
      if (auto *load = dyn_cast<LoadInst>(&instruction)) {
        if (load->isAtomic() || !load->getType()->isIntegerTy() ||
            load->getType()->getIntegerBitWidth() > 64) { valid = false; break; }
        int64_t offset = 0;
        auto *base = GetPointerBaseWithConstantOffset(load->getPointerOperand(), offset,
                                                     module.getDataLayout());
        auto *argument = dyn_cast<Argument>(base);
        uint64_t bytes = module.getDataLayout().getTypeStoreSize(load->getType());
        if (!argument || argument->getParent() != &function || offset < 0 ||
            uint64_t(offset) > bounds[argument->getArgNo()] ||
            bytes > bounds[argument->getArgNo()] - uint64_t(offset)) {
          valid = false; break;
        }
      } else if (auto *call = dyn_cast<CallBase>(&instruction)) {
        // Only LLVM intrinsics with no memory or exceptional effect qualify.
        if (!call->getCalledFunction() || !call->getCalledFunction()->isIntrinsic() ||
            !call->doesNotAccessMemory() || !isSafeToSpeculativelyExecute(call)) {
          valid = false; break;
        }
      } else if (instruction.mayReadOrWriteMemory() || isa<PtrToIntInst>(instruction) ||
                 isa<IntToPtrInst>(instruction) || isa<AddrSpaceCastInst>(instruction) ||
                 isa<FenceInst>(instruction)) { valid = false; break; }
    }
    if (!valid) continue;
    tags.push_back(MDTuple::get(module.getContext(), {
        MDString::get(module.getContext(), "btf_decl_tag"),
        MDString::get(module.getContext(), "native:memory_contract")}));
    auto *next = DISubprogram::getDistinct(module.getContext(), scope->getScope(),
        scope->getName(), scope->getLinkageName(), scope->getFile(), scope->getLine(),
        scope->getType(), scope->getScopeLine(), scope->getContainingType(),
        scope->getVirtualIndex(), scope->getThisAdjustment(), scope->getFlags(),
        scope->getSPFlags(), scope->getUnit(), scope->getTemplateParams(),
        scope->getDeclaration(), nullptr, scope->getThrownTypes(),
        MDTuple::get(module.getContext(), tags), scope->getTargetFuncName());
    rebaseDebugSubprogram(function, next);
    describeUnusedNativeAddresses(function);
    ++changed;
  }
  return changed;
}
} // namespace ebpfos::native_set
