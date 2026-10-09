// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "percpu_address.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/STLExtras.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Operator.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"

namespace x86_effects {
using namespace llvm;
enum class CpuAccess { Read, Write, LockedRmw, LocalRmw };

inline void removeCpuTemplates(Module &module) {
  // Source templates do not also become independent ordinary data objects.
  // A not-yet-lifted instruction still keeps its template and fails codegen.
  removeFromUsedLists(module, [&](Constant *constant) {
    auto *global = dyn_cast<GlobalVariable>(constant->stripPointerCasts());
    return global && global->getSection().starts_with(".data..percpu") &&
        module.getGlobalVariable("__ebpfos_percpu_" + global->getName().str(), true);
  });
  for (auto &global : make_early_inc_range(module.globals()))
    if (global.getSection().starts_with(".data..percpu") && global.use_empty() &&
        module.getGlobalVariable("__ebpfos_percpu_" + global.getName().str(), true)) global.eraseFromParent();
}

inline unsigned cpuInstances(const Module &module) {
  if (auto *table = module.getNamedMetadata("ebpfos.cpu.instances")) {
    if (table->getNumOperands() == 1 && table->getOperand(0)->getNumOperands() == 1)
      if (auto *count = mdconst::dyn_extract<ConstantInt>(table->getOperand(0)->getOperand(0)))
        return count->getZExtValue();
    return 0;
  }
  // A source definition is useful to standalone instruction-family tests.
  if (auto *offsets = module.getGlobalVariable("__per_cpu_offset", true))
    if (auto *array = dyn_cast<ArrayType>(offsets->getValueType()))
      if (array->getElementType()->isIntegerTy(64)) return array->getNumElements();
  return 0;
}

inline bool pointerBytes(Type *type, uint64_t offset, uint64_t bytes,
                         const DataLayout &layout) {
  if (!type->isSized()) return true;
  if (type->isPointerTy()) return true;
  if (auto *vector = dyn_cast<VectorType>(type))
    return pointerBytes(vector->getElementType(), 0,
                        layout.getTypeAllocSize(vector->getElementType()), layout);
  if (auto *record = dyn_cast<StructType>(type)) {
    auto *fields = layout.getStructLayout(record);
    for (unsigned i = 0; i < record->getNumElements(); ++i) {
      uint64_t start = fields->getElementOffset(i);
      uint64_t size = layout.getTypeAllocSize(record->getElementType(i));
      if (offset < start + size && start < offset + bytes &&
          pointerBytes(record->getElementType(i), offset > start ? offset-start : 0,
                       std::min(bytes, start+size-offset), layout)) return true;
    }
  } else if (auto *array = dyn_cast<ArrayType>(type)) {
    uint64_t stride = layout.getTypeAllocSize(array->getElementType());
    if (!stride) return false;
    for (uint64_t n = offset / stride; n <= (offset+bytes-1) / stride; ++n) {
      uint64_t start = std::max(offset, n * stride);
      uint64_t end = std::min(offset + bytes, (n + 1) * stride);
      if (pointerBytes(array->getElementType(), start - n * stride,
                       end - start, layout)) return true;
    }
  }
  return false;
}

// One persistent object per source template, shared by GS and explicit CPU
// selections. An explicit index retains its source range precondition: this
// function adds no clamp, fallback or runtime check.
inline Value *cpuInstanceAddress(IRBuilder<> &builder, GlobalVariable &source,
                                int64_t offset, Value *cpu) {
  auto &module = *builder.GetInsertBlock()->getModule();
  const auto &layout = module.getDataLayout();
  auto *global = &source;
  unsigned instances = cpuInstances(module);
  Type *valueType = global->getValueType();
  if (!instances || !valueType->isSized() || layout.getTypeAllocSize(valueType).isScalable() ||
      !cpu || !cpu->getType()->isIntegerTy() || !global->hasInitializer() ||
      !global->getMetadata("ebpfos.percpu.gs-only")) return nullptr;
  uint64_t size = layout.getTypeAllocSize(valueType);
  if (offset < 0 || uint64_t(offset) >= size) return nullptr;
  std::string name = "__ebpfos_percpu_" + global->getName().str();
  uint64_t stride = alignTo(size, global->getAlign().valueOrOne());
  uint64_t padding = stride - size;
  Type *instanceType = valueType;
  if (padding) instanceType = StructType::get(module.getContext(), {
      valueType, ArrayType::get(builder.getInt8Ty(), padding)});
  auto *arrayType = ArrayType::get(instanceType, instances);
  auto *storage = module.getGlobalVariable(name, true);
  if (storage) {
    auto *origin = storage->getMetadata("ebpfos.percpu.source");
    auto *sourceName = origin && origin->getNumOperands() == 1 ?
        dyn_cast<MDString>(origin->getOperand(0)) : nullptr;
    if (storage->getValueType() != arrayType || !sourceName ||
        sourceName->getString() != global->getName()) return nullptr;
  }
  if (!storage) {
    Constant *instance = global->getInitializer();
    if (padding) instance = ConstantStruct::get(cast<StructType>(instanceType), {
        instance, ConstantAggregateZero::get(ArrayType::get(builder.getInt8Ty(), padding))});
    SmallVector<Constant *, 8> initial(instances, instance);
    storage = new GlobalVariable(module, arrayType, false, GlobalValue::ExternalLinkage,
        ConstantArray::get(arrayType, initial), name);
    storage->setAlignment(global->getAlign().valueOrOne());
    storage->setMetadata("ebpfos.percpu.source", MDNode::get(module.getContext(), {
        MDString::get(module.getContext(), global->getName())}));
    // Retain the actual source type inside the instance array's BTF. No
    // annotation promotes a pointer-valued slot to its pointee's capability.
    SmallVector<DIGlobalVariableExpression *, 1> descriptions;
    global->getDebugInfo(descriptions);
    if (!descriptions.empty()) {
      auto *source = descriptions.front()->getVariable();
      DIBuilder debug(module, true);
      DIType *description = source->getType();
      if (padding) {
        auto *byte = debug.createBasicType("unsigned char", 8, dwarf::DW_ATE_unsigned_char);
        auto *tail = debug.createArrayType(padding * 8, 8, byte,
            debug.getOrCreateArray({debug.getOrCreateSubrange(0, padding)}));
        auto *value = debug.createMemberType(source->getScope(), "value", source->getFile(),
            source->getLine(), size * 8, global->getAlign().valueOrOne().value() * 8,
            0, DINode::FlagZero, description);
        auto *bytes = debug.createMemberType(source->getScope(), "padding", source->getFile(),
            source->getLine(), padding * 8, 8, size * 8, DINode::FlagZero, tail);
        description = debug.createStructType(source->getScope(), name + "_instance",
            source->getFile(), source->getLine(), stride * 8,
            storage->getAlign()->value() * 8, DINode::FlagZero, nullptr,
            debug.getOrCreateArray({value, bytes}));
      }
      auto *type = debug.createArrayType(stride * instances * 8,
          storage->getAlign()->value() * 8, description,
          debug.getOrCreateArray({debug.getOrCreateSubrange(0, instances)}));
      auto *variable = debug.createGlobalVariableExpression(source->getScope(), name, name,
          source->getFile(), source->getLine(), type, false, true);
      storage->addDebugInfo(variable); debug.finalize();
    }
  }
  Value *selected = builder.CreateGEP(arrayType, storage, {builder.getInt32(0), cpu});
  if (padding) selected = builder.CreateStructGEP(instanceType, selected, 0);
  return builder.CreateGEP(builder.getInt8Ty(), selected, builder.getInt64(offset), "cpu.field");
}
// Every GS instruction selects again. Entry/re-entry must pin its CPU until
// this instruction completes. Stock helper 8 supplies the CPU range; no
// manufactured pointer tag or native data borrowing is involved.
inline Value *cpuStorageAddress(IRBuilder<> &builder, Value *address,
                               unsigned bits, CpuAccess access) {
  if (access == CpuAccess::LocalRmw) return nullptr;
  if (bits != 8 && bits != 16 && bits != 32 && bits != 64) return nullptr;
  auto &module = *builder.GetInsertBlock()->getModule();
  const auto &layout = module.getDataLayout();
  auto field=cpuFieldAddress(address,bits/8,layout);
  if (!field) return nullptr;
  auto *global=field->global;
  if (!global || global->getAddressSpace() || !global->hasInitializer() ||
      global->isConstant() || !global->getSection().starts_with(".data..percpu") ||
      !global->getMetadata("ebpfos.percpu.gs-only") || !cpuInstances(module)) return nullptr;
  Type *type = global->getValueType();
  if (!type->isSized() || layout.getTypeAllocSize(type).isScalable()) return nullptr;
  uint64_t bytes = bits / 8;
  if (pointerBytes(type,field->first,field->last-field->first+bytes,layout)) return nullptr;
  if (access == CpuAccess::LockedRmw &&
      (global->getAlign().valueOrOne().value() < bytes ||
       field->constant.urem(bytes)!=0 || llvm::any_of(field->indices,[&](const auto &term) {
         return term.second.urem(bytes)!=0;
       }))) return nullptr;
  auto *cpuType = FunctionType::get(builder.getInt32Ty(), false);
  auto *helper = ConstantExpr::getIntToPtr(builder.getInt64(8), builder.getPtrTy());
  auto *cpu = builder.CreateCall(cpuType, helper, {}, "cpu.instance");
  auto *selected=cpuInstanceAddress(builder,*global,0,cpu);
  if (!selected) return nullptr;
  Value *offset=builder.getInt(field->constant);
  for (auto &[index,scale]:field->indices)
    offset=builder.CreateAdd(offset,builder.CreateMul(
        builder.CreateSExtOrTrunc(index,builder.getInt64Ty()),builder.getInt(scale)));
  return builder.CreateGEP(builder.getInt8Ty(),selected,offset,"cpu.indexed.field");
}

}
