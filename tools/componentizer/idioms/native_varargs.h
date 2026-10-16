// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <algorithm>

namespace ebpfos {
inline bool nativeVarargsWord(llvm::Type *type) {
  return (type->isIntegerTy() && type->getIntegerBitWidth() <= 64) ||
      (type->isPointerTy() && type->getPointerAddressSpace() == 0);
}
inline bool nativeVarargsCall(llvm::CallInst *call, llvm::Function &function) {
  using namespace llvm;
  if (!call || call->getCalledFunction() != &function ||
      call->getFunctionType() != function.getFunctionType() ||
      call->getCallingConv() != CallingConv::C || call->isMustTailCall() ||
      call->hasOperandBundles()) return false;
  for (unsigned i = 0; i < call->arg_size(); ++i) {
    if (!nativeVarargsWord(call->getArgOperand(i)->getType())) return false;
    for (auto kind : {Attribute::ByVal, Attribute::InAlloca, Attribute::Preallocated,
                      Attribute::StructRet, Attribute::Nest, Attribute::SwiftSelf,
                      Attribute::SwiftError})
      if (call->paramHasAttr(i, kind)) return false;
  }
  return true;
}
// An escaped variadic address retains its original source interface. Give
// supported direct calls their own real body before per-function extraction;
// the ordinary varargs pass can then lower its definition and declarations
// consistently. Unsupported calls and all address users still name the source
// function, with no new pointer or callback contract.
inline unsigned specializeDirectNativeVarargs(llvm::Module &module) {
  using namespace llvm;
  Triple target(module.getTargetTriple());
  if (target.getArch() != Triple::x86_64 || !target.isOSLinux() ||
      !module.getDataLayout().isLittleEndian() ||
      module.getDataLayout().getPointerSizeInBits(0) != 64) return 0;
  SmallVector<Function *> candidates;
  for (Function &function : module) if (function.isVarArg() && !function.isIntrinsic())
    candidates.push_back(&function);
  unsigned changed = 0;
  for (Function *function : candidates) {
    if (function->isDeclaration() || function->isInterposable() ||
        !(function->hasLocalLinkage() || function->isDSOLocal()) ||
        function->getCallingConv() != CallingConv::C ||
        function->hasFnAttribute(Attribute::Naked) ||
        function->hasFnAttribute(Attribute::AllocSize)) continue;
    bool supported = function->getReturnType()->isVoidTy() || nativeVarargsWord(function->getReturnType());
    for (Argument &argument : function->args()) {
      supported &= nativeVarargsWord(argument.getType());
      for (auto kind : {Attribute::ByVal, Attribute::InAlloca, Attribute::Preallocated,
                        Attribute::StructRet, Attribute::Nest, Attribute::SwiftSelf,
                        Attribute::SwiftError})
        supported &= !function->hasParamAttribute(argument.getArgNo(), kind);
    }
    for (Instruction &instruction : instructions(*function)) {
      supported &= !isa<VAArgInst>(instruction) && !instruction.getType()->isFPOrFPVectorTy();
      for (Value *operand : instruction.operands()) supported &= !operand->getType()->isFPOrFPVectorTy();
    }
    if (!supported) continue;
    bool retained = false;
    SmallVector<CallInst *> calls;
    for (User *user : function->users()) {
      auto *call = dyn_cast<CallInst>(user);
      if (nativeVarargsCall(call, *function) && !call->getMetadata("ebpfos.binding")) calls.push_back(call);
      else retained = true;
    }
    if (!retained || calls.empty()) continue;
    ValueToValueMapTy values;
    Function *copy = CloneFunction(function, values);
    copy->setName("__ebpfos_direct_varargs_" + function->getName());
    copy->setLinkage(GlobalValue::InternalLinkage);
    copy->setComdat(nullptr);
    if (auto *scope = copy->getSubprogram()) {
      auto *named = DISubprogram::getDistinct(module.getContext(), scope->getScope(),
          copy->getName(), copy->getName(), scope->getFile(), scope->getLine(), scope->getType(),
          scope->getScopeLine(), scope->getContainingType(), scope->getVirtualIndex(),
          scope->getThisAdjustment(), scope->getFlags(),
          scope->getSPFlags() | DISubprogram::SPFlagLocalToUnit, scope->getUnit(),
          scope->getTemplateParams(), scope->getDeclaration(), nullptr,
          scope->getThrownTypes(), scope->getAnnotations(), scope->getTargetFuncName());
      rebaseDebugSubprogram(*copy, named);
      if (!copy->getMetadata("ebpfos.source.value-abi") && named->getType())
        copy->setMetadata("ebpfos.source.value-abi", MDNode::get(module.getContext(), {named->getType()}));
    }
    for (Instruction &instruction : instructions(*copy))
      if (auto *call = dyn_cast<CallInst>(&instruction);
          nativeVarargsCall(call, *function) && !call->getMetadata("ebpfos.binding"))
        call->setCalledFunction(copy);
    for (CallInst *call : calls) call->setCalledFunction(copy);
    errs() << "DIRECT_NATIVE_VARARGS " << function->getName() << " -> " << copy->getName()
           << " calls=" << calls.size() << '\n';
    ++changed;
  }
  return changed;
}
// A wide memcpy load of the two offset fields loses the verifier's facts
// after a source va_arg updates only gp_offset. Keep the actual field widths
// in the final BPF IR; this copies exactly the same 24 bytes.
inline unsigned lowerVaListCopies(llvm::Module &module,
                                  llvm::SmallPtrSetImpl<llvm::Function *> &changed) {
  using namespace llvm;
  if (!Triple(module.getTargetTriple()).isBPF() ||
      module.getDataLayout().getPointerSizeInBits(0) != 64) return 0;
  auto listStorage = [](Type *type) {
    if (auto *array = dyn_cast<ArrayType>(type)) {
      if (array->getNumElements() != 1) return false;
      type = array->getElementType();
    }
    auto *record = dyn_cast<StructType>(type);
    if (!record || !record->hasName()) return false;
    StringRef name = record->getName();
    bool nativeName = name == "struct.__va_list_tag";
    if (name.consume_front("struct.__va_list_tag."))
      nativeName = !name.empty() && llvm::all_of(name, [](char c) { return c >= '0' && c <= '9'; });
    return nativeName &&
        record->getNumElements() == 4 && record->getElementType(0)->isIntegerTy(32) &&
        record->getElementType(1)->isIntegerTy(32) && record->getElementType(2)->isPointerTy() &&
        record->getElementType(3)->isPointerTy() &&
        record->getElementType(2)->getPointerAddressSpace() == 0 &&
        record->getElementType(3)->getPointerAddressSpace() == 0;
  };
  SmallVector<MemCpyInst *> copies;
  for (Function &function : module) for (Instruction &instruction : instructions(function))
    if (auto *copy = dyn_cast<MemCpyInst>(&instruction)) {
      auto *bytes = dyn_cast<ConstantInt>(copy->getLength());
      auto *destination = dyn_cast<AllocaInst>(copy->getDest()->stripPointerCasts());
      if (!destination) destination = dyn_cast<AllocaInst>(getUnderlyingObject(copy->getDest()));
      // Only the whole native list, not a subobject, volatile copy, or another
      // record of coincidentally equal size. Source and destination alignment
      // belong to the existing memcpy contract.
      int64_t offset = 0;
      Value *base = GetPointerBaseWithConstantOffset(copy->getDest(), offset, module.getDataLayout());
      if (bytes && bytes->equalsInt(24) && !copy->isVolatile() && destination &&
          base == destination && !offset && listStorage(destination->getAllocatedType())) copies.push_back(copy);
    }
  for (MemCpyInst *copy : copies) {
    changed.insert(copy->getFunction());
    IRBuilder<> builder(copy); builder.SetCurrentDebugLocation(copy->getDebugLoc());
    Value *values[4];
    const unsigned offsets[] = {0, 4, 8, 16};
    for (unsigned i = 0; i < 4; ++i) {
      auto *type = i < 2 ? static_cast<Type *>(builder.getInt32Ty()) : builder.getPtrTy();
      values[i] = builder.CreateAlignedLoad(type,
          builder.CreateConstGEP1_64(builder.getInt8Ty(), copy->getSource(), offsets[i]),
          commonAlignment(copy->getSourceAlign().valueOrOne(), offsets[i]));
    }
    for (unsigned i = 0; i < 4; ++i)
      builder.CreateAlignedStore(values[i],
          builder.CreateConstGEP1_64(builder.getInt8Ty(), copy->getDest(), offsets[i]),
          commonAlignment(copy->getDestAlign().valueOrOne(), offsets[i]));
    copy->eraseFromParent();
  }
  if (!copies.empty()) errs() << "bpf_va_list_copies lowered=" << copies.size() << '\n';
  return copies.size();
}
// Preserve the SysV x86-64 GP register area, offsets and eight-byte overflow
// slots. Pointers remain LLVM pointers in caller-owned stack storage, never
// integer address encodings. Floating and aggregate argument profiles stay
// unresolved.
// A native entry refresh selects only its disposable body clone. The normal
// source pass omits this argument and keeps its existing module-wide scope.
inline unsigned lowerNativeVarargs(llvm::Module &module,
                                  llvm::Function *selected = nullptr) {
  using namespace llvm;
  const bool isolated = selected != nullptr;
  Triple target(module.getTargetTriple());
  const auto &layout = module.getDataLayout();
  if (target.getArch() != Triple::x86_64 || !target.isOSLinux() ||
      !layout.isLittleEndian() || layout.getPointerSizeInBits(0) != 64)
    return 0;
  auto word = nativeVarargsWord;
  struct Plan {
    Function *old, *next = nullptr;
    unsigned fixed;
    SmallVector<CallInst *> calls;
    SmallVector<IntrinsicInst *> starts, ends;
    SmallVector<unsigned> registers, tail;
    StructType *storage = nullptr;
    DIType *description = nullptr;
    std::string abi;
  };
  SmallVector<Plan, 16> plans;
  for (Function &function : module) {
    if (selected && &function != selected) continue;
    if (!function.isVarArg() || function.isIntrinsic() ||
        function.getCallingConv() != CallingConv::C ||
        function.hasFnAttribute(Attribute::Naked) ||
        function.hasFnAttribute(Attribute::AllocSize)) continue;
    auto *result = function.getReturnType();
    // The argument-save ABI changes inputs only. A native pointer result
    // remains a pointer; its provenance is still checked by the verifier.
    bool supported = result->isVoidTy() || word(result);
    for (Argument &argument : function.args()) supported &= word(argument.getType());
    Plan plan{&function, nullptr, unsigned(function.arg_size()), {}, {}, {}};
    for (User *user : function.users()) {
      auto *call = dyn_cast<CallInst>(user);
      // A binding's target interface remains the source interface, even when
      // this module contains only a direct spelling of its current target.
      if (!nativeVarargsCall(call, function) || call->getMetadata("ebpfos.binding")) {
        supported = false; break;
      }
      plan.calls.push_back(call);
    }
    for (unsigned i = 0; i < function.arg_size(); ++i)
      for (auto kind : {Attribute::ByVal, Attribute::InAlloca, Attribute::Preallocated,
                        Attribute::StructRet, Attribute::Nest, Attribute::SwiftSelf,
                        Attribute::SwiftError})
        supported &= !function.hasParamAttribute(i, kind);
    for (Instruction &instruction : instructions(function)) {
      if (isa<VAArgInst>(instruction)) supported = false; // Requires source ABI expansion.
      // A standalone definition has no complete call-site profile. Keep FP
      // consumers unresolved too: their native register-save slots are not
      // supplied by this integer/pointer ABI.
      if (instruction.getType()->isFPOrFPVectorTy()) supported = false;
      for (Value *operand : instruction.operands())
        if (operand->getType()->isFPOrFPVectorTy()) supported = false;
      if (auto *intrinsic = dyn_cast<IntrinsicInst>(&instruction)) {
        if (intrinsic->getIntrinsicID() == Intrinsic::vastart) plan.starts.push_back(intrinsic);
        if (intrinsic->getIntrinsicID() == Intrinsic::vaend) plan.ends.push_back(intrinsic);
      }
    }
    // Four fixed memory pointers plus the list leave no register for a
    // separate scalar packet. Append fixed integer words to the list instead;
    // smaller pointer profiles retain the ordinary scalar-packet lowering.
    unsigned pointers = 0;
    for (Argument &argument : function.args()) pointers += argument.getType()->isPointerTy();
    if (plan.fixed >= 5 && pointers == 4) {
      for (Argument &argument : function.args()) {
        auto &indices = argument.getType()->isPointerTy() ? plan.registers : plan.tail;
        indices.push_back(argument.getArgNo());
      }
    } else for (unsigned i = 0; i < plan.fixed; ++i) plan.registers.push_back(i);
    if (supported && (!function.isDeclaration() || !plan.calls.empty()))
      plans.push_back(std::move(plan));
  }
  bool consumers = false;
  for (Function &function : module) if (!isolated && !function.isVarArg())
    for (Instruction &instruction : instructions(function))
      if (auto *intrinsic = dyn_cast<IntrinsicInst>(&instruction))
        consumers |= intrinsic->getIntrinsicID() == Intrinsic::vacopy ||
                     intrinsic->getIntrinsicID() == Intrinsic::vaend;
  if (plans.empty() && !consumers) return 0;
  LLVMContext &context = module.getContext();
  auto *i32 = Type::getInt32Ty(context), *i64 = Type::getInt64Ty(context);
  auto *pointer = PointerType::get(context, 0);
  auto *state = StructType::get(context, {i32, i32, pointer, pointer});
  if (layout.getTypeAllocSize(state) != 24) return 0;
  DIBuilder debug(module, true);
  auto *u32 = debug.createBasicType("__ebpfos_va_u32", 32, dwarf::DW_ATE_unsigned);
  auto *opaque = debug.createPointerType(nullptr, 64);
  SmallVector<Metadata *> fields;
  const char *names[] = {"gp_offset", "fp_offset", "overflow_arg_area", "reg_save_area"};
  for (unsigned i = 0; i < 4; ++i) {
    auto *type = i < 2 ? static_cast<DIType *>(u32) : static_cast<DIType *>(opaque);
    fields.push_back(debug.createMemberType(nullptr, names[i], nullptr, 0,
        i < 2 ? 32 : 64, i < 2 ? 32 : 64, layout.getStructLayout(state)->getElementOffsetInBits(i),
        DINode::FlagZero, type));
  }
  auto *record = debug.createStructType(nullptr, "__ebpfos_sysv_va_list", nullptr, 0,
      192, 64, DINode::FlagZero, nullptr, debug.getOrCreateArray(fields));
  auto *statePointer = debug.createPointerType(record, 64);
  auto attributes = [&](AttributeList old, const Plan &plan) {
    SmallVector<AttributeSet, 8> parameters;
    for (unsigned i : plan.registers) parameters.push_back(old.getParamAttrs(i));
    AttrBuilder incoming(context);
    incoming.addAttribute(Attribute::ReadOnly).addAttribute(Attribute::NoCapture);
    incoming.addAlignmentAttr(Align(8));
    parameters.push_back(AttributeSet::get(context, incoming));
    return AttributeList::get(context, old.getFnAttrs(), old.getRetAttrs(), parameters);
  };
  for (Plan &plan : plans) {
    Function *old = plan.old;
    plan.storage = state;
    plan.description = statePointer;
    plan.abi = "sysv-x86_64-gp6-overflow8";
    if (!plan.tail.empty()) {
      SmallVector<Type *> elements(state->elements());
      SmallVector<Metadata *> members(fields);
      for (unsigned i : plan.tail) {
        elements.push_back(i64);
        auto *scalar = debug.createBasicType("__ebpfos_va_fixed_word", 64, dwarf::DW_ATE_unsigned);
        uint64_t offset = (24 + (members.size() - 4) * 8) * 8;
        members.push_back(debug.createMemberType(nullptr, "fixed_" + std::to_string(i), nullptr, 0,
            64, 64, offset, DINode::FlagZero, scalar));
        plan.abi += ";" + std::to_string(i) + ":i" +
            std::to_string(old->getArg(i)->getType()->getIntegerBitWidth());
        if (old->hasParamAttribute(i, Attribute::SExt)) plan.abi += "s";
        if (old->hasParamAttribute(i, Attribute::ZExt)) plan.abi += "z";
        if (old->hasParamAttribute(i, Attribute::InReg)) plan.abi += "r";
      }
      plan.storage = StructType::get(context, elements);
      plan.description = debug.createPointerType(debug.createStructType(nullptr,
          "__ebpfos_sysv_va_fixed", nullptr, 0, layout.getTypeAllocSize(plan.storage) * 8,
          64, DINode::FlagZero, nullptr, debug.getOrCreateArray(members)), 64);
    }
    SmallVector<Type *> parameters;
    for (unsigned i : plan.registers) parameters.push_back(old->getArg(i)->getType());
    parameters.push_back(pointer);
    auto *next = Function::Create(FunctionType::get(old->getReturnType(), parameters, false),
        old->getLinkage(), old->getAddressSpace(), "", &module);
    next->copyAttributesFrom(old);
    if (auto *source = old->getMetadata("ebpfos.source.value-abi"))
      next->setMetadata("ebpfos.source.value-abi", source);
    else if (auto *scope = old->getSubprogram(); scope && scope->getType())
      next->setMetadata("ebpfos.source.value-abi", MDNode::get(context, {scope->getType()}));
    next->setAttributes(attributes(old->getAttributes(), plan));
    next->setCallingConv(old->getCallingConv()); next->takeName(old);
    next->addFnAttr("ebpfos.varargs", plan.abi);
    next->removeFnAttr(Attribute::Speculatable);
    next->removeFnAttr(Attribute::NoReturn);
    next->setMemoryEffects(old->getMemoryEffects() | MemoryEffects::argMemOnly(ModRefInfo::Ref));
    auto *incoming = next->getArg(plan.registers.size()); incoming->setName("va_state");
    if (!old->isDeclaration()) {
      next->splice(next->begin(), old);
      for (unsigned i = 0; i < plan.registers.size(); ++i) {
        auto &argument = *old->getArg(plan.registers[i]);
        auto *replacement = next->getArg(i);
        replacement->takeName(&argument); argument.replaceAllUsesWith(replacement);
      }
      if (!plan.starts.empty() || !plan.tail.empty()) {
        auto *body = &next->getEntryBlock();
        auto *entry = BasicBlock::Create(context, "va.args", next, body);
        auto *missing = BasicBlock::Create(context, "va.args.missing", next, body);
        SmallVector<AllocaInst *> allocations;
        for (Instruction &instruction : *body)
          if (auto *allocation = dyn_cast<AllocaInst>(&instruction))
            if (isa<ConstantInt>(allocation->getArraySize())) allocations.push_back(allocation);
        for (AllocaInst *allocation : allocations) allocation->moveBefore(*entry, entry->end());
        IRBuilder<> builder(entry);
        builder.CreateCondBr(builder.CreateICmpEQ(incoming, ConstantPointerNull::get(pointer)), missing, body);
        builder.SetInsertPoint(missing);
        if (next->getReturnType()->isVoidTy()) builder.CreateRetVoid();
        else builder.CreateRet(Constant::getNullValue(next->getReturnType()));
        IRBuilder<> values(&*body->getFirstInsertionPt());
        for (unsigned i = 0; i < plan.tail.size(); ++i) {
          auto *argument = old->getArg(plan.tail[i]);
          auto *bits = values.CreateAlignedLoad(i64,
              values.CreateStructGEP(plan.storage, incoming, 4 + i), Align(8));
          argument->replaceAllUsesWith(values.CreateTruncOrBitCast(bits, argument->getType()));
        }
        for (IntrinsicInst *start : plan.starts) {
          IRBuilder<> copy(start); copy.SetCurrentDebugLocation(start->getDebugLoc());
          copy.CreateMemCpy(start->getArgOperand(0), MaybeAlign(8), incoming, MaybeAlign(8), 24);
          start->eraseFromParent();
        }
      }
      for (IntrinsicInst *end : plan.ends) end->eraseFromParent();
    }
    next->setSubprogram(old->getSubprogram()); old->setSubprogram(nullptr);
    if (auto *scope = next->getSubprogram()) {
      auto signature = scope->getType() ? scope->getType()->getTypeArray() : DITypeRefArray();
      if (signature.size() >= plan.fixed + 1) {
        SmallVector<Metadata *> types;
        types.push_back(signature[0]);
        for (unsigned i : plan.registers) types.push_back(signature[i + 1]);
        types.push_back(plan.description);
        auto *type = DISubroutineType::get(context, scope->getType()->getFlags(),
            scope->getType()->getCC(), debug.getOrCreateTypeArray(types).get());
        if (!next->isDeclaration()) {
          scope->replaceType(type);
          DenseMap<DILocalVariable *, DILocalVariable *> variables;
          auto remap = [&](DILocalVariable *variable) {
            unsigned arg = variable->getArg();
            if (variable->getScope() != scope || !arg || arg > plan.fixed) return variable;
            auto position = llvm::find(plan.registers, arg - 1);
            unsigned physical = position == plan.registers.end() ? 0 : position - plan.registers.begin() + 1;
            if (physical == arg) return variable;
            auto found = variables.find(variable);
            if (found != variables.end()) return found->second;
            auto *mapped = DILocalVariable::get(context, scope, variable->getName(), variable->getFile(),
                variable->getLine(), variable->getType(), physical, variable->getFlags(),
                variable->getAlignInBits(), variable->getAnnotations());
            variables[variable] = mapped;
            return mapped;
          };
          SmallVector<Metadata *> retained;
          for (DINode *node : scope->getRetainedNodes())
            retained.push_back(isa<DILocalVariable>(node) ? remap(cast<DILocalVariable>(node)) : node);
          for (Instruction &instruction : instructions(*next)) {
            if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction))
              value->setVariable(remap(value->getVariable()));
            for (DPValue &value : instruction.getDbgValueRange()) value.setVariable(remap(value.getVariable()));
          }
          retained.push_back(debug.createParameterVariable(scope, "va_state", plan.registers.size() + 1,
              scope->getFile(), scope->getLine(), plan.description, false));
          scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
        } else {
          // Declaration scopes are uniqued; build the revised description.
          next->setSubprogram(DISubprogram::get(context, scope->getScope(), scope->getName(),
              scope->getLinkageName(), scope->getFile(), scope->getLine(), type,
              scope->getScopeLine(), scope->getContainingType(), scope->getVirtualIndex(),
              scope->getThisAdjustment(), scope->getFlags(), scope->getSPFlags(), scope->getUnit(),
              scope->getTemplateParams(), scope->getDeclaration(), nullptr,
              scope->getThrownTypes(), scope->getAnnotations(), scope->getTargetFuncName()));
        }
      }
    }
    plan.next = next;
    errs() << "native_varargs " << next->getName() << " fixed=" << plan.fixed
           << " calls=" << plan.calls.size() << " starts=" << plan.starts.size() << '\n';
    old->replaceAllUsesWith(next);
  }
  unsigned calls = 0;
  for (Plan &plan : plans) {
    for (CallInst *old : plan.calls) {
      IRBuilder<> allocation(&*old->getFunction()->getEntryBlock().getFirstInsertionPt());
      unsigned firstOverflow = std::max(plan.fixed, 6U);
      SmallVector<Type *> registers, slots;
      for (unsigned i = 0; i < 6; ++i)
        registers.push_back(i < old->arg_size() && old->getArgOperand(i)->getType()->isPointerTy()
            ? static_cast<Type *>(pointer) : i64);
      // This ABI admits only integer/pointer call profiles and no FP
      // consumers. SysV GP arguments occupy offsets 0..47; overflow starts
      // when gp_offset reaches 48. Do not reserve 128 never-supplied FP bytes
      // in every caller's stack frame. Keep the native offsets and va_list
      // representation, including fp_offset, unchanged.
      auto *registerType = StructType::get(context, registers);
      auto *saved = allocation.CreateAlloca(registerType, nullptr, "va.registers"); saved->setAlignment(Align(8));
      for (unsigned i = firstOverflow; i < old->arg_size(); ++i)
        slots.push_back(old->getArgOperand(i)->getType()->isPointerTy() ? static_cast<Type *>(pointer) : i64);
      if (slots.empty()) slots.push_back(i64); // Stable non-dereferenced address for zero varargs.
      auto *areaType = StructType::get(context, slots);
      auto *area = allocation.CreateAlloca(areaType, nullptr, "va.overflow"); area->setAlignment(Align(8));
      auto *list = allocation.CreateAlloca(plan.storage, nullptr, "va.list"); list->setAlignment(Align(8));
      IRBuilder<> builder(old); builder.SetCurrentDebugLocation(old->getDebugLoc());
      // These are the source call's argument-save areas, not objects with
      // function-wide lifetimes. A va_list cannot be used after its variadic
      // invocation returns. End all three lifetimes together, so LLVM's stack
      // coloring can reuse slots across sequential calls (and loop iterations)
      // without sharing storage across live calls or recursive frames.
      auto *savedBytes = builder.getInt64(layout.getTypeAllocSize(registerType));
      auto *areaBytes = builder.getInt64(layout.getTypeAllocSize(areaType));
      auto *listBytes = builder.getInt64(layout.getTypeAllocSize(plan.storage));
      builder.CreateLifetimeStart(saved, savedBytes);
      builder.CreateLifetimeStart(area, areaBytes);
      builder.CreateLifetimeStart(list, listBytes);
      auto slotValue = [&](unsigned index) -> Value * {
        Value *value = old->getArgOperand(index);
        if (value->getType()->isPointerTy()) return value;
        return old->paramHasAttr(index, Attribute::SExt) ? builder.CreateSExtOrTrunc(value, i64)
                                                       : builder.CreateZExtOrTrunc(value, i64);
      };
      for (unsigned i = 0; i < std::min(unsigned(old->arg_size()), 6U); ++i) {
        builder.CreateAlignedStore(slotValue(i), builder.CreateStructGEP(registerType, saved, i), Align(8));
      }
      for (unsigned i = firstOverflow; i < old->arg_size(); ++i) {
        builder.CreateAlignedStore(slotValue(i), builder.CreateStructGEP(areaType, area, i - firstOverflow), Align(8));
      }
      builder.CreateAlignedStore(builder.getInt32(std::min(plan.fixed, 6U) * 8), builder.CreateStructGEP(plan.storage, list, 0), Align(4));
      builder.CreateAlignedStore(builder.getInt32(48), builder.CreateStructGEP(plan.storage, list, 1), Align(4));
      builder.CreateAlignedStore(area, builder.CreateStructGEP(plan.storage, list, 2), Align(8));
      builder.CreateAlignedStore(saved, builder.CreateStructGEP(plan.storage, list, 3), Align(8));
      for (unsigned i = 0; i < plan.tail.size(); ++i)
        builder.CreateAlignedStore(slotValue(plan.tail[i]),
            builder.CreateStructGEP(plan.storage, list, 4 + i), Align(8));
      SmallVector<Value *> arguments;
      for (unsigned i : plan.registers) arguments.push_back(old->getArgOperand(i));
      arguments.push_back(list);
      auto *next = builder.CreateCall(plan.next, arguments);
      next->setCallingConv(old->getCallingConv());
      next->setAttributes(attributes(old->getAttributes(), plan));
      next->addFnAttr(Attribute::get(context, "ebpfos.varargs", plan.abi));
      next->setMemoryEffects(old->getMemoryEffects() | MemoryEffects::argMemOnly(ModRefInfo::Ref));
      next->copyMetadata(*old); next->takeName(old);
      builder.CreateLifetimeEnd(list, listBytes);
      builder.CreateLifetimeEnd(area, areaBytes);
      builder.CreateLifetimeEnd(saved, savedBytes);
      old->replaceAllUsesWith(next); old->eraseFromParent(); ++calls;
    }
    plan.old->eraseFromParent();
  }
  // va_copy and va_end retain the native SysV list representation in ordinary
  // nonvariadic consumers too. They need no BPF backend varargs instruction.
  SmallVector<IntrinsicInst *> copies, ends;
  for (Function &function : module) if (!function.isVarArg() &&
      (!isolated || llvm::any_of(plans, [&](const Plan &plan) { return plan.next == &function; })))
    for (Instruction &instruction : instructions(function))
    if (auto *intrinsic = dyn_cast<IntrinsicInst>(&instruction)) {
      if (intrinsic->getIntrinsicID() == Intrinsic::vacopy) copies.push_back(intrinsic);
      if (intrinsic->getIntrinsicID() == Intrinsic::vaend) ends.push_back(intrinsic);
    }
  for (IntrinsicInst *copy : copies) {
    IRBuilder<> builder(copy); builder.SetCurrentDebugLocation(copy->getDebugLoc());
    builder.CreateMemCpy(copy->getArgOperand(0), MaybeAlign(8), copy->getArgOperand(1), MaybeAlign(8), 24);
    copy->eraseFromParent();
  }
  for (IntrinsicInst *end : ends) end->eraseFromParent();
  debug.finalize();
  if (verifyModule(module, &errs())) report_fatal_error("invalid native varargs lowering");
  errs() << "NATIVE_VARARGS functions=" << plans.size() << " calls=" << calls
         << " copies=" << copies.size() << '\n';
  return plans.size() + copies.size() + ends.size();
}
} // namespace ebpfos
