// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "read_loads.h"
#include "../debug_linkage.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos {
// LLVM byval is a private complete object copy, not an ordinary pointer input.
// Keep its source prototype while making the copy explicit for the BPF ABI.
inline unsigned explicitByvalArguments(llvm::Module &module, bool describeOnly = false) {
  using namespace llvm;
  const auto &layout = module.getDataLayout();
  if ((!describeOnly && !Triple(module.getTargetTriple()).isBPF()) ||
      layout.getPointerSizeInBits(0) != 64 || layout.isNonIntegralAddressSpace(0)) return 0;
  unsigned changed = 0;
  SmallVector<Function *, 16> functions;
  for (Function &function : module) functions.push_back(&function);
  for (Function *function : functions) {
    auto *scope = function->getSubprogram();
    if (function->isVarArg() || !scope || !scope->getType() ||
        scope->getType()->getTypeArray().size() != function->arg_size() + 1 ||
        function->hasFnAttribute(Attribute::Naked)) continue;
    bool unsupported = llvm::any_of(instructions(*function), [](Instruction &instruction) {
      auto *call = dyn_cast<CallBase>(&instruction);
      return call && call->isMustTailCall();
    });
    for (User *user : function->users()) {
      auto *call = dyn_cast<CallInst>(user);
      // An unresolved indirect use still carries the implicit copy ABI. Leave
      // it unchanged until call binding supplies every physical call site.
      if (!call || call->getCalledOperand() != function || call->isMustTailCall() ||
          call->hasOperandBundles() || call->getFunctionType() != function->getFunctionType())
        unsupported = true;
    }
    if (unsupported) continue;
    auto signature = scope->getType()->getTypeArray();
    SmallVector<unsigned, 4> selected;
    for (Argument &argument : function->args()) {
      if (!argument.hasByValAttr() || argument.getType()->getPointerAddressSpace() ||
          argument.hasStructRetAttr() || argument.hasInAllocaAttr() || argument.hasPreallocatedAttr()) continue;
      auto *storage = argument.getParamByValType();
      auto *source = dyn_cast_or_null<DIType>(signature[argument.getArgNo() + 1]);
      SmallPtrSet<DIType *, 8> seen;
      while (auto *derived = dyn_cast_or_null<DIDerivedType>(source)) {
        unsigned tag = derived->getTag();
        if (!seen.insert(source).second ||
            (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
             tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type)) break;
        source = derived->getBaseType();
      }
      auto *record = dyn_cast_or_null<DICompositeType>(source);
      if (!storage || !storage->isSized() || layout.getTypeAllocSize(storage).isScalable() ||
          !record || record->isForwardDecl() || record->isTypePassByReference() ||
          (record->getTag() != dwarf::DW_TAG_structure_type && record->getTag() != dwarf::DW_TAG_union_type &&
           record->getTag() != dwarf::DW_TAG_class_type) || !record->getSizeInBits() ||
          record->getSizeInBits() != layout.getTypeAllocSize(storage).getFixedValue() * 8) continue;
      selected.push_back(argument.getArgNo());
    }
    if (selected.empty()) continue;
    for (User *user : function->users()) {
      auto *call = cast<CallInst>(user);
      for (unsigned index : selected)
        if (call->getParamByValType(index) != function->getArg(index)->getParamByValType())
          unsupported = true;
    }
    if (unsupported) continue;
    if (!function->getMetadata("ebpfos.source.value-abi"))
      function->setMetadata("ebpfos.source.value-abi", MDNode::get(module.getContext(), {scope->getType()}));
    if (describeOnly) { changed += selected.size(); continue; }

    DIBuilder debug(module, true);
    auto *pointer = debug.createPointerType(nullptr, 64);
    auto annotations = debug.getOrCreateArray({MDTuple::get(module.getContext(), {
        MDString::get(module.getContext(), "btf_decl_tag"), MDString::get(module.getContext(), "arg:untrusted")})});
    SmallVector<Metadata *, 8> types(signature.begin(), signature.end());
    for (unsigned index : selected) types[index + 1] = pointer;
    auto *type = DISubroutineType::get(module.getContext(), scope->getType()->getFlags(),
        scope->getType()->getCC(), debug.getOrCreateTypeArray(types).get());
    if (function->isDeclaration()) {
      function->setSubprogram(DISubprogram::get(module.getContext(), scope->getScope(), scope->getName(),
          scope->getLinkageName(), scope->getFile(), scope->getLine(), type, scope->getScopeLine(),
          scope->getContainingType(), scope->getVirtualIndex(), scope->getThisAdjustment(),
          scope->getFlags(), scope->getSPFlags(), scope->getUnit(), scope->getTemplateParams(),
          scope->getDeclaration(), nullptr, scope->getThrownTypes(), scope->getAnnotations(), scope->getTargetFuncName()));
    } else {
      auto *revised = MDNode::replaceWithDistinct(scope->clone());
      rebaseDebugSubprogram(*function, revised); scope = revised;
      DenseMap<DILocalVariable *, DILocalVariable *> locals;
      auto local = [&](DILocalVariable *variable) {
        if (variable->getScope() != scope || !variable->getArg() ||
            !is_contained(selected, variable->getArg() - 1)) return variable;
        auto [found, inserted] = locals.try_emplace(variable, nullptr);
        if (inserted) found->second = DILocalVariable::get(module.getContext(), scope, variable->getName(),
            variable->getFile(), variable->getLine(), variable->getType(), 0, variable->getFlags(),
            variable->getAlignInBits(), variable->getAnnotations());
        return found->second;
      };
      SmallVector<Metadata *, 8> retained;
      for (DINode *node : scope->getRetainedNodes())
        retained.push_back(isa<DILocalVariable>(node) ? local(cast<DILocalVariable>(node)) : node);
      for (Instruction &instruction : instructions(*function)) {
        if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction)) value->setVariable(local(value->getVariable()));
        for (DPValue &value : instruction.getDbgValueRange()) value.setVariable(local(value.getVariable()));
      }
      for (unsigned index : selected)
        retained.push_back(debug.createParameterVariable(scope, "byval_source" + std::to_string(index), index + 1,
            scope->getFile(), scope->getLine(), pointer, false, DINode::FlagArtificial, annotations));
      scope->replaceType(type); scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
    }
    debug.finalize();
    SmallPtrSet<LoadInst *, 32> reads;
    for (unsigned index : selected) {
      auto *argument = function->getArg(index);
      Type *storage = argument->getParamByValType();
      uint64_t size = layout.getTypeAllocSize(storage).getFixedValue();
      Align alignment = argument->getParamAlign().valueOrOne();
      alignment = std::max(alignment, layout.getABITypeAlign(storage));
      if (!function->isDeclaration()) {
        IRBuilder<> builder(&*function->getEntryBlock().getFirstInsertionPt());
        builder.SetCurrentDebugLocation(DILocation::get(module.getContext(), scope->getLine(), 0, scope));
        auto *copy = builder.CreateAlloca(storage, nullptr, "byval.copy"); copy->setAlignment(alignment);
        argument->replaceAllUsesWith(copy);
        // Read the source once before the original body can write aliased
        // caller storage. Copy all bytes, including padding; retain original
        // volatile accesses and mutations of the private object.
        for (uint64_t offset = 0; offset < size;) {
          unsigned bytes = size - offset >= 8 ? 8 : size - offset >= 4 ? 4 : size - offset >= 2 ? 2 : 1;
          auto *source = builder.CreateConstGEP1_64(builder.getInt8Ty(), argument, offset);
          auto *destination = builder.CreateConstGEP1_64(builder.getInt8Ty(), copy, offset);
          auto *load = builder.CreateAlignedLoad(builder.getIntNTy(bytes * 8), source, Align(1));
          builder.CreateAlignedStore(load, destination, Align(1)); reads.insert(load); offset += bytes;
        }
      }
      AttrBuilder physical(module.getContext());
      if (argument->hasAttribute(Attribute::NoUndef)) physical.addAttribute(Attribute::NoUndef);
      physical.addAttribute(Attribute::ReadOnly).addAttribute(Attribute::NoCapture);
      function->setAttributes(function->getAttributes().removeParamAttributes(module.getContext(), index));
      function->addParamAttrs(index, physical);
      for (User *user : function->users()) if (auto *call = dyn_cast<CallInst>(user))
        if (call->getCalledFunction() == function) {
          call->setAttributes(call->getAttributes().removeParamAttributes(module.getContext(), index)
              .addParamAttributes(module.getContext(), index, physical));
          call->setMemoryEffects(call->getMemoryEffects() | MemoryEffects::argMemOnly(ModRefInfo::Ref));
        }
    }
    if (!reads.empty()) outlineReadLoads(module, reads);
    function->setMemoryEffects(function->getMemoryEffects() | MemoryEffects::argMemOnly(ModRefInfo::Ref));
    errs() << "BYVAL_ARGUMENTS " << function->getName() << " arguments=" << selected.size() << '\n';
    changed += selected.size();
  }
  return changed;
}
} // namespace ebpfos
