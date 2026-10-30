// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include <functional>

namespace component_link {
// Describe physical registers and storage, without recovering C pointee
// contracts. Native declarations use this only when source DI is absent.
inline bool describePrivateSubprogram(llvm::Function &function, bool nativeDeclaration = false) {
  using namespace llvm;
  if (function.getSubprogram() || function.isDeclaration() != nativeDeclaration) return false;
  Module &module = *function.getParent();
  // Compiler-private lowered ABIs are signless integers and opaque pointers,
  // not recovered native interfaces. Pointer pointees remain unspecified;
  // static verification obtains their actual facts from the caller.
  std::function<bool(Type *)> describable = [&](Type *type) {
    if (type->isVoidTy() || type->isIntegerTy() || type->isPointerTy()) return true;
    if (!nativeDeclaration || !type->isSized()) return false;
    if (type->isFloatingPointTy()) return true;
    if (auto *array=dyn_cast<ArrayType>(type)) return describable(array->getElementType());
    if (auto *record=dyn_cast<StructType>(type))
      return llvm::all_of(record->elements(),describable);
    return false;
  };
  if (!describable(function.getReturnType())) return false;
  bool arguments = true;
  for (Argument &arg : function.args()) arguments &= describable(arg.getType());
  if (!arguments || (!nativeDeclaration && function.isVarArg())) return false;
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
  std::function<DIType *(Type *)> describe = [&](Type *type) -> DIType * {
    if (type->isVoidTy()) return nullptr;
    if (type->isPointerTy()) {
      unsigned space = cast<PointerType>(type)->getAddressSpace();
      return debug.createPointerType(nullptr, module.getDataLayout().getPointerSizeInBits(space));
    }
    if (auto *integer=dyn_cast<IntegerType>(type))
      return debug.createBasicType("u"+std::to_string(integer->getBitWidth()),
          integer->getBitWidth(),dwarf::DW_ATE_unsigned);
    auto &layout=module.getDataLayout();
    if (type->isFloatingPointTy())
      return debug.createBasicType("physical float",layout.getTypeSizeInBits(type),dwarf::DW_ATE_float);
    if (auto *array=dyn_cast<ArrayType>(type))
      return debug.createArrayType(layout.getTypeAllocSizeInBits(type),
          layout.getABITypeAlign(type).value()*8,describe(array->getElementType()),
          debug.getOrCreateArray({debug.getOrCreateSubrange(0,array->getNumElements())}));
    auto *record=cast<StructType>(type);auto *positions=layout.getStructLayout(record);
    SmallVector<Metadata *,8> members;
    for (unsigned i=0;i<record->getNumElements();i++) {
      auto *element=record->getElementType(i);
      members.push_back(debug.createMemberType(unit->getFile(),"field"+std::to_string(i),
          unit->getFile(),0,layout.getTypeAllocSizeInBits(element),
          layout.getABITypeAlign(element).value()*8,positions->getElementOffsetInBits(i),
          DINode::FlagZero,describe(element)));
    }
    return debug.createStructType(unit->getFile(),"",unit->getFile(),0,
        positions->getSizeInBits(),positions->getAlignment().value()*8,DINode::FlagZero,
        nullptr,debug.getOrCreateArray(members));
  };
  SmallVector<Metadata *> signature{describe(function.getReturnType())};
  for (Argument &arg : function.args()) signature.push_back(describe(arg.getType()));
  if (function.isVarArg()) signature.push_back(nullptr);
  auto *shape = debug.createSubroutineType(debug.getOrCreateTypeArray(signature));
  auto *scope = debug.createFunction(unit->getFile(), function.getName(), function.getName(),
    unit->getFile(), 0, shape, 0, DINode::FlagPrototyped,
    nativeDeclaration ? DISubprogram::SPFlagZero :
      DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized | DISubprogram::SPFlagLocalToUnit);
  if (!nativeDeclaration) scope->replaceUnit(unit);
  function.setSubprogram(scope);
  if (!nativeDeclaration) for (Argument &arg : function.args())
    debug.createParameterVariable(scope, "arg" + std::to_string(arg.getArgNo()),
      arg.getArgNo() + 1, unit->getFile(), 0, cast<DIType>(signature[arg.getArgNo() + 1]), true);
  if (!nativeDeclaration) debug.finalizeSubprogram(scope);
  for (Instruction &instruction : instructions(function))
    if (!instruction.getDebugLoc()) instruction.setDebugLoc(DILocation::get(module.getContext(), 0, 0, scope));
  debug.finalize();
  return true;
}
} // namespace component_link
