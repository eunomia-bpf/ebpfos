// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"

namespace component_link {
// Only compiler-private lowered definitions may use this physical signature.
inline bool describePrivateSubprogram(llvm::Function &function) {
  using namespace llvm;
  if (function.getSubprogram()) return false;
  Module &module = *function.getParent();
  // Compiler-private lowered ABIs are signless integers and opaque pointers,
  // not recovered native interfaces. Pointer pointees remain unspecified;
  // static verification obtains their actual facts from the caller.
  auto describable = [](Type *type) {
    return type->isVoidTy() || type->isIntegerTy() || type->isPointerTy();
  };
  if (!describable(function.getReturnType())) return false;
  bool arguments = true;
  for (Argument &arg : function.args()) arguments &= describable(arg.getType());
  if (!arguments || function.isVarArg()) return false;
  DIBuilder debug(module, true);
  auto *units = module.getNamedMetadata("llvm.dbg.cu");
  auto *unit = units && units->getNumOperands()
    ? dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
  if (!unit) {
    auto *file = debug.createFile("component-private-helper", ".");
    unit = debug.createCompileUnit(dwarf::DW_LANG_C, file, "LLVM component linker", true, "", 0);
    if (!module.getModuleFlag("Debug Info Version"))
      module.addModuleFlag(Module::Warning, "Debug Info Version", DEBUG_METADATA_VERSION);
  }
  auto describe = [&](Type *type) -> DIType * {
    if (type->isVoidTy()) return nullptr;
    if (type->isPointerTy()) {
      unsigned space = cast<PointerType>(type)->getAddressSpace();
      return debug.createPointerType(nullptr, module.getDataLayout().getPointerSizeInBits(space));
    }
    unsigned bits = cast<IntegerType>(type)->getBitWidth();
    return debug.createBasicType("u" + std::to_string(bits), bits, dwarf::DW_ATE_unsigned);
  };
  SmallVector<Metadata *> signature{describe(function.getReturnType())};
  for (Argument &arg : function.args()) signature.push_back(describe(arg.getType()));
  auto *shape = debug.createSubroutineType(debug.getOrCreateTypeArray(signature));
  auto *scope = debug.createFunction(unit->getFile(), function.getName(), function.getName(),
    unit->getFile(), 0, shape, 0, DINode::FlagPrototyped,
    DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized | DISubprogram::SPFlagLocalToUnit);
  scope->replaceUnit(unit);
  function.setSubprogram(scope);
  for (Argument &arg : function.args())
    debug.createParameterVariable(scope, "arg" + std::to_string(arg.getArgNo()),
      arg.getArgNo() + 1, unit->getFile(), 0, cast<DIType>(signature[arg.getArgNo() + 1]), true);
  debug.finalizeSubprogram(scope);
  for (Instruction &instruction : instructions(function))
    if (!instruction.getDebugLoc()) instruction.setDebugLoc(DILocation::get(module.getContext(), 0, 0, scope));
  debug.finalize();
  return true;
}
} // namespace component_link
