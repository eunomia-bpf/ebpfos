// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../component_link/parameter_debug.h"
#include "../debug_linkage.h"
#include "llvm/IR/IRBuilder.h"

namespace ebpfos {
// An explicit integral-pointer observation needs the pointer's bits, not a
// pointer register. Recover that physical value ABI before argument packing.
// Executable uses must already be ptrtoint, or the input is entirely unused.
// Unused inputs become zero words, never pointer bits. Memory operations,
// pointer forwarding/returns and escaped callable interfaces remain unchanged.
inline unsigned lowerAddressValueArguments(llvm::Module &module, bool describeOnly = false) {
  using namespace llvm;
  const auto &layout = module.getDataLayout();
  if (layout.getPointerSizeInBits(0) != 64 || layout.isNonIntegralAddressSpace(0)) return 0;
  SmallVector<Function *, 16> functions;
  for (Function &function : module) functions.push_back(&function);
  unsigned changed = 0;
  for (Function *old : functions) {
    if ((describeOnly && old->isDeclaration()) || old->isVarArg() || old->arg_size() <= 5 ||
        old->hasFnAttribute(Attribute::Naked) || old->hasFnAttribute(Attribute::AllocSize)) continue;
    auto *result = old->getReturnType();
    if (!result->isVoidTy() && (!result->isIntegerTy() || result->getIntegerBitWidth() > 64)) continue;
    // A musttail site constrains its enclosing callable's prototype too.
    if (llvm::any_of(instructions(*old), [](Instruction &instruction) {
          auto *call = dyn_cast<CallBase>(&instruction);
          return call && call->isMustTailCall();
        })) continue;
    unsigned pointers = 0;
    for (Argument &argument : old->args()) pointers += argument.getType()->isPointerTy();
    if (pointers <= 4) continue;
    auto *scope = old->getSubprogram();
    if (!scope || !scope->getType() || scope->getType()->getTypeArray().size() != old->arg_size() + 1) continue;
    SmallVector<CallInst *, 8> callers;
    bool unsupported = false;
    for (User *user : old->users()) {
      auto *call = dyn_cast<CallInst>(user);
      if (!call || call->getCalledFunction() != old ||
          call->getFunctionType() != old->getFunctionType() ||
          call->isMustTailCall() || call->hasOperandBundles()) { unsupported = true; break; }
      callers.push_back(call);
    }
    if (unsupported && !describeOnly) continue;
    SmallVector<unsigned, 8> selected;
    SmallVector<unsigned, 8> discarded;
    auto signature = scope->getType()->getTypeArray();
    for (Argument &argument : old->args()) {
      if (!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace()) continue;
      bool eligible = true, observed = false;
      bool unused = llvm::all_of(argument.users(), [](User *user) {
        return isa<DbgVariableIntrinsic>(user);
      });
      auto descriptor = old->getAttributes().getParamAttr(argument.getArgNo(), "ebpfos.address.value");
      bool discard = descriptor.isStringAttribute() && descriptor.getValueAsString() == "unused";
      bool described = descriptor.isStringAttribute() &&
          (descriptor.getValueAsString() == "i64" || discard);
      if (old->isDeclaration() && !described) continue;
      if (old->isDeclaration()) unused = discard;
      // Pointer promises and special ABI slots cannot become scalar promises.
      // Keep only noundef on the new integer; readonly/nocapture describe the
      // original pointer's unused memory capability and do not affect its bits.
      // Nonnull is likewise irrelevant when the pointer itself is unused.
      auto ordinary = [&](AttributeSet attributes) {
        return llvm::all_of(attributes, [&](Attribute attribute) {
          if (attribute.isStringAttribute())
            return attribute.getKindAsString() == "ebpfos.btf.pointee" ||
                attribute.getKindAsString() == "ebpfos.address.value";
          return !attribute.isStringAttribute() && attribute.isEnumAttribute() &&
              (attribute.getKindAsEnum() == Attribute::NoUndef ||
               attribute.getKindAsEnum() == Attribute::ReadOnly ||
               attribute.getKindAsEnum() == Attribute::ReadNone ||
               attribute.getKindAsEnum() == Attribute::NoCapture ||
               (unused && attribute.getKindAsEnum() == Attribute::NonNull));
        });
      };
      eligible &= ordinary(old->getAttributes().getParamAttrs(argument.getArgNo()));
      for (CallInst *call : callers)
        eligible &= ordinary(call->getAttributes().getParamAttrs(argument.getArgNo()));
      auto *source = dyn_cast_or_null<DIType>(signature[argument.getArgNo() + 1]);
      SmallPtrSet<DIType *, 8> seen;
      while (auto *derived = dyn_cast_or_null<DIDerivedType>(source)) {
        if (!seen.insert(source).second || !derived->getAnnotations().empty()) { eligible = false; break; }
        auto tag = derived->getTag();
        if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
            tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type) break;
        source = derived->getBaseType();
      }
      auto *pointer = dyn_cast_or_null<DIDerivedType>(source);
      eligible &= pointer && pointer->getTag() == dwarf::DW_TAG_pointer_type &&
          pointer->getSizeInBits() == 64 && pointer->getAnnotations().empty();
      auto inspect = [&](DILocalVariable *variable) {
        if (variable->getScope() != scope || variable->getArg() != argument.getArgNo() + 1) return;
        eligible &= variable->getType() == signature[argument.getArgNo() + 1];
        auto *annotations = variable->getAnnotations().get();
        if (!annotations) return;
        for (const MDOperand &metadata : annotations->operands()) {
          auto *annotation = dyn_cast_or_null<MDNode>(metadata.get());
          auto *kind = annotation && annotation->getNumOperands() == 2 ?
              dyn_cast<MDString>(annotation->getOperand(0)) : nullptr;
          auto *value = kind ? dyn_cast<MDString>(annotation->getOperand(1)) : nullptr;
          // Type recovery gives unused formals zero-extent untrusted memory.
          // Dropping this unused capability cannot authorize a memory access.
          eligible &= unused && kind && value && kind->getString() == "btf_decl_tag" &&
              value->getString() == "arg:untrusted";
        }
      };
      for (DINode *node : scope->getRetainedNodes())
        if (auto *variable = dyn_cast<DILocalVariable>(node)) inspect(variable);
      for (User *user : argument.users()) {
        if (auto *value = dyn_cast<DbgVariableIntrinsic>(user)) { inspect(value->getVariable()); continue; }
        auto *conversion = dyn_cast<PtrToIntInst>(user);
        eligible &= conversion && conversion->getType()->isIntegerTy() &&
            conversion->getType()->getIntegerBitWidth() <= 64;
        observed |= conversion != nullptr;
      }
      for (Instruction &instruction : instructions(*old)) {
        if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction)) inspect(value->getVariable());
        for (DPValue &value : instruction.getDbgValueRange()) inspect(value.getVariable());
      }
      if (eligible && (unused || observed || (old->isDeclaration() && described))) {
        selected.push_back(argument.getArgNo());
        if (unused) discarded.push_back(argument.getArgNo());
      }
    }
    if (selected.empty() || pointers - selected.size() > 4) continue;
    if (describeOnly) {
      // A callback table still has its C prototype during binding analysis.
      // Carry the proven value requirement through extraction; each real
      // body is checked again, and declarations use that same physical ABI.
      for (unsigned index : selected) old->addParamAttr(index,
          Attribute::get(module.getContext(), "ebpfos.address.value",
              is_contained(discarded, index) ? "unused" : "i64"));
      if (!old->getMetadata("ebpfos.source.value-abi"))
        old->setMetadata("ebpfos.source.value-abi", MDNode::get(module.getContext(), {scope->getType()}));
      changed += selected.size(); continue;
    }
    SmallVector<Type *, 8> types;
    auto reducedAttributes = [&](AttributeList original) {
      SmallVector<AttributeSet, 8> parameters;
      for (Argument &argument : old->args()) {
        auto source = original.getParamAttrs(argument.getArgNo());
        if (is_contained(selected, argument.getArgNo())) {
          AttrBuilder bits(module.getContext());
          if (source.hasAttribute(Attribute::NoUndef)) bits.addAttribute(Attribute::NoUndef);
          source = AttributeSet::get(module.getContext(), bits);
        }
        parameters.push_back(source);
      }
      return AttributeList::get(module.getContext(), original.getFnAttrs(), original.getRetAttrs(), parameters);
    };
    for (Argument &argument : old->args())
      types.push_back(is_contained(selected, argument.getArgNo()) ? Type::getInt64Ty(module.getContext()) : argument.getType());
    auto *next = Function::Create(FunctionType::get(result, types, false), old->getLinkage(),
        old->getAddressSpace(), "", &module);
    next->copyAttributesFrom(old); next->setAttributes(reducedAttributes(old->getAttributes()));
    next->setCallingConv(old->getCallingConv());
    next->setMetadata("ebpfos.source.value-abi", old->getMetadata("ebpfos.source.value-abi") ?
        old->getMetadata("ebpfos.source.value-abi") : MDNode::get(module.getContext(), {scope->getType()}));
    next->takeName(old); next->splice(next->begin(), old);
    for (Argument &argument : old->args()) {
      auto *replacement = next->getArg(argument.getArgNo()); replacement->takeName(&argument);
      if (!is_contained(selected, argument.getArgNo())) { argument.replaceAllUsesWith(replacement); continue; }
      SmallVector<PtrToIntInst *, 8> conversions;
      for (User *user : argument.users()) if (auto *conversion = dyn_cast<PtrToIntInst>(user)) conversions.push_back(conversion);
      for (PtrToIntInst *conversion : conversions) {
        IRBuilder<> builder(conversion); builder.SetCurrentDebugLocation(conversion->getDebugLoc());
        conversion->replaceAllUsesWith(builder.CreateZExtOrTrunc(replacement, conversion->getType()));
        conversion->eraseFromParent();
      }
      if (old->isDeclaration()) continue;
      if (is_contained(discarded, argument.getArgNo())) {
        argument.replaceAllUsesWith(UndefValue::get(argument.getType()));
        continue;
      }
      // Only source debug observations remain. Keep their logical pointer
      // value through a debug-only round trip, removed by ordinary DCE.
      IRBuilder<> builder(&*next->getEntryBlock().getFirstInsertionPt());
      argument.replaceAllUsesWith(builder.CreateIntToPtr(replacement, argument.getType(), "address.debug"));
    }
    next->setSubprogram(scope); old->setSubprogram(nullptr);
    DIBuilder debug(module, true);
    auto *word = debug.createBasicType("__ebpfos_address_bits", 64, dwarf::DW_ATE_unsigned);
    auto *unusedWord = discarded.empty() ? word :
        debug.createBasicType("__ebpfos_unused_argument", 64, dwarf::DW_ATE_unsigned);
    SmallVector<Metadata *, 8> description(signature.begin(), signature.end());
    for (unsigned index : selected)
      description[index + 1] = is_contained(discarded, index) ? unusedWord : word;
    if (next->isDeclaration()) {
      next->setSubprogram(DISubprogram::get(module.getContext(), scope->getScope(),
          scope->getName(), scope->getLinkageName(), scope->getFile(), scope->getLine(),
          debug.createSubroutineType(debug.getOrCreateTypeArray(description)), scope->getScopeLine(),
          scope->getContainingType(), scope->getVirtualIndex(), scope->getThisAdjustment(),
          scope->getFlags(), scope->getSPFlags(), scope->getUnit(), scope->getTemplateParams(),
          scope->getDeclaration(), nullptr, scope->getThrownTypes(), scope->getAnnotations(),
          scope->getTargetFuncName()));
    } else {
    auto *revised = MDNode::replaceWithDistinct(scope->clone());
    rebaseDebugSubprogram(*next, revised); scope = revised;
    DenseMap<DILocalVariable *, DILocalVariable *> variables;
    auto local = [&](DILocalVariable *variable) {
      if (variable->getScope() != scope || !variable->getArg() || !is_contained(selected, variable->getArg() - 1)) return variable;
      auto [found, inserted] = variables.try_emplace(variable, nullptr);
      if (inserted) found->second = DILocalVariable::get(module.getContext(), scope,
          variable->getName(), variable->getFile(), variable->getLine(), variable->getType(),
          0, variable->getFlags(), variable->getAlignInBits(), variable->getAnnotations());
      return found->second;
    };
    SmallVector<Metadata *, 8> retained;
    for (DINode *node : scope->getRetainedNodes()) retained.push_back(isa<DILocalVariable>(node) ? local(cast<DILocalVariable>(node)) : node);
    for (unsigned index : selected) retained.push_back(debug.createParameterVariable(scope,
        "address_bits" + std::to_string(index), index + 1, scope->getFile(), scope->getLine(),
        cast<DIType>(description[index + 1]), false));
    for (Instruction &instruction : instructions(*next)) {
      if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction)) value->setVariable(local(value->getVariable()));
      for (DPValue &value : instruction.getDbgValueRange()) value.setVariable(local(value.getVariable()));
    }
    scope->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(description)));
    scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
    }
    debug.finalize();
    for (CallInst *call : callers) {
      IRBuilder<> builder(call); builder.SetCurrentDebugLocation(call->getDebugLoc());
      SmallVector<Value *, 8> values;
      for (unsigned index = 0; index < call->arg_size(); ++index) {
        Value *value = call->getArgOperand(index);
        if (is_contained(discarded, index)) value = builder.getInt64(0);
        else if (is_contained(selected, index)) value = builder.CreatePtrToInt(value, builder.getInt64Ty());
        values.push_back(value);
      }
      auto *replacement = builder.CreateCall(next, values);
      replacement->setCallingConv(call->getCallingConv());
      replacement->setAttributes(reducedAttributes(call->getAttributes()));
      replacement->copyMetadata(*call); replacement->takeName(call);
      call->replaceAllUsesWith(replacement); call->eraseFromParent();
    }
    errs() << "ADDRESS_VALUE_ARGUMENTS " << next->getName() << " arguments=" << selected.size()
           << " unused=" << discarded.size() << '\n';
    changed += selected.size(); old->eraseFromParent();
  }
  return changed;
}
} // namespace ebpfos
