// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "image_nonnull_arguments.h"
#include "../btf_image.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/DebugProgramInstruction.h"

namespace ebpfos {
inline bool hasUntrustedNonnullArguments(const BTF &image) {
  auto ids = image.find(BTF_KIND_STRUCT, "bpf_subprog_arg_info");
  if (ids.size() != 1) return false;
  auto *record = image.type(ids.front());
  for (unsigned i = 0; i < btf_vlen(record); ++i)
    if (llvm::StringRef(btf__name_by_offset(image.data,
          btf_members(record)[i].name_off)) == "nonnull") return true;
  return false;
}

// Emit a caller precondition, never an optimizer assumption or pointer trust.
// Existing address spaces and size/read-only contracts remain attached to the
// exact physical parameter. An older verifier cannot check the new untrusted
// combination, so retain its previous contract on that image.
inline unsigned describeImageNonnullArguments(llvm::Module &module,
                                              bool untrustedSupported) {
  using namespace llvm;
  unsigned count = 0;
  for (Function &function : module) {
    auto *scope = function.getSubprogram();
    if (function.isDeclaration() || function.hasLocalLinkage() || !scope ||
        !scope->getType()) continue;
    auto signature = scope->getType()->getTypeArray();
    if (signature.size() != function.arg_size() + 1) continue;
    DenseMap<DILocalVariable *, DILocalVariable *> replacements;
    auto remap = [&](DILocalVariable *variable) -> DILocalVariable * {
      auto found = replacements.find(variable);
      if (found != replacements.end()) return found->second;
      unsigned index = variable->getArg();
      if (!index || index > function.arg_size() || variable->getScope() != scope)
        return variable;
      Argument *argument = function.getArg(index - 1);
      if ((!function.getAttributes().hasParamAttr(index - 1, InferredNonnullAttribute) &&
           !function.getAttributes().hasParamAttr(index - 1, ClosedImageNonnullAttribute)) ||
          !argument->getType()->isPointerTy() ||
          argument->getType()->getPointerAddressSpace() ||
          variable->getType() != signature[index] ||
          llvm::all_of(argument->users(), [](User *user) {
            return isa<DbgInfoIntrinsic>(user);
          })) return variable;
      SmallVector<Metadata *, 8> annotations;
      bool blocked = false, untrusted = false;
      if (auto *array = variable->getAnnotations().get())
        for (const MDOperand &operand : array->operands()) {
          annotations.push_back(operand.get());
          auto *tuple = dyn_cast_or_null<MDNode>(operand.get());
          if (!tuple || tuple->getNumOperands() != 2) continue;
          auto *kind = dyn_cast_or_null<MDString>(tuple->getOperand(0));
          auto *value = dyn_cast_or_null<MDString>(tuple->getOperand(1));
          if (!kind || !value || kind->getString() != "btf_decl_tag") continue;
          StringRef tag = value->getString();
          untrusted |= tag == "arg:untrusted";
          if (tag.starts_with("arg:") && tag != "arg:untrusted" &&
              tag != "arg:readonly" && !tag.starts_with("arg:sz:")) blocked = true;
        }
      // trusted already excludes NULL; nullable/context/address roles must
      // not be silently changed by a new fact about a different interface.
      if (blocked || (untrusted && !untrustedSupported)) return variable;
      annotations.push_back(MDTuple::get(module.getContext(), {
          MDString::get(module.getContext(), "btf_decl_tag"),
          MDString::get(module.getContext(), "arg:nonnull")}));
      auto *replacement = DILocalVariable::get(module.getContext(), scope,
          variable->getName(), variable->getFile(), variable->getLine(),
          variable->getType(), index, variable->getFlags(),
          variable->getAlignInBits(), MDTuple::get(module.getContext(), annotations));
      argument->addAttr(Attribute::get(module.getContext(),InferredMemoryContractAttribute));
      replacements[variable] = replacement;
      ++count;
      return replacement;
    };
    SmallVector<Metadata *, 8> retained;
    for (DINode *node : scope->getRetainedNodes())
      retained.push_back(isa<DILocalVariable>(node) ?
          remap(cast<DILocalVariable>(node)) : node);
    for (Instruction &instruction : instructions(function)) {
      if (auto *debug = dyn_cast<DbgVariableIntrinsic>(&instruction))
        debug->setVariable(remap(debug->getVariable()));
      for (DPValue &debug : instruction.getDbgValueRange())
        debug.setVariable(remap(debug.getVariable()));
    }
    scope->replaceRetainedNodes(MDTuple::get(module.getContext(), retained));
  }
  return count;
}
} // namespace ebpfos
