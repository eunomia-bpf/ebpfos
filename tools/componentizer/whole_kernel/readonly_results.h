// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "../idioms/bounded_writer_offsets.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/ADT/ScopeExit.h"
#include "llvm/IR/Operator.h"
#include "llvm/IR/Module.h"
#include <functional>
#include <optional>

namespace ebpfos {
inline bool readonlyScalarStorage(llvm::Type *type,unsigned depth=0) {
  using namespace llvm;
  if(!type || depth>=32 || !type->isSized())return false;
  if(type->isIntegerTy() || type->isFloatingPointTy())return true;
  if(auto *array=dyn_cast<ArrayType>(type))return readonlyScalarStorage(array->getElementType(),depth+1);
  if(auto *record=dyn_cast<StructType>(type)) {
    for(Type *field:record->elements())if(!readonlyScalarStorage(field,depth+1))return false;
    return true;
  }
  return false;
}
inline bool readonlyScalarDescription(llvm::DIType *type,unsigned depth=0) {
  using namespace llvm;
  if(!type || depth>=32)return false;
  if(auto *derived=dyn_cast<DIDerivedType>(type)) {
    unsigned tag=derived->getTag();
    return (tag==dwarf::DW_TAG_typedef || tag==dwarf::DW_TAG_const_type ||
        tag==dwarf::DW_TAG_volatile_type || tag==dwarf::DW_TAG_restrict_type) &&
        readonlyScalarDescription(derived->getBaseType(),depth+1);
  }
  if(!type->getSizeInBits())return false;
  if(isa<DIBasicType>(type) || type->getTag()==dwarf::DW_TAG_enumeration_type)return true;
  auto *record=dyn_cast<DICompositeType>(type);if(!record)return false;
  if(record->getTag()==dwarf::DW_TAG_array_type)
    return readonlyScalarDescription(record->getBaseType(),depth+1);
  if(record->getTag()!=dwarf::DW_TAG_structure_type)return false;
  for(DINode *node:record->getElements()) {
    auto *field=dyn_cast<DIDerivedType>(node);
    if(!field || field->getTag()!=dwarf::DW_TAG_member || field->isStaticMember())continue;
    if(!readonlyScalarDescription(field->getBaseType(),depth+1))return false;
  }
  return true;
}
// Infer only an extent. The verifier independently checks storage and lifetime.
inline std::optional<uint64_t> readonlyResultExtent(llvm::Value *value,
                                                   const llvm::DataLayout &layout, bool kernelOnly=false) {
  using namespace llvm;
    SmallPtrSet<Value *,16> active;
    std::function<std::optional<uint64_t>(Value *)> remaining=[&](Value *value)->std::optional<uint64_t> {
      if(!active.insert(value).second)return {};
      auto pop=make_scope_exit([&]{active.erase(value);});
      int64_t offset=0;Value *base=GetPointerBaseWithConstantOffset(value,offset,layout);
      uint64_t bytes=UINT64_MAX;
      if(auto *gep=dyn_cast<GetElementPtrInst>(base)) {
        WriterOffsets range{offset,offset};
        do {
          if(!advanceWriterOffsets(*gep,layout,range))return {};
          int64_t prefix=0;
          base=GetPointerBaseWithConstantOffset(gep->getPointerOperand(),prefix,layout);
          if(__builtin_add_overflow(range.low,prefix,&range.low) ||
              __builtin_add_overflow(range.high,prefix,&range.high))return {};
          gep=dyn_cast<GetElementPtrInst>(base);
        } while(gep);
        auto count=remaining(base);
        // Describe the suffix common to every original-source offset. The
        // verifier proves the actual pointer and bounds independently.
        if(!count || range.low<0 ||
            uint64_t(range.high)>=*count)return {};
        return *count-uint64_t(range.high);
      } else if(auto *global=dyn_cast<GlobalVariable>(base)) {
        Type *storage=global->getValueType();
        // The native binder may retain a one-field scalar storage view.
        // Its zero-offset field must occupy the complete allocation.
        while(auto *record=dyn_cast<StructType>(storage)) {
          if(record->isOpaque() || !record->isSized() || record->getNumElements()!=1 ||
              layout.getStructLayout(record)->getElementOffset(0) ||
              layout.getTypeAllocSize(record)!=layout.getTypeAllocSize(record->getElementType(0)))break;
          storage=record->getElementType(0);
        }
        // A native declaration describes an extent, never its lifetime.
        // The verifier establishes that fact from the resolved storage.
        if((kernelOnly && global->getSection()!=".ksyms") || !global->isConstant() ||
            (!global->hasInitializer() && global->getSection()!=".ksyms") || global->isThreadLocal() ||
            global->getAddressSpace() || !readonlyScalarStorage(storage))return {};
        auto size=layout.getTypeAllocSize(storage);
        if(size.isScalable())return {};
        bytes=size.getFixedValue();
      } else if(auto *call=dyn_cast<CallBase>(base)) {
        auto *callee=call->getCalledFunction();
        if(!callee || callee->isDeclaration() || call->hasOperandBundles())return {};
        auto *description=callee->getSubprogram();unsigned found=0;
        auto *annotations=description ? dyn_cast_or_null<MDNode>(description->getRawAnnotations()):nullptr;
        if(annotations)for(const auto &operand:annotations->operands()) {
          auto *pair=dyn_cast_or_null<MDNode>(operand.get());
          auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast_or_null<MDString>(pair->getOperand(0)):nullptr;
          auto *value=kind ? dyn_cast_or_null<MDString>(pair->getOperand(1)):nullptr;
          if(!kind || kind->getString()!="btf_decl_tag" || !value)continue;
          StringRef text=value->getString();uint64_t count;
          bool kernel=text.consume_front("ret:ro_kernel_mem:");
          if(!kernel && !text.consume_front("ret:ro_mem:"))continue;
          if(kernelOnly && !kernel)return {};
          if(++found!=1 || text.getAsInteger(10,count) || !count || count>UINT32_MAX)return {};
          bytes=count;
        }
        if(found!=1)return {};
      } else {
        SmallVector<Value *,4> choices;
        if(auto *phi=dyn_cast<PHINode>(base))for(Value *incoming:phi->incoming_values())choices.push_back(incoming);
        else if(auto *select=dyn_cast<SelectInst>(base))choices={select->getTrueValue(),select->getFalseValue()};
        else return {};
        if(choices.empty())return {};
        for(Value *choice:choices) {
          auto count=remaining(choice);if(!count)return {};
          bytes=std::min(bytes,*count);
        }
      }
      if(offset<0 || uint64_t(offset)>=bytes)return {};
      return bytes-uint64_t(offset);
    };
  return remaining(value);
}
// Describe actual scalar storage and its bounded suffixes. The verifier checks every
// return against stable storage; the tag never establishes provenance.
inline unsigned describeReadonlyResults(llvm::Module &module) {
  using namespace llvm;
  unsigned changed=0;const auto &layout=module.getDataLayout();
  bool progress;
  do {
  progress=false;
  for(Function &function:module) {
    auto *scope=function.getSubprogram();
    if(function.isDeclaration() || function.hasLocalLinkage() || !scope ||
        !function.getReturnType()->isPointerTy() ||
        function.getReturnType()->getPointerAddressSpace())continue;
    // A physical pointer with an erased/debug scalar result is not this ABI.
    auto plain=[](DIType *type) {
      while(auto *part=dyn_cast_or_null<DIDerivedType>(type)) {
        unsigned tag=part->getTag();
        if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
            tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
        type=part->getBaseType();
      }
      return type;
    };
    if(!scope->getType() || !scope->getType()->getTypeArray().size())continue;
    auto *pointer=dyn_cast_or_null<DIDerivedType>(plain(dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[0])));
    if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
        pointer->getDWARFAddressSpace() || pointer->getSizeInBits()!=layout.getPointerSizeInBits(0) ||
        !readonlyScalarDescription(plain(pointer->getBaseType())))continue;
    auto *object=plain(pointer->getBaseType());
    uint64_t minimum=(object->getSizeInBits()+7)/8;
    uint64_t extent=UINT64_MAX,declared=0;bool valid=true,returned=false,kernelResult=true;
    unsigned weakCount=0;bool strong=false;unsigned weakIndex=0;
    SmallVector<Metadata *,4> tags;
    if(auto *annotations=dyn_cast_or_null<MDNode>(scope->getRawAnnotations()))
      for(const auto &operand:annotations->operands()) {
        tags.push_back(operand.get());
        auto *pair=dyn_cast_or_null<MDNode>(operand.get());
        auto *value=pair && pair->getNumOperands()==2 ? dyn_cast_or_null<MDString>(pair->getOperand(1)):nullptr;
        if(value) {
          StringRef text=value->getString();
          strong|=text.starts_with("ret:ro_kernel_mem:");
          if(text.consume_front("ret:ro_mem:")) {
            ++weakCount;weakIndex=tags.size()-1;
            if(text.getAsInteger(10,declared))valid=false;
          }
        }
      }
    if(strong || weakCount>1 || !valid || (weakCount && !declared))continue;
    for(Instruction &instruction:instructions(function))if(auto *ret=dyn_cast<ReturnInst>(&instruction)) {
      returned=true;auto count=readonlyResultExtent(ret->getReturnValue(),layout);
      if(!count) {valid=false;break;}
      extent=std::min(extent,*count);
      kernelResult &= readonlyResultExtent(ret->getReturnValue(),layout,true).has_value();
    }
    if(!valid || !returned || !extent || extent<minimum || extent>UINT32_MAX)continue;
    // Upgrade only a satisfied existing extent. Never shrink an explicit
    // pre-existing result contract to make a shorter buffer pass.
    if(weakCount) {
      if(!kernelResult || extent<declared || declared<minimum)continue;
      extent=declared;
    }
    auto *tag=MDTuple::get(module.getContext(),{
        MDString::get(module.getContext(),"btf_decl_tag"),
        MDString::get(module.getContext(),
          (kernelResult ? "ret:ro_kernel_mem:" : "ret:ro_mem:")+std::to_string(extent))});
    if(weakCount)tags[weakIndex]=tag;
    else tags.push_back(tag);
    auto *next=DISubprogram::getDistinct(module.getContext(),scope->getScope(),scope->getName(),
        scope->getLinkageName(),scope->getFile(),scope->getLine(),scope->getType(),
        scope->getScopeLine(),scope->getContainingType(),scope->getVirtualIndex(),
        scope->getThisAdjustment(),scope->getFlags(),scope->getSPFlags(),scope->getUnit(),
        scope->getTemplateParams(),scope->getDeclaration(),nullptr,scope->getThrownTypes(),
        MDTuple::get(module.getContext(),tags),scope->getTargetFuncName());
    rebaseDebugSubprogram(function,next);++changed;progress=true;
  }
  } while(progress);
  return changed;
}

// Describe an exact argument-relative address, not a pointee capability.
// The verifier checks every exit against the entry identity. Callers retain
// their own bounds, qualifiers, scope and lifetime rather than a fresh pointer.
inline unsigned describeArgumentResults(llvm::Module &module) {
  using namespace llvm;
  unsigned changed=0;
  for(Function &function:module) {
    auto *scope=function.getSubprogram();
    if(function.isDeclaration() || function.hasLocalLinkage() || !scope ||
        !scope->getType() || !function.getReturnType()->isPointerTy() ||
        function.getReturnType()->getPointerAddressSpace())continue;
    auto signature=scope->getType()->getTypeArray();
    if(signature.size()!=function.arg_size()+1)continue;
    auto *saved=function.getMetadata("ebpfos.source.value-abi");
    auto *source=saved && saved->getNumOperands()==1 ?
        dyn_cast_or_null<DISubroutineType>(saved->getOperand(0)) : nullptr;
    auto sourceTypes=source ? source->getTypeArray() : signature;
    DIType *resultView=sourceTypes.size() ? dyn_cast_or_null<DIType>(sourceTypes[0]):nullptr;
    DIType *result=resultView;
    while(auto *alias=dyn_cast_or_null<DIDerivedType>(result)) {
      unsigned tag=alias->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      result=alias->getBaseType();
    }
    auto *pointer=dyn_cast_or_null<DIDerivedType>(result);
    if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
        pointer->getDWARFAddressSpace() ||
        pointer->getSizeInBits()!=module.getDataLayout().getPointerSizeInBits(0))continue;
    SmallVector<Metadata *,4> tags;bool described=false;
    if(auto *annotations=dyn_cast_or_null<MDNode>(scope->getRawAnnotations()))
      for(const auto &operand:annotations->operands()) {
        tags.push_back(operand.get());
        auto *pair=dyn_cast_or_null<MDNode>(operand.get());
        auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast_or_null<MDString>(pair->getOperand(0)):nullptr;
        auto *value=kind ? dyn_cast_or_null<MDString>(pair->getOperand(1)):nullptr;
        described|=kind && kind->getString()=="btf_decl_tag" && value && value->getString().starts_with("ret:");
      }
    if(described)continue;
    std::optional<std::pair<unsigned,int64_t>> origin;
    bool nullable=false;
    SmallPtrSet<Value *,16> active;
    auto same=[&](auto &&self,Value *value,int64_t displacement)->bool {
      if(isa<ConstantPointerNull>(value)) {nullable=true;return displacement==0;}
      if(!active.insert(value).second)return false;
      auto pop=make_scope_exit([&]{active.erase(value);});
      int64_t offset=0;
      Value *base=GetPointerBaseWithConstantOffset(value,offset,module.getDataLayout());
      if(__builtin_add_overflow(displacement,offset,&displacement) ||
          displacement<INT32_MIN || displacement>INT32_MAX)return false;
      if(auto *argument=dyn_cast<Argument>(base)) {
        if(argument->getParent()!=&function || !argument->getType()->isPointerTy() ||
            argument->getType()->getPointerAddressSpace() ||
            argument->hasByValAttr() || argument->hasAttribute(Attribute::ByRef) ||
            argument->hasStructRetAttr() || argument->hasInAllocaAttr() ||
            argument->hasPreallocatedAttr())return false;
        std::pair<unsigned,int64_t> candidate{argument->getArgNo(),displacement};
        if(!origin)origin=candidate;
        return origin==candidate;
      }
      if(auto *phi=dyn_cast<PHINode>(base)) {
        if(!phi->getNumIncomingValues())return false;
        for(Value *incoming:phi->incoming_values())if(!self(self,incoming,displacement))return false;
        return true;
      }
      if(auto *select=dyn_cast<SelectInst>(base))
        return self(self,select->getTrueValue(),displacement) &&
            self(self,select->getFalseValue(),displacement);
      return false;
    };
    bool valid=true,returned=false;
    for(Instruction &instruction:instructions(function))if(auto *ret=dyn_cast<ReturnInst>(&instruction)) {
      returned=true;
      if(!same(same,ret->getReturnValue(),0)){valid=false;break;}
    }
    if(!valid || !returned || !origin)continue;
    tags.push_back(MDTuple::get(module.getContext(),{MDString::get(module.getContext(),"btf_decl_tag"),
        MDString::get(module.getContext(),std::string(nullable ? "ret:arg_or_null:":"ret:arg:")+
            std::to_string(origin->first)+":"+std::to_string(origin->second))}));
    // The source boundary retains pointer-valued machine results while its
    // BTF result can still be the old scalar address view. Restore only that
    // return slot, together with an independently checked result obligation.
    SmallVector<Metadata *,8> types;
    for(auto *type:signature)types.push_back(type);
    types[0]=resultView;
    auto *interface=DISubroutineType::get(module.getContext(),scope->getType()->getFlags(),
        scope->getType()->getCC(),MDTuple::get(module.getContext(),types));
    auto *next=DISubprogram::getDistinct(module.getContext(),scope->getScope(),scope->getName(),
        scope->getLinkageName(),scope->getFile(),scope->getLine(),interface,scope->getScopeLine(),
        scope->getContainingType(),scope->getVirtualIndex(),scope->getThisAdjustment(),scope->getFlags(),
        scope->getSPFlags(),scope->getUnit(),scope->getTemplateParams(),scope->getDeclaration(),nullptr,
        scope->getThrownTypes(),MDTuple::get(module.getContext(),tags),scope->getTargetFuncName());
    rebaseDebugSubprogram(function,next);++changed;
  }
  return changed;
}
} // namespace ebpfos
