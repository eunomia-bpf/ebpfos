// SPDX-License-Identifier: GPL-2.0-only
// Internal helpers for the LLVM matching-image BTF analysis.
#ifndef EBPFOS_BTF_STORAGE_TYPES_H
#define EBPFOS_BTF_STORAGE_TYPES_H
// Native VARs describe allocated storage, not a function's register ABI.
// Check every physical field and array bound; LLVM may include explicit byte
// padding and merge identified records with identical physical layouts.
static bool matchesStorage(ImageTypes &types, Type *value, unsigned id) {
  if (auto *record=dyn_cast<StructType>(value))
    if (record->containsScalableVectorType())return false;
  if (!value->isIntegerTy() && !value->isPointerTy() && !value->isArrayTy() && !value->isStructTy())return false;
  auto *native=types.image.type(types.image.strip(id));
  int64_t bytes=btf__resolve_size(types.image.data,id);
  if (!native || !value->isSized() || bytes<0 ||
      types.layout.getTypeAllocSize(value).isScalable() ||
      types.layout.getTypeAllocSize(value).getFixedValue()!=uint64_t(bytes))return false;
  if (btf_is_int(native) || btf_is_enum(native) || btf_is_enum64(native) || btf_is_ptr(native))
    return matches(types,value,id);
  if (btf_is_array(native)) {
    auto *array=dyn_cast<ArrayType>(value);auto *bound=btf_array(native);
    return array && array->getNumElements()==bound->nelems &&
        matchesStorage(types,array->getElementType(),bound->type);
  }
  auto *record=dyn_cast<StructType>(value);
  if (!record || (!btf_is_struct(native) && !btf_is_union(native)))return false;
  auto *layout=types.layout.getStructLayout(record);
  if (btf_is_union(native)) {
    // Clang represents a union by one full-sized alternative. Do not guess
    // a representation from bytes or from a smaller member plus padding.
    if (record->getNumElements()!=1 || layout->getElementOffset(0)!=0)return false;
    for (unsigned i=0;i<btf_vlen(native);++i)
      if (!btf_member_bitfield_size(native,i) &&
          matchesStorage(types,record->getElementType(0),btf_members(native)[i].type))return true;
    return false;
  }
  SmallVector<bool,16> occupied(record->getNumElements(),false);
  SmallVector<std::pair<uint64_t,uint64_t>,16> spans;
  for (unsigned i=0;i<btf_vlen(native);++i) {
    if (btf_member_bitfield_size(native,i) || btf_member_bit_offset(native,i)%8)return false;
    uint64_t offset=btf_member_bit_offset(native,i)/8;
    unsigned member=btf_members(native)[i].type;
    int64_t size=btf__resolve_size(types.image.data,member);
    if (size<0)return false;
    bool found=false;
    for (unsigned j=0;j<record->getNumElements();++j)
      if (!occupied[j] && layout->getElementOffset(j)==offset &&
          matchesStorage(types,record->getElementType(j),member)) {
        occupied[j]=true;found=true;break;
      }
    if (!found)return false;
    spans.push_back({offset,offset+uint64_t(size)});
  }
  for (unsigned i=0;i<record->getNumElements();++i)if (!occupied[i]) {
    Type *padding=record->getElementType(i);
    while (auto *array=dyn_cast<ArrayType>(padding))padding=array->getElementType();
    if (!padding->isIntegerTy(8))return false;
    uint64_t start=layout->getElementOffset(i);
    uint64_t end=start+types.layout.getTypeAllocSize(record->getElementType(i)).getFixedValue();
    for (auto span:spans)if (start<span.second && span.first<end)return false;
  }
  return true;
}
static unsigned nativeStorageRoots(Module &module,ImageTypes &types,
                                   DenseMap<GlobalVariable *,Address> &facts) {
  unsigned count=0;
  for (GlobalVariable &global:module.globals()) {
    if (!global.isDeclaration() || !global.hasExternalLinkage() ||
        global.getSection()!=".ksyms" || global.getAddressSpace()!=0)continue;
    auto ids=types.image.find(BTF_KIND_VAR,global.getName());
    if (ids.size()!=1 || types.declarationTags.count(ids[0]))continue;
    unsigned id=types.image.type(ids[0])->type;
    auto *native=types.image.type(types.image.strip(id));
    if (!native || !(btf_is_array(native) || btf_is_struct(native) || btf_is_union(native)) ||
        !matchesStorage(types,global.getValueType(),id))continue;
    SmallVector<DIGlobalVariableExpression *,2> descriptions;global.getDebugInfo(descriptions);
    bool matches=!descriptions.empty();
    for (auto *expression:descriptions)
      matches &= expression->getExpression()->getNumElements()==0 &&
          types.describesParameter(id,expression->getVariable()->getType());
    if (!matches)continue;
    facts[&global]={id,0};++count;
  }
  return count;
}
// Constant-expression GEPs are ordinary LLVM address operations too. They
// occur directly in global-field load/store operands and have no instruction
// on which to attach a fact. Resolve them with the same offset/width rules.
static std::optional<Address> constantAddress(ImageTypes &types,Value *value,
                                             const DenseMap<Value *,Address> &facts) {
  auto found=facts.find(value);if (found!=facts.end())return found->second;
  auto *expression=dyn_cast_or_null<ConstantExpr>(value);
  if (!expression || !types.addressValue(expression->getType()))return std::nullopt;
  if (auto *gep=dyn_cast<GEPOperator>(expression)) {
    APInt offset(types.layout.getIndexSizeInBits(gep->getPointerAddressSpace()),0);
    if (!gep->accumulateConstantOffset(types.layout,offset) || !offset.isSignedIntN(64))return std::nullopt;
    auto result=constantAddress(types,gep->getPointerOperand(),facts);
    int64_t next;
    if (result && !__builtin_add_overflow(result->offset,offset.getSExtValue(),&next)) {
      result->offset=next;return result;
    }
  } else if ((expression->getOpcode()==Instruction::BitCast ||
              expression->getOpcode()==Instruction::PtrToInt ||
              expression->getOpcode()==Instruction::IntToPtr) &&
             types.addressValue(expression->getOperand(0)->getType()))
    return constantAddress(types,expression->getOperand(0),facts);
  else if (expression->getOpcode()==Instruction::Add || expression->getOpcode()==Instruction::Sub) {
    auto *constant=dyn_cast<ConstantInt>(expression->getOperand(1));
    if (!constant || !constant->getValue().isSignedIntN(64))return std::nullopt;
    auto result=constantAddress(types,expression->getOperand(0),facts);
    if (!result)return std::nullopt;
    int64_t next;bool overflow=expression->getOpcode()==Instruction::Add ?
        __builtin_add_overflow(result->offset,constant->getSExtValue(),&next) :
        __builtin_sub_overflow(result->offset,constant->getSExtValue(),&next);
    if (!overflow) {result->offset=next;return result;}
  }
  return std::nullopt;
}
// bpf_this_cpu_ptr changes the CPU instance of native storage, not its VAR
// type. In particular, pointer-valued VARs are pointer *storage*: loading
// them produces the pointee, whereas the helper result still addresses a slot.
static std::optional<Address> nativePerCpuStorage(ImageTypes &types,
    Instruction &instruction,const DenseMap<Value *,Address> &facts) {
  auto *call=dyn_cast<CallInst>(&instruction);
  if (!call || !call->getType()->isPointerTy() ||
      call->getType()->getPointerAddressSpace()!=0 || call->arg_size()!=1 ||
      call->getFunctionType()->isVarArg() || call->getFunctionType()->getNumParams()!=1 ||
      !call->getArgOperand(0)->getType()->isPointerTy() ||
      call->getArgOperand(0)->getType()->getPointerAddressSpace()!=0 || call->isInlineAsm())return std::nullopt;
  auto *helper=dyn_cast<ConstantExpr>(call->getCalledOperand());
  auto *id=helper && helper->getOpcode()==Instruction::IntToPtr ?
      dyn_cast<ConstantInt>(helper->getOperand(0)) : nullptr;
  if (!id || !id->getType()->isIntegerTy(64) || id->getZExtValue()!=154)return std::nullopt;
  // The machine lowering declares the actual native per-CPU ksym. Do not
  // transfer a type from a loaded pointer, arbitrary address or another helper.
  auto *global=dyn_cast<GlobalVariable>(call->getArgOperand(0));
  if (!global || !global->isDeclaration() || !global->hasExternalLinkage() ||
      global->getSection()!=".ksyms" || !global->getMetadata("ebpfos.percpu_ksym"))return std::nullopt;
  return constantAddress(types,global,facts);
}
#endif
