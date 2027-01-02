// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "llvm/IR/Module.h"
#include "llvm/IR/Constants.h"
#include <cstdlib>

namespace koperation_data {
// This is a native instruction's declared invocation contract, not a
// verifier result or the verifier-only helper preservation mask.
inline unsigned preservedRegisters(const llvm::Module &module, unsigned id) {
  const auto *bindings=module.getNamedMetadata("ebpfos.koperation.bindings");
  const auto *contracts=module.getNamedMetadata("ebpfos.koperation.preserved-regs");
  if (!bindings || !contracts)return 0;
  for (const auto *row:bindings->operands()) {
    if (row->getNumOperands()!=2)continue;
    const auto *number=llvm::mdconst::dyn_extract<llvm::ConstantInt>(row->getOperand(1));
    const auto *name=llvm::dyn_cast<llvm::MDString>(row->getOperand(0));
    if (!number || number->getZExtValue()!=id || !name)continue;
    unsigned preserved=~0u;bool found=false;
    for (const auto *contract:contracts->operands()) {
      if (contract->getNumOperands()!=2)continue;
      const auto *operation=llvm::dyn_cast<llvm::MDString>(contract->getOperand(0));
      const auto *mask=llvm::mdconst::dyn_extract<llvm::ConstantInt>(contract->getOperand(1));
      if (operation && mask && operation->getString()==name->getString()) {
        preserved&=mask->getZExtValue();found=true;
      }
    }
    return found ? preserved : 0;
  }
  return 0;
}
// Produced from the matching image by ebpfos-koperation-bindings. A present
// table is authoritative, including missing descriptors; stale environment
// IDs must not turn an unsupported image into a call to a different function.
inline unsigned descriptorId(const llvm::Module &module,
                             llvm::StringRef operation) {
  if (const auto *table = module.getNamedMetadata("ebpfos.koperation.bindings")) {
    for (const auto *row : table->operands()) {
      if (row->getNumOperands() != 2) continue;
      const auto *name = llvm::dyn_cast<llvm::MDString>(row->getOperand(0));
      const auto *id = llvm::mdconst::dyn_extract<llvm::ConstantInt>(row->getOperand(1));
      if (name && id && name->getString() == operation)
        return id->getZExtValue();
    }
    return 0;
  }
  // Retain explicit IDs for standalone diagnostic callers without image BTF.
  std::string key = "P_X86_KOP_" + operation.upper() + "_BTF_ID";
  const char *value = std::getenv(key.c_str());
  unsigned id = 0;
  if (value && llvm::StringRef(value).getAsInteger(10, id)) return 0;
  return id;
}
}
