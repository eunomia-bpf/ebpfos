// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "native_data.h"
#include "native_alias.h"
#include "native_public_padding.h"
#include "native_public_storage.h"
#include <llvm/IR/Operator.h>
#include <llvm/IR/GetElementPtrTypeIterator.h>

namespace ebpfos::native_set {
// LLVM permits a source global unnamed_addr constant to merge into an equal
// constant whose address is significant. ConstantMerge then keeps the latter's
// address property. Only the source must promise address insignificance;
// requiring it again on the original rejects that ordinary LLVM result.
// This applies only to complete equal byte arrays with no relocations.
inline bool sameNativeMergeableBytes(const llvm::Constant *source,const llvm::Constant *original) {
 using namespace llvm;
 auto *a=dyn_cast_or_null<GlobalVariable>(source),*b=dyn_cast_or_null<GlobalVariable>(original);
 if(!a || !b || !a->isConstant() || !b->isConstant() ||
    !a->hasInitializer() || !b->hasInitializer() ||
    !a->hasGlobalUnnamedAddr() ||
    a->isInterposable() || b->isInterposable() ||
    a->isThreadLocal() || b->isThreadLocal() ||
    a->isExternallyInitialized() || b->isExternallyInitialized() ||
    a->getAddressSpace() || b->getAddressSpace() ||
    a->getAlign()!=b->getAlign() || a->getSection()!=b->getSection() ||
    a->getParent()->getDataLayoutStr()!=b->getParent()->getDataLayoutStr() ||
    a->getValueType()!=b->getValueType())return false;
 auto *array=dyn_cast<ArrayType>(a->getValueType());
 if(!array || !array->getElementType()->isIntegerTy(8))return false;
 auto *left=a->getInitializer(),*right=b->getInitializer();
 if(isa<ConstantAggregateZero>(left))return isa<ConstantAggregateZero>(right);
 auto *bytesA=dyn_cast<ConstantDataArray>(left),*bytesB=dyn_cast<ConstantDataArray>(right);
 return bytesA && bytesB && bytesA->getRawDataValues()==bytesB->getRawDataValues();
}

// Compare address values in an original allocation, not callable imports.
// The caller checks its complete storage and C type, and establishes its
// identity by a strong public symbol or the checked original private alias.
// This neither publishes a callback nor grants a function-call contract.
inline bool sameNativePublicFunctionAddress(const llvm::Function &source,
 const llvm::Function &original,const llvm::GlobalVariable &sourceObject,
 const llvm::GlobalVariable &originalObject) {
 using namespace llvm;
 if(source.isInterposable() || original.isInterposable() || original.isDeclaration() ||
    source.getAddressSpace()!=original.getAddressSpace())return false;
 auto *a=source.getSubprogram(),*b=original.getSubprogram();
 if(!b || !b->isDefinition())return false;
 auto named=[&](StringRef name) {
  auto *value=original.getParent()->getNamedValue(name);
  if(auto *alias=dyn_cast_or_null<GlobalAlias>(value))return nativeAliasTarget(*alias);
  return dyn_cast_or_null<Function>(value);
 };
 // Strong public C symbols retain their exact linker identity, including
 // explicit assembler names. A source declaration needs no invented debug
 // prototype: only its address is compared, and the table's C type is intact.
 if(source.hasExternalLinkage() && (!a || !a->isLocalToUnit()) && !b->isLocalToUnit())
  return named(source.getName())==&original;
 // Private names alone are ambiguous across C units. The original object
 // anchors each private definition to its actual owning unit, even when the
 // replacement source file has a different name. Never remove LTO suffixes.
 auto *x=nativeDataSource(const_cast<GlobalVariable &>(sourceObject));
 auto *y=nativeDataSource(const_cast<GlobalVariable &>(originalObject));
 auto *unitX=x?dyn_cast_or_null<DICompileUnit>(x->getScope()):nullptr;
 auto *unitY=y?dyn_cast_or_null<DICompileUnit>(y->getScope()):nullptr;
 auto sameFile=[](const DIFile *left,const DIFile *right) {
  return left && right && left->getFilename()==right->getFilename() &&
   left->getDirectory()==right->getDirectory();
 };
 if(!a || !a->isDefinition() || !a->isLocalToUnit() || !b->isLocalToUnit() ||
    !unitX || !unitY || a->getUnit()!=unitX || b->getUnit()!=unitY ||
    a->getName().empty() || a->getName()!=b->getName() ||
    !a->getLine() || a->getLine()!=b->getLine() ||
    !(sameFile(a->getFile(),b->getFile()) ||
      (sameFile(a->getFile(),x->getFile()) && sameFile(b->getFile(),y->getFile()))))return false;
 // The existing ordinary export may be the definition's retained IR name.
 // Follow the actual typed alias/body, not a guessed shortened symbol.
 return named(source.getName())==&original ||
  named("__ebpfos_native_import_"+source.getName().str())==&original;
}

using NativeInitializerPairs=std::set<std::pair<const llvm::GlobalVariable *,const llvm::GlobalVariable *>>;
inline bool sameNativePublicConstantImpl(const llvm::Constant *,const llvm::Constant *,
 const llvm::GlobalVariable &,const llvm::GlobalVariable &,uint64_t,uint64_t,NativeInitializerPairs &);

// A direct strong public symbol denotes the same original allocation. A
// declaration contributes no new initializer. Definitions retain the complete
// storage contract and, for read-only data, their entire initializer graph.
inline bool sameNativePublicDataAddress(const llvm::GlobalVariable &source,
 const llvm::GlobalVariable &original,NativeInitializerPairs &active) {
 using namespace llvm;
 auto &a=const_cast<GlobalVariable &>(source),&b=const_cast<GlobalVariable &>(original);
 if(!nativePublicData(b)||!source.hasExternalLinkage()||source.isInterposable()||
    source.isThreadLocal()||source.getAddressSpace()||source.isExternallyInitialized()||
    source.getName()!=original.getName()||source.isConstant()!=original.isConstant()||
    source.getParent()->getDataLayoutStr()!=original.getParent()->getDataLayoutStr())return false;
 if(source.isDeclaration())
  return (!source.getAlign()||source.getAlign()==original.getAlign())&&
   (source.getSection().empty()||source.getSection()==original.getSection())&&
   sameObjectStorage(source.getValueType(),original.getValueType(),source.getParent()->getDataLayout());
 if(!sameNativePublicDataStorage(a,b))return false;
 if(!source.isConstant())return true;
 auto pair=std::make_pair(&source,&original);
 // Revisiting an active pair closes a cycle of already checked original
 // symbols/types. Every remaining field is still compared by its first visit;
 // failed branches leave no cached success for another path.
 if(!active.insert(pair).second)return true;
 bool equal=sameNativePublicConstantImpl(source.getInitializer(),original.getInitializer(),
  source,original,0,0,active);
 active.erase(pair);return equal;
}

// A private pointer inside an imported original object stays an address in
// that original allocation graph. The enclosing object anchors each target
// to its own C unit; a private linker name alone is never an identity. This
// grants no independent import, copy, dereference or callable contract.
inline bool sameNativePrivateDataAddress(const llvm::GlobalVariable &source,
 const llvm::GlobalVariable &original,const llvm::GlobalVariable &sourceObject,
 const llvm::GlobalVariable &originalObject,NativeInitializerPairs &active) {
 using namespace llvm;
 auto &a=const_cast<GlobalVariable &>(source),&b=const_cast<GlobalVariable &>(original);
 if(!source.hasLocalLinkage()||!original.hasLocalLinkage()||
    !source.hasInitializer()||!original.hasInitializer()||
    source.isInterposable()||original.isInterposable()||
    source.isThreadLocal()||original.isThreadLocal()||
    source.getAddressSpace()||original.getAddressSpace()||
    source.isExternallyInitialized()||original.isExternallyInitialized()||
    source.isConstant()!=original.isConstant()||source.getAlign()!=original.getAlign()||
    source.getSection()!=original.getSection()||
    source.getParent()->getDataLayoutStr()!=original.getParent()->getDataLayoutStr()||
    !sameObjectStorage(source.getValueType(),original.getValueType(),source.getParent()->getDataLayout()))return false;
 auto *x=nativeDataSource(a),*y=nativeDataSource(b);
 auto *ownerX=nativeDataSource(const_cast<GlobalVariable &>(sourceObject));
 auto *ownerY=nativeDataSource(const_cast<GlobalVariable &>(originalObject));
 auto *unitX=ownerX?dyn_cast_or_null<DICompileUnit>(ownerX->getScope()):nullptr;
 auto *unitY=ownerY?dyn_cast_or_null<DICompileUnit>(ownerY->getScope()):nullptr;
 auto sameFile=[](const DIFile *left,const DIFile *right) {
  return left&&right&&left->getFilename()==right->getFilename()&&
   left->getDirectory()==right->getDirectory();
 };
 if(!x||!y||!x->isLocalToUnit()||!y->isLocalToUnit()||
    !unitX||!unitY||x->getScope()!=unitX||y->getScope()!=unitY||
    x->getName().empty()||x->getName()!=y->getName()||
    !x->getLine()||x->getLine()!=y->getLine()||
    !(sameFile(x->getFile(),y->getFile())||
      (sameFile(x->getFile(),ownerX->getFile())&&sameFile(y->getFile(),ownerY->getFile()))))return false;
 std::set<std::pair<DIType *,DIType *>> seen;
 if(!component_link::sameSourceType(x->getType(),y->getType(),seen,true,true))return false;
 if(!source.isConstant())return true;
 auto pair=std::make_pair(&source,&original);
 if(!active.insert(pair).second)return true;
 bool equal=sameNativePublicConstantImpl(source.getInitializer(),original.getInitializer(),
  source,original,0,0,active);
 active.erase(pair);return equal;
}

// Evaluate every typed index without wrapping the target's index width.
// Each intermediate address stays within the original allocation, including
// one-past. This also discharges inbounds when LLVM changes a byte GEP into
// an array/record GEP. An inrange subobject promise remains unsupported.
inline std::optional<uint64_t> nativeDataOffset(const llvm::GEPOperator &gep,
 const llvm::DataLayout &layout,uint64_t bytes) {
 using namespace llvm;
 unsigned bits=layout.getIndexTypeSizeInBits(gep.getType());
 if(bits>64||gep.getInRangeIndex())return {};
 APInt offset(128,0),limit(128,bytes);
 for(auto it=gep_type_begin(&gep),end=gep_type_end(&gep);it!=end;++it) {
  auto *index=dyn_cast<ConstantInt>(it.getOperand());
  if(!index||!index->getValue().isSignedIntN(bits)||it.isVector())return {};
  APInt delta(128,0);bool overflow=false;
  if(auto *record=it.getStructTypeOrNull()) {
   if(index->isNegative()||index->getValue().getActiveBits()>32||
      index->getZExtValue()>=record->getNumElements())return {};
   delta=APInt(128,layout.getStructLayout(record)->getElementOffset(index->getZExtValue()));
  }else {
   auto *type=it.getIndexedType();if(!type->isSized())return {};
   auto stride=layout.getTypeAllocSize(type);if(stride.isScalable())return {};
   delta=index->getValue().sextOrTrunc(128).smul_ov(APInt(128,stride.getFixedValue()),overflow);
  }
  if(overflow||!delta.isSignedIntN(bits))return {};
  offset=offset.sadd_ov(delta,overflow);
  if(overflow||!offset.isSignedIntN(bits)||offset.isNegative()||offset.ugt(limit))return {};
 }
 return offset.getZExtValue();
}

// Compare addresses in the checked original allocation, not GEP spellings.
// This grants no access to the addressed bytes and emits no arithmetic.
inline bool sameNativeDataOffset(const llvm::ConstantExpr &source,
 const llvm::ConstantExpr &original,const llvm::GlobalVariable &sourceObject,
 const llvm::GlobalVariable &originalObject,NativeInitializerPairs &active) {
 using namespace llvm;
 auto *a=dyn_cast<GEPOperator>(&source),*b=dyn_cast<GEPOperator>(&original);
 if(!a||!b||a->getType()!=b->getType()||
    sourceObject.getParent()->getDataLayoutStr()!=originalObject.getParent()->getDataLayoutStr())return false;
 auto &layout=sourceObject.getParent()->getDataLayout();
 auto *left=dyn_cast<GlobalVariable>(a->getPointerOperand());
 auto *right=dyn_cast<GlobalVariable>(b->getPointerOperand());
 if(!left||!right||!left->getValueType()->isSized()||!right->getValueType()->isSized())return false;
 auto size=layout.getTypeAllocSize(left->getValueType()),otherSize=layout.getTypeAllocSize(right->getValueType());
 if(size.isScalable()||otherSize!=size)return false;
 auto x=nativeDataOffset(*a,layout,size.getFixedValue()),y=nativeDataOffset(*b,layout,size.getFixedValue());
 if(!x||!y||*x!=*y)return false;
 return sameNativePublicConstantImpl(left,right,sourceObject,originalObject,0,0,active);
}

// Linux stores addresses in pointer-sized integer fields and integer markers
// in pointer fields. Compare the complete cast, never strip it: the direction,
// integral pointer representation and exact width must agree. Its operand
// still needs the ordinary original-allocation or exact-value comparison.
// This proves initializer equality only, not a pointer access or call contract.
inline bool sameNativeAddressCast(const llvm::ConstantExpr &source,
 const llvm::ConstantExpr &original,const llvm::GlobalVariable &sourceObject,
 const llvm::GlobalVariable &originalObject,NativeInitializerPairs &active) {
 using namespace llvm;
 unsigned opcode=source.getOpcode();
 if((opcode!=Instruction::PtrToInt && opcode!=Instruction::IntToPtr) ||
    opcode!=original.getOpcode() || source.getType()!=original.getType() ||
    source.getOperand(0)->getType()!=original.getOperand(0)->getType() ||
    sourceObject.getParent()->getDataLayoutStr()!=originalObject.getParent()->getDataLayoutStr())return false;
 auto *pointer=dyn_cast<PointerType>(opcode==Instruction::PtrToInt?
  source.getOperand(0)->getType():source.getType());
 auto *integer=dyn_cast<IntegerType>(opcode==Instruction::PtrToInt?
  source.getType():source.getOperand(0)->getType());
 const auto &layout=sourceObject.getParent()->getDataLayout();
 if(!pointer || !integer || pointer->getAddressSpace() ||
    layout.isNonIntegralPointerType(pointer) ||
    integer->getBitWidth()!=layout.getPointerSizeInBits(pointer->getAddressSpace()))return false;
 return sameNativePublicConstantImpl(dyn_cast<Constant>(source.getOperand(0)),
  dyn_cast<Constant>(original.getOperand(0)),sourceObject,originalObject,0,0,active);
}

inline bool sameNativePublicConstantImpl(const llvm::Constant *source,const llvm::Constant *original,
 const llvm::GlobalVariable &sourceObject,const llvm::GlobalVariable &originalObject,
 uint64_t sourceOffset,uint64_t originalOffset,NativeInitializerPairs &active) {
 using namespace llvm;
 if(sameNativeConstant(source,original))return true;
 if(!source || !original)return false;
 if(sameNativePublicPaddingByte(source,original,sourceObject,originalObject,sourceOffset,originalOffset))return true;
 if(sameNativeMergeableBytes(source,original))return true;
 if(auto *expression=dyn_cast<ConstantExpr>(source)) {
  auto *other=dyn_cast<ConstantExpr>(original);
  return other&&(sameNativeDataOffset(*expression,*other,sourceObject,originalObject,active)||
   sameNativeAddressCast(*expression,*other,sourceObject,originalObject,active));
 }
 if(auto *global=dyn_cast<GlobalVariable>(source)) {
  auto *other=dyn_cast<GlobalVariable>(original);
  return other&&(sameNativePublicDataAddress(*global,*other,active)||
   sameNativePrivateDataAddress(*global,*other,sourceObject,originalObject,active));
 }
 if(isa<ConstantPointerNull>(source))
  return isa<ConstantPointerNull>(original) && source->getType()==original->getType();
 if(auto *function=dyn_cast<Function>(source)) {
  auto *other=dyn_cast<Function>(original);
  return other && sameNativePublicFunctionAddress(*function,*other,sourceObject,originalObject);
 }
 uint64_t count=0;
 if(auto *array=dyn_cast<ArrayType>(source->getType())) {
  auto *other=dyn_cast<ArrayType>(original->getType());
  if(!other || array->getNumElements()!=other->getNumElements())return false;
  count=array->getNumElements();
 }else if(auto *record=dyn_cast<StructType>(source->getType())) {
  auto *other=dyn_cast<StructType>(original->getType());
  if(!other || record->getNumElements()!=other->getNumElements())return false;
  count=record->getNumElements();
 }else return false;
 for(uint64_t i=0;i<count;++i) {
  auto a=nativeInitializerElementOffset(*source,i,sourceObject.getParent()->getDataLayout());
  auto b=nativeInitializerElementOffset(*original,i,originalObject.getParent()->getDataLayout());
  if(!a || !b || *a>UINT64_MAX-sourceOffset || *b>UINT64_MAX-originalOffset)return false;
  if(!sameNativePublicConstantImpl(source->getAggregateElement(i),original->getAggregateElement(i),
      sourceObject,originalObject,sourceOffset+*a,originalOffset+*b,active))return false;
 }
 return true;
}
inline bool sameNativePublicConstant(const llvm::Constant *source,const llvm::Constant *original,
 const llvm::GlobalVariable &sourceObject,const llvm::GlobalVariable &originalObject,
 uint64_t sourceOffset=0,uint64_t originalOffset=0) {
 NativeInitializerPairs active;
 return sameNativePublicConstantImpl(source,original,sourceObject,originalObject,sourceOffset,originalOffset,active);
}
} // namespace ebpfos::native_set
