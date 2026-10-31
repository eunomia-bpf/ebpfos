// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/CaptureTracking.h"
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
// interface. Observed inputs permit bounded scalar reads and private local
// stores; unobserved inputs follow the zero-input case, excluding opaque
// machine/frame reads.
// Missing facts withhold this annotation; they never prevent compilation.
inline unsigned inferNativeMemoryContracts(llvm::Module &module,bool variadicOnly=false) {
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
  // A summary is derived from a complete definition, never from a declaration
  // tag. Reverse call edges revisit callers when a callee becomes available;
  // recursive or opaque closures receive no inferred fact.
  struct Interface {
    SmallVector<uint64_t, 8> bounds;
    SmallVector<bool, 8> unused;
  };
  DenseMap<Function *, Interface> summaries;
  SmallVector<Function *, 64> pending;
  SmallPtrSet<Function *, 32> queued;
  for (Function &function : module) {
    pending.push_back(&function);
    queued.insert(&function);
  }
  while (!pending.empty()) {
    Function &function = *pending.pop_back_val();
    queued.erase(&function);
    if (summaries.contains(&function)) continue;
    auto *scope = function.getSubprogram();
    if (!function.hasExactDefinition() || function.hasPersonalityFn() ||
        function.getCallingConv() != CallingConv::C ||
        !scope || !scope->getType() ||
        !(function.getReturnType()->isVoidTy() ||
          (function.getReturnType()->isIntegerTy() &&
           function.getReturnType()->getIntegerBitWidth() <= 64)))
      continue;
    auto types = scope->getType()->getTypeArray();
    if (types.size() != function.arg_size() + 1 + unsigned(function.isVarArg()) ||
        (function.isVarArg() && types[types.size()-1])) continue;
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
    // LLVM's capture traversal also treats a volatile address operand as
    // captured. Here its actual load/store is separately checked below:
    // accessing a private cell does not publish that cell's address.
    struct PrivateCapture : CaptureTracker {
      bool escaped = false;
      void tooManyUses() override { escaped = true; }
      bool captured(const Use *use) override {
        if (auto *load = dyn_cast<LoadInst>(use->getUser()))
          if (load->isVolatile() && !load->isAtomic() &&
              use->getOperandNo() == LoadInst::getPointerOperandIndex()) return false;
        if (auto *store = dyn_cast<StoreInst>(use->getUser()))
          if (store->isVolatile() && !store->isAtomic() &&
              use->getOperandNo() == StoreInst::getPointerOperandIndex()) return false;
        escaped = true;
        return true;
      }
    };
    SmallDenseMap<const AllocaInst *, bool, 8> privateObjects;
    auto withinPrivate = [&](Value *pointer, uint64_t bytes) {
      int64_t offset = 0;
      auto *base = GetPointerBaseWithConstantOffset(pointer, offset, module.getDataLayout());
      auto *allocation = dyn_cast<AllocaInst>(base);
      if (!allocation || allocation->getFunction() != &function ||
          !allocation->isStaticAlloca() || allocation->getAddressSpace() || offset < 0) return false;
      auto [entry, inserted] = privateObjects.try_emplace(allocation, false);
      if (inserted) {
        PrivateCapture capture;
        PointerMayBeCaptured(allocation, &capture);
        entry->second = !capture.escaped;
      }
      if (!entry->second) return false;
      auto *count = dyn_cast<ConstantInt>(allocation->getArraySize());
      auto size = module.getDataLayout().getTypeAllocSize(allocation->getAllocatedType());
      if (!count || count->getValue().getActiveBits() > 64 || size.isScalable() ||
          (size.getFixedValue() && count->getZExtValue() > UINT64_MAX / size.getFixedValue()))
        return false;
      uint64_t extent = size.getFixedValue() * count->getZExtValue();
      return uint64_t(offset) <= extent && bytes <= extent - uint64_t(offset);
    };
    auto withinInput = [&](Value *pointer, uint64_t bytes) {
      int64_t offset = 0;
      auto *base = GetPointerBaseWithConstantOffset(pointer, offset, module.getDataLayout());
      auto *argument = dyn_cast<Argument>(base);
      return withinPrivate(pointer, bytes) ||
          (argument && argument->getParent() == &function && offset >= 0 &&
           uint64_t(offset) <= bounds[argument->getArgNo()] &&
           bytes <= bounds[argument->getArgNo()] - uint64_t(offset));
    };
    auto supportedCall = [&](CallBase &call) {
      auto *target = call.getCalledFunction();
      if (!target) return false; // Includes inline assembly and indirect calls.
      if (target->isIntrinsic()) {
        if (target->getIntrinsicID() == Intrinsic::lifetime_start ||
            target->getIntrinsicID() == Intrinsic::lifetime_end)
          return unusedInputs || withinPrivate(call.getArgOperand(1), 0);
        return call.doesNotAccessMemory() && !call.getType()->isPointerTy() &&
            isSafeToSpeculativelyExecute(&call);
      }
      auto found = summaries.find(target);
      if (found == summaries.end() ||
          !isa<CallInst>(call) || call.hasOperandBundles() ||
          call.getCallingConv() != CallingConv::C ||
          call.getFunctionType() != target->getFunctionType()) return false;
      const auto &callee = found->second;
      for (unsigned i = 0; i < call.arg_size(); ++i) {
        // ABI storage attributes can create hidden memory uses independently
        // of the ordinary scalar/pointer operand and target's parameter type.
        auto attrs = call.getAttributes().getParamAttrs(i);
        if (attrs.hasAttribute(Attribute::ByVal) || attrs.hasAttribute(Attribute::StructRet) ||
            attrs.hasAttribute(Attribute::InAlloca) || attrs.hasAttribute(Attribute::Preallocated) ||
            attrs.hasAttribute(Attribute::ByRef) || attrs.hasAttribute(Attribute::Nest) ||
            attrs.hasAttribute(Attribute::InReg) || attrs.hasAttribute(Attribute::SwiftSelf) ||
            attrs.hasAttribute(Attribute::SwiftError) || attrs.hasAttribute(Attribute::SwiftAsync))
          return false;
        // Every summarized variadic definition has passed this same complete
        // footprint proof. It cannot materialize or inspect its anonymous list.
        if(i>=callee.unused.size()) {
          if(!target->isVarArg())return false;
          continue;
        }
        if (!callee.unused[i] && call.getArgOperand(i)->getType()->isPointerTy() &&
            !withinInput(call.getArgOperand(i), callee.bounds[i])) return false;
      }
      return true;
    };
    if (unusedInputs) for (Instruction &instruction : instructions(function)) {
      if(isa<VAArgInst>(instruction)) {valid=false;break;}
      auto *call = dyn_cast<CallBase>(&instruction);
      if (call && !isa<DbgInfoIntrinsic>(call) && !supportedCall(*call)) {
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
        uint64_t bytes = module.getDataLayout().getTypeStoreSize(load->getType());
        if (!withinInput(load->getPointerOperand(), bytes)) { valid = false; break; }
      } else if (auto *store = dyn_cast<StoreInst>(&instruction)) {
        auto *type = store->getValueOperand()->getType();
        if (store->isAtomic() || !type->isIntegerTy() ||
            type->getIntegerBitWidth() > 64 ||
            !withinPrivate(store->getPointerOperand(), module.getDataLayout().getTypeStoreSize(type))) {
          valid = false; break;
        }
      } else if (auto *call = dyn_cast<CallBase>(&instruction)) {
        if (!supportedCall(*call)) { valid = false; break; }
      } else if (instruction.mayReadOrWriteMemory() || isa<PtrToIntInst>(instruction) ||
                 isa<IntToPtrInst>(instruction) || isa<AddrSpaceCastInst>(instruction) ||
                 isa<FenceInst>(instruction)) { valid = false; break; }
    }
    if (!valid) continue;
    Interface summary;
    summary.bounds = std::move(bounds);
    for (Argument &argument : function.args()) summary.unused.push_back(argument.use_empty());
    summaries[&function] = std::move(summary);
    for (User *user : function.users())
      if (auto *call = dyn_cast<CallBase>(user))
        if (call->getCalledFunction() == &function &&
            !summaries.contains(call->getFunction()) && queued.insert(call->getFunction()).second)
          pending.push_back(call->getFunction());
  }
  unsigned changed = 0;
  // Emit only after analysis, so one inferred tag cannot become an assumption
  // while deriving another. Module order makes metadata emission deterministic.
  for (Function &function : module) {
    if (!summaries.contains(&function) || (variadicOnly && !function.isVarArg())) continue;
    auto *scope = function.getSubprogram();
    SmallVector<Metadata *, 4> tags;
    tags.push_back(MDTuple::get(module.getContext(), {
        MDString::get(module.getContext(), "btf_decl_tag"),
        MDString::get(module.getContext(), "native:memory_contract")}));
    if(function.isVarArg())tags.push_back(MDTuple::get(module.getContext(), {
        MDString::get(module.getContext(), "btf_decl_tag"),
        MDString::get(module.getContext(), "native:variadic_tail_unused")}));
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
