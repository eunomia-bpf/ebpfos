// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../abi/native_constant_formals.h"
#include "llvm/IR/DataLayout.h"
#include <optional>
#include <functional>
namespace ebpfos::native_set {
// Exact allocated cells and padding, with run-length compression. This is a
// physical storage contract, not a hash or a pointer/provenance permission.
inline std::string objectStorageContract(const llvm::GlobalVariable &g) {
  using namespace llvm;auto &dl=g.getParent()->getDataLayout();
  struct Cell {uint64_t offset,bytes;unsigned bits;bool pointer;};SmallVector<Cell,64> cells;
  std::function<bool(Type *,uint64_t)> visit=[&](Type *t,uint64_t offset) {
    if(!t->isSized() || cells.size()>4096)return false;
    auto bytes=dl.getTypeAllocSize(t);if(bytes.isScalable())return false;
    if(t->isIntegerTy() || t->isPointerTy()) {
      if(t->isPointerTy() && t->getPointerAddressSpace())return false;
      cells.push_back({offset,bytes.getFixedValue(),t->isIntegerTy()?t->getIntegerBitWidth():dl.getPointerSizeInBits(),t->isPointerTy()});return true;
    }
    if(auto *a=dyn_cast<ArrayType>(t)) {
      if(a->getNumElements()>4096)return false;auto stride=dl.getTypeAllocSize(a->getElementType());if(stride.isScalable())return false;
      for(uint64_t i=0;i<a->getNumElements();++i)if(!visit(a->getElementType(),offset+i*stride.getFixedValue()))return false;
      return true;
    }
    if(auto *s=dyn_cast<StructType>(t)) {
      if(s->isOpaque())return false;auto *layout=dl.getStructLayout(s);
      for(unsigned i=0;i<s->getNumElements();++i)if(!visit(s->getElementType(i),offset+layout->getElementOffset(i)))return false;
      return true;
    }
    return false;
  };
  if(!visit(g.getValueType(),0) || cells.empty())return "";
  auto size=dl.getTypeAllocSize(g.getValueType());
  uint64_t align=g.getAlign().valueOrOne().value();align=std::max(align,dl.getABITypeAlign(g.getValueType()).value());
  std::string out="b"+std::to_string(size.getFixedValue())+"_a"+std::to_string(align)+"_c"+std::to_string(g.isConstant())+"_";
  uint64_t cursor=0;
  for(unsigned i=0;i<cells.size();) {
    auto a=cells[i];if(a.offset<cursor || !a.bytes)return "";
    if(a.offset>cursor)out+="g"+std::to_string(a.offset-cursor)+"_";
    unsigned count=1;while(i+count<cells.size()) {
      auto b=cells[i+count];if(b.offset!=a.offset+uint64_t(count)*a.bytes || b.bytes!=a.bytes || b.bits!=a.bits || b.pointer!=a.pointer)break;++count;
    }
    out+=(a.pointer?"p":"i")+std::to_string(a.bits)+"x"+std::to_string(count)+"_";
    cursor=a.offset+uint64_t(count)*a.bytes;i+=count;
  }
  if(cursor>size.getFixedValue())return "";return out;
}
struct ObjectFormal {
  llvm::DISubroutineType *signature;
  llvm::GlobalVariable *object;
  unsigned index;
  llvm::SmallVector<unsigned,16> arguments;
};
// One closed, whole permanent object. No fabricated pointer, interior address,
// nonzero initializer, TLS or discarded source parameter is reconstructed.
inline bool permanentZeroObject(const llvm::GlobalVariable &g) {
  return g.hasInitializer() && g.getInitializer()->isNullValue() &&
      !g.isInterposable() && !g.isExternallyInitialized() && !g.isThreadLocal() && !g.getAddressSpace() &&
      !g.getSection().starts_with(".init") && !g.getSection().starts_with(".exit") &&
      !g.getSection().contains("percpu") && g.getValueType()->isSized();
}
inline std::optional<ObjectFormal> objectFormal(llvm::Function &f) {
  using namespace llvm;
  auto *facts=ebpfos::sourceNativeConstantFormals(f);
  if(!facts || facts->getNumOperands()!=2 || f.hasAddressTaken() || f.isVarArg() ||
      f.getAddressSpace() || f.hasFnAttribute(Attribute::Naked) || f.hasFnAttribute(Attribute::AllocSize) ||
      f.hasFnAttribute("ebpfos.asm.register-abi") ||
      (f.getCallingConv()!=CallingConv::C && f.getCallingConv()!=CallingConv::Fast))return {};
  auto *sig=dyn_cast_or_null<DISubroutineType>(facts->getOperand(0));
  auto *rows=dyn_cast_or_null<MDNode>(facts->getOperand(1));
  if(!sig || !rows || rows->getNumOperands()!=f.arg_size()+1 || rows->getNumOperands()>16 ||
      sig->getTypeArray().size()!=rows->getNumOperands()+1)return {};
  ObjectFormal result{sig,nullptr,0,{}};SmallVector<bool,16> used(f.arg_size(),false);
  for(unsigned i=0;i<rows->getNumOperands();++i) {
    auto *row=dyn_cast_or_null<MDNode>(rows->getOperand(i));
    auto *kind=row && row->getNumOperands()==2?mdconst::dyn_extract<ConstantInt>(row->getOperand(0)):nullptr;
    if(!kind)return {};
    if(kind->isZero()) {
      auto *n=mdconst::dyn_extract<ConstantInt>(row->getOperand(1));
      if(!n || n->getValue().getActiveBits()>32 || n->getZExtValue()>=f.arg_size() || used[n->getZExtValue()])return {};
      unsigned slot=n->getZExtValue();used[slot]=true;result.arguments.push_back(slot);
      if(!ebpfos::nativeFormalType(dyn_cast_or_null<DIType>(sig->getTypeArray()[i+1]),f.getArg(slot)->getType()))return {};
    } else if(kind->isOne()) {
      auto *value=dyn_cast_or_null<ValueAsMetadata>(row->getOperand(1));
      auto *g=value?dyn_cast<GlobalVariable>(value->getValue()):nullptr;
      if(result.object || !g || !permanentZeroObject(*g) ||
          !ebpfos::nativeFormalType(dyn_cast_or_null<DIType>(sig->getTypeArray()[i+1]),g->getType()))return {};
      result.object=g;result.index=i;
    } else return {};
  }
  if(!result.object || llvm::any_of(used,[](bool x){return !x;}))return {};
  return result;
}
// LLVM pointers are opaque: compare the complete allocated representation,
// including every embedded record offset and array extent, before fixing a
// source object to the existing native allocation. Pointee graphs are not
// substituted into a BPF parameter; no pointer parameter remains for this slot.
inline bool sameObjectStorage(llvm::Type *a,llvm::Type *b,const llvm::DataLayout &dl) {
  using namespace llvm;
  if(!a->isSized() || !b->isSized() || a->getTypeID()!=b->getTypeID() ||
      dl.getTypeAllocSize(a)!=dl.getTypeAllocSize(b) || dl.getABITypeAlign(a)!=dl.getABITypeAlign(b))return false;
  if(a->isIntegerTy())return a->getIntegerBitWidth()==b->getIntegerBitWidth();
  if(a->isPointerTy())return a->getPointerAddressSpace()==b->getPointerAddressSpace();
  if(auto *x=dyn_cast<ArrayType>(a)) {
    auto *y=cast<ArrayType>(b);return x->getNumElements()==y->getNumElements() && sameObjectStorage(x->getElementType(),y->getElementType(),dl);
  }
  auto *x=dyn_cast<StructType>(a),*y=dyn_cast<StructType>(b);
  if(!x || !y || x->isOpaque() || y->isOpaque() || x->isPacked()!=y->isPacked() || x->getNumElements()!=y->getNumElements())return false;
  auto *xs=dl.getStructLayout(x),*ys=dl.getStructLayout(y);
  for(unsigned i=0;i<x->getNumElements();++i)
    if(xs->getElementOffset(i)!=ys->getElementOffset(i) || !sameObjectStorage(x->getElementType(i),y->getElementType(i),dl))return false;
  return true;
}
}
