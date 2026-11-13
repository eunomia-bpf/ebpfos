// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/DataLayout.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Operator.h"
#include "llvm/Transforms/Utils/Local.h"

namespace ebpfos {
// Copying is a source property, independent of private linkage or ELF names.
inline bool permitsConstantPoolCopy(const llvm::GlobalVariable &global) {
  // A kernel symbol denotes the running kernel's own object: it is live
  // storage, so a version must read it through its .ksyms binding rather than
  // carry a snapshot. `unnamed_addr` alone cannot authorise the copy - a
  // struct of function pointers in .data carries it too, and copying
  // stop_sched_class that way made the packaged unit define 5 private
  // sched_class objects (measured 2026-11-12), which is the claim's
  // "objects are secretly duplicated" failure in its own right.
  if (global.getSection() == ".ksyms") return false;
  // A `__start_`/`__stop_` section names a linker-script range, not an
  // allocation the copy may claim. A constant that carries such a section is
  // the object the range brackets (stop_sched_class lives in
  // __stop_sched_class), and copying it under that section name makes LLVM
  // emit a section named after the symbol; an R_BPF_64_64 into it then reads
  // as a map reference and libbpf refuses the program (measured 2026-11-12).
  // A linker script names its range sections `__<symbol>` with no leading
  // dot: `stop_sched_class` lives in `__stop_sched_class`, `fair_sched_class`
  // in `__fair_sched_class`, the tracepoint strings in
  // `__tracepoints_strings`. An object in such a range is one element of a
  // table the linker places, never an allocation a copy may claim - and a copy
  // that claims it makes LLVM emit a section named after the symbol, whose
  // R_BPF_64_64 then reads as a map reference.
  llvm::StringRef section = global.getSection();
  // A byte array in such a range is a string literal - __tracepoints_strings
  // is exactly that - and a version carries its own copy of a literal. Only a
  // structured object is placed by the linker and read live.
  auto *literal = llvm::dyn_cast<llvm::ArrayType>(global.getValueType());
  if (!section.empty() && !section.starts_with(".") &&
      !(literal && literal->getElementType()->isIntegerTy(8)))
    return false;
  // `weak_odr` says the same definition exists in other translation units and
  // the linker may pick any one: a kernel object such as shmem_aops or
  // bad_inode_ops carries it, and copying that object gives the version its
  // own snapshot of live kernel data instead of the kernel's. An immutable
  // unnamed-address byte array instead carries only its literal contents;
  // the initializer and address-significance conditions below still apply.
  if (global.hasWeakODRLinkage() &&
      !(literal && literal->getElementType()->isIntegerTy(8))) return false;
  return global.hasInitializer() && global.isConstant() && global.hasGlobalUnnamedAddr();
}
inline bool permitsAnonymousConstantPools(const llvm::Module &module) {
  for (const auto &global : module.globals())
    if (global.hasInitializer() && global.isConstant() &&
        !permitsConstantPoolCopy(global) && global.getSection() != "license") return false;
  return true;
}

// Read an initialized integer byte at its actual allocation offset. In
// particular, a zero aggregate does not establish the contents of padding,
// and a pointer's representation is not an integer initializer.
inline bool constantIntegerByte(llvm::Constant *value, uint64_t offset,
                                const llvm::DataLayout &layout, uint8_t &byte) {
  using namespace llvm;
  Type *type = value->getType();
  if (auto *integer = dyn_cast<ConstantInt>(value)) {
    unsigned bits = integer->getBitWidth();
    if (bits % 8 || offset >= bits / 8) return false;
    unsigned shift = 8 * (layout.isLittleEndian() ? offset : bits / 8 - offset - 1);
    byte = integer->getValue().extractBitsAsZExtValue(8, shift);
    return true;
  }
  if (isa<UndefValue>(value) || isa<PoisonValue>(value)) return false;
  if (auto *array = dyn_cast<ArrayType>(type)) {
    TypeSize stride = layout.getTypeAllocSize(array->getElementType());
    if (stride.isScalable() || !stride.getFixedValue()) return false;
    uint64_t index = offset / stride.getFixedValue();
    if (index >= array->getNumElements() || index > UINT32_MAX) return false;
    Constant *element = value->getAggregateElement(unsigned(index));
    return element && constantIntegerByte(element, offset % stride.getFixedValue(), layout, byte);
  }
  if (auto *record = dyn_cast<StructType>(type)) {
    if (record->isOpaque()) return false;
    const StructLayout *fields = layout.getStructLayout(record);
    if (offset >= fields->getSizeInBytes()) return false;
    unsigned index = fields->getElementContainingOffset(offset);
    Constant *element = value->getAggregateElement(index);
    return element && constantIntegerByte(element, offset - fields->getElementOffset(index), layout, byte);
  }
  return false;
}

// Keep a complete pointer initializer as a pointer value. Partial pointer
// representations and padding cannot become initialized integer bytes.
inline llvm::Constant *constantPointerAt(llvm::Constant *value, uint64_t offset,
                                        const llvm::DataLayout &layout) {
  using namespace llvm;
  if(isa<UndefValue>(value) || isa<PoisonValue>(value))return nullptr;
  Type *type=value->getType();
  if(type->isPointerTy())return offset==0?value:nullptr;
  if(auto *array=dyn_cast<ArrayType>(type)) {
    auto stride=layout.getTypeAllocSize(array->getElementType());
    if(stride.isScalable() || !stride.getFixedValue())return nullptr;
    uint64_t index=offset/stride.getFixedValue();
    if(index>=array->getNumElements() || index>UINT32_MAX)return nullptr;
    auto *element=value->getAggregateElement(unsigned(index));
    return element?constantPointerAt(element,offset%stride.getFixedValue(),layout):nullptr;
  }
  if(auto *record=dyn_cast<StructType>(type)) {
    if(record->isOpaque())return nullptr;
    auto *fields=layout.getStructLayout(record);
    if(offset>=fields->getSizeInBytes())return nullptr;
    unsigned index=fields->getElementContainingOffset(offset);
    auto *element=value->getAggregateElement(index);
    return element?constantPointerAt(element,offset-fields->getElementOffset(index),layout):nullptr;
  }
  return nullptr;
}

// A fixed copy of known bytes needs no addressable source allocation. Keep
// every destination access and its exact bytes. This neither copies a Linux
// allocation into a map nor asserts pointer trust or lifetime. Complete
// pointer leaves retain their typed constant operands in ordinary stores.
inline unsigned lowerConstantByteCopies(llvm::Function &function) {
  using namespace llvm;
  const DataLayout &layout = function.getParent()->getDataLayout();
  SmallVector<MemCpyInst *, 8> copies;
  for (Instruction &instruction : instructions(function))
    if (auto *copy = dyn_cast<MemCpyInst>(&instruction)) copies.push_back(copy);
  unsigned changed = 0;
  for (MemCpyInst *copy : copies) {
    auto *length = dyn_cast<ConstantInt>(copy->getLength());
    // Match transfers already handled inline by the BPF backend. Dynamic or
    // larger transfers retain the existing memory/loop lowering.
    if (!length || length->getValue().ugt(1024) || copy->isVolatile() ||
        copy->getSourceAddressSpace() || copy->getDestAddressSpace()) continue;
    uint64_t count = length->getZExtValue();
    APInt offset(64, 0);
    Value *base = copy->getSource();
    while (auto *gep = dyn_cast<GEPOperator>(base)) {
      if (gep->getPointerAddressSpace() || !gep->accumulateConstantOffset(layout, offset)) {
        base = nullptr; break;
      }
      base = gep->getPointerOperand();
    }
    auto *global = dyn_cast_or_null<GlobalVariable>(base);
    if (!global || !global->isConstant() || !global->hasDefinitiveInitializer() ||
        global->isThreadLocal() || global->getAddressSpace()) continue;
    TypeSize extent = layout.getTypeAllocSize(global->getValueType());
    if (extent.isScalable() || offset.isNegative() ||
        offset.getZExtValue() > extent.getFixedValue() ||
        count > extent.getFixedValue() - offset.getZExtValue()) continue;
    SmallVector<uint8_t, 64> bytes;
    for (uint64_t i = 0; i < count; ++i) {
      uint8_t byte;
      if (!constantIntegerByte(global->getInitializer(), offset.getZExtValue() + i, layout, byte)) break;
      bytes.push_back(byte);
    }
    SmallVector<std::pair<uint64_t,Constant *>,16> pointerValues;
    if(bytes.size()!=count) {
      // Scalar bytes retain their existing lowering. A pointer-containing
      // initializer is accepted only when every copied byte is known and
      // every pointer leaf is copied in full.
      for(uint64_t i=0;i<count;) {
        auto *pointer=constantPointerAt(global->getInitializer(),offset.getZExtValue()+i,layout);
        if(pointer) {
          unsigned width=layout.getPointerTypeSize(pointer->getType());
          if(!width || width>count-i)break;
          pointerValues.emplace_back(i,pointer);i+=width;
        } else {
          SmallVector<uint8_t,8> scalar;
          for(unsigned j=0;j<8 && j<count-i;j++) {
            uint8_t byte;
            if(!constantIntegerByte(global->getInitializer(),offset.getZExtValue()+i+j,layout,byte))break;
            scalar.push_back(byte);
          }
          if(scalar.empty())break;
          unsigned width=scalar.size()>=8?8:scalar.size()>=4?4:scalar.size()>=2?2:1;
          uint64_t bits=0;
          for(unsigned j=0;j<width;j++)
            bits|=uint64_t(scalar[j])<<(8*(layout.isLittleEndian()?j:width-j-1));
          pointerValues.emplace_back(i,ConstantInt::get(IntegerType::get(function.getContext(),width*8),bits));i+=width;
        }
        if(i==count)bytes.resize(count);
      }
      if(bytes.size()!=count)continue;
    }
    IRBuilder<> builder(copy);
    builder.SetCurrentDebugLocation(copy->getDebugLoc());
    if(!pointerValues.empty())for(auto [at,value]:pointerValues) {
      Value *address=builder.CreateGEP(builder.getInt8Ty(),copy->getDest(),builder.getInt64(at));
      auto *store=builder.CreateAlignedStore(value,address,commonAlignment(copy->getDestAlign().valueOrOne(),at));
      for(unsigned kind:{LLVMContext::MD_alias_scope,LLVMContext::MD_noalias,LLVMContext::MD_access_group})
        store->setMetadata(kind,copy->getMetadata(kind));
    }
    else
    for (uint64_t i = 0; i < count;) {
      unsigned width = count - i >= 8 ? 8 : count - i >= 4 ? 4 : count - i >= 2 ? 2 : 1;
      uint64_t value = 0;
      for (unsigned j = 0; j < width; ++j)
        value |= uint64_t(bytes[i + j]) << (8 * (layout.isLittleEndian() ? j : width - j - 1));
      Value *address = builder.CreateGEP(builder.getInt8Ty(), copy->getDest(), builder.getInt64(i));
      auto *store = builder.CreateAlignedStore(builder.getIntN(width * 8, value), address,
          commonAlignment(copy->getDestAlign().valueOrOne(), i));
      for (unsigned kind : {LLVMContext::MD_alias_scope, LLVMContext::MD_noalias,
                            LLVMContext::MD_access_group})
        store->setMetadata(kind, copy->getMetadata(kind));
      i += width;
    }
    WeakTrackingVH address(copy->getSource());
    copy->eraseFromParent();
    if (auto *instruction = dyn_cast_or_null<Instruction>(address))
      RecursivelyDeleteTriviallyDeadInstructions(instruction);
    if(!pointerValues.empty() && global->hasLocalLinkage() && global->use_empty())global->eraseFromParent();
    ++changed;
  }
  return changed;
}
} // namespace ebpfos
