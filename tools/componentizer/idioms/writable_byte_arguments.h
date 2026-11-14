// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_scalar_arguments.h"
#include "source_pointer_storage.h"
#include "bounded_writer_offsets.h"
#include "same_object_pointer_differences.h"
#include "numeric_address_uses.h"
#include "llvm/IR/Operator.h"
#include "llvm/ADT/ScopeExit.h"

namespace ebpfos {
// Integer-only records can also form output arrays. Inspect all declared
// alternatives: const, opaque, annotated and pointer storage grant no such
// byte extent. Bitfield masks and padding stay in the original instructions.
inline bool numericSequenceStorage(llvm::DIType *source,
                                   llvm::SmallPtrSetImpl<llvm::DIType *> &active) {
  using namespace llvm;
  auto *type=mutableStorageType(source);
  if(!type || !type->getSizeInBits() || !active.insert(type).second)return false;
  struct Pop {SmallPtrSetImpl<DIType *> &active;DIType *type;
    ~Pop(){active.erase(type);} } pop{active,type};
  if(auto *basic=dyn_cast<DIBasicType>(type)) {
    auto encoding=basic->getEncoding();
    return encoding==dwarf::DW_ATE_signed || encoding==dwarf::DW_ATE_unsigned ||
        encoding==dwarf::DW_ATE_signed_char || encoding==dwarf::DW_ATE_unsigned_char ||
        encoding==dwarf::DW_ATE_boolean;
  }
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record || record->isForwardDecl() || ImageTypes::hasOtherTypeAnnotations(record))return false;
  if(record->getTag()==dwarf::DW_TAG_enumeration_type)return true;
  if(record->getTag()==dwarf::DW_TAG_array_type)
    return numericSequenceStorage(record->getBaseType(),active);
  if(record->getTag()!=dwarf::DW_TAG_structure_type &&
      record->getTag()!=dwarf::DW_TAG_union_type)return false;
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member)return false;
    if(member->isStaticMember())continue;
    if(!member->getAnnotations().empty() ||
        !numericSequenceStorage(member->getBaseType(),active))return false;
  }
  return true;
}
// Relocation adjustment observes the integer difference of two addresses.
// Close its numeric uses independently of the writable footprint: no rebuilt
// pointer, escaping call, pointer slot or qualified destination is accepted.
// The original subtraction and stores stay intact; each destination still
// needs its own checked object extent at the actual BPF call.
inline bool numericByteAddressDifference(llvm::BinaryOperator &difference) {
  using namespace llvm;
  if(difference.getOpcode()!=Instruction::Sub || !difference.getType()->isIntegerTy(64))return false;
  for(Value *operand:difference.operands()) {
    auto *bits=dyn_cast<PtrToIntInst>(operand);
    if(!bits || !bits->getType()->isIntegerTy(64) || bits->getPointerAddressSpace())return false;
  }
  const auto &layout=difference.getModule()->getDataLayout();
  return numericAddressUses(difference,[&](User &user,Value &,Use &use) {
    auto *store=dyn_cast<StoreInst>(&user);
    if(!store || store->isAtomic() || &use!=&store->getOperandUse(0) ||
        !store->getValueOperand()->getType()->isIntegerTy() ||
        store->getValueOperand()->getType()->getIntegerBitWidth()>64 ||
        store->getPointerOperand()->getType()->getPointerAddressSpace())return false;
    int64_t offset=0;
    auto *destination=dyn_cast<Argument>(GetPointerBaseWithConstantOffset(
        store->getPointerOperand(),offset,layout));
    auto bytes=layout.getTypeStoreSize(store->getValueOperand()->getType());
    if(!destination || destination->getParent()!=difference.getFunction() || offset<0 ||
        bytes.isScalable() || uint64_t(offset)>UINT32_MAX-bytes.getFixedValue())return false;
    auto *source=scalarArgumentSource(*destination,false,true);
    auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(source));
    if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
        pointer->getDWARFAddressSpace() || pointer->getSizeInBits()!=64)return false;
    if(!pointer->getBaseType())return true;
    SmallPtrSet<DIType *,16> active;
    return numericSequenceStorage(pointer->getBaseType(),active);
  });
}
// A C pointer to one scalar or integer record can name an array. Bounded integer accesses
// establish the minimum complete writable byte range required by that ABI;
// they do not establish an LLVM nonnull fact or extend an incoming object.
// completeView also checks already-sized byte arrays during caller forwarding;
// the default only selects interfaces that need a larger physical byte extent.
// Instruction readers reuse the same closed offsets and scalar access spans.
// Only an existing decoded footprint selects that mode; it grants no loaded
// pointer authority and leaves qualified or otherwise observed addresses alone.
inline uint64_t byteMemoryExtent(llvm::Argument &argument,llvm::DIType *source,
                                bool completeView=false,bool instructionReader=false) {
  using namespace llvm;
  const auto &layout=argument.getParent()->getParent()->getDataLayout();
  if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      argument.hasByValAttr() || argument.hasInAllocaAttr() || argument.hasPreallocatedAttr())return 0;
  bool validSource=true;
  auto strip=[&](DIType *type) {
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
      if(!derived->getAnnotations().empty()) {validSource=false;return static_cast<DIType *>(nullptr);}
      unsigned tag=derived->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_volatile_type &&
          tag!=dwarf::DW_TAG_restrict_type &&
          !(instructionReader && tag==dwarf::DW_TAG_const_type))break;
      type=derived->getBaseType();
    }
    return type;
  };
  auto *pointer=dyn_cast_or_null<DIDerivedType>(strip(source));
  if(!validSource || !pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type || !pointer->getAnnotations().empty() ||
      pointer->getSizeInBits()!=layout.getPointerSizeInBits(0))return 0;
  uint64_t element=writableScalarExtent(argument,source);
  auto *base=strip(pointer->getBaseType());
  if(!validSource)return 0;
  if(instructionReader) {
    // This reader contract covers scalar bytes, never pointer slots or a
    // nominal record. Qualified source storage keeps its existing contract;
    // a decoded read does not override a proof call's writable-buffer ABI.
    if(pointer->getDWARFAddressSpace())return 0;
    auto *basic=dyn_cast_or_null<DIBasicType>(base);
    if(base && (!basic || !basic->getSizeInBits() ||
        basic->getSizeInBits()%8 || basic->getSizeInBits()>64 ||
        (basic->getEncoding()!=dwarf::DW_ATE_signed &&
         basic->getEncoding()!=dwarf::DW_ATE_unsigned &&
         basic->getEncoding()!=dwarf::DW_ATE_signed_char &&
         basic->getEncoding()!=dwarf::DW_ATE_unsigned_char)))return 0;
    element=basic ? basic->getSizeInBits()/8 : 0;
  }
  if(base && !element) {
    SmallPtrSet<DIType *,16> active;
    auto *record=dyn_cast_or_null<DICompositeType>(base);
    if(!record || (record->getTag()!=dwarf::DW_TAG_structure_type &&
        !(completeView && record->getTag()==dwarf::DW_TAG_array_type)) ||
        !record->getSizeInBits() || record->getSizeInBits()%8 ||
        !numericSequenceStorage(record,active))return 0;
    element=record->getSizeInBits()/8;
  }
  if(element>UINT32_MAX)return 0;
  uint64_t extent=element;bool written=false,instructionRead=false;
  SmallVector<std::pair<Value *,WriterOffsets>,16> pending{{&argument,{}}};
  DenseMap<Value *,WriterOffsets> seen;
  while(!pending.empty()) {
    auto [value,offset]=pending.pop_back_val();
    auto [old,inserted]=seen.try_emplace(value,offset);
    if(!inserted) {if(!(old->second==offset))return 0;continue;}
    for(Use &use:value->uses()) {
      User *user=use.getUser();
      if(isa<DbgVariableIntrinsic>(user))continue;
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        auto next=offset;
        if(gep->getPointerOperand()!=value || !advanceWriterOffsets(*gep,layout,next))return 0;
        pending.push_back({gep,next});continue;
      }
      if(auto *cast=dyn_cast<BitCastInst>(user)) {
        if(!cast->getType()->isPointerTy() || cast->getType()->getPointerAddressSpace())return 0;
        pending.push_back({cast,offset});continue;
      }
      if(isa<PHINode>(user) || isa<SelectInst>(user)) {
        auto next=joinedWriterOffsets(cast<Value>(user),argument,layout);
        if(!next)return 0;
        pending.push_back({cast<Value>(user),*next});continue;
      }
      // A source NULL check preserves the nullable read ABI. It supplies no
      // memory extent and must not let a writer enter this closed read graph.
      if(auto *compare=dyn_cast<ICmpInst>(user);instructionReader && compare && compare->isEquality())continue;
      // A returned view does not add memory authority. Keep the pointer value
      // and existing result ABI; require its offset within the complete input
      // range (including one-past). The stock verifier still checks the result.
      if(auto *ret=dyn_cast<ReturnInst>(user)) {
        if(instructionReader)return 0;
        if(ret->getReturnValue()!=value || !ret->getFunction()->getReturnType()->isPointerTy() ||
            offset.low<0 || uint64_t(offset.high)>UINT32_MAX)return 0;
        extent=std::max(extent,uint64_t(offset.high));continue;
      }
      if(auto *integer=dyn_cast<PtrToIntInst>(user)) {
        if(instructionReader)return 0;
        for(User *observer:integer->users()) {
          if(isa<DbgVariableIntrinsic>(observer))continue;
          auto *difference=dyn_cast<BinaryOperator>(observer);
          if(!difference || (!sameObjectPointerDifference(*difference) &&
              !numericByteAddressDifference(*difference)))return 0;
        }
        continue;
      }
      if(auto *call=dyn_cast<CallBase>(user)) {
        if(auto memory=protectedStoreMemoryAccess(*call,use)) {
          if(offset.low<0 || uint64_t(offset.high)>UINT32_MAX-memory->bytes)return 0;
          extent=std::max(extent,uint64_t(offset.high)+memory->bytes);
          written|=memory->writes;instructionRead|=!memory->writes;continue;
        }
      }
      if(auto *memory=dyn_cast<MemIntrinsic>(user)) {
        auto *length=dyn_cast<ConstantInt>(memory->getLength());
        auto *transfer=dyn_cast<MemTransferInst>(memory);
        bool write=memory->getDest()==value;
        if((!write && (!transfer || transfer->getSource()!=value)) || offset.low<0 ||
            !length || length->getValue().getActiveBits()>32)return 0;
        uint64_t bytes=length->getZExtValue();
        if(!bytes || uint64_t(offset.high)>UINT32_MAX-bytes)return 0;
        // Fixed scalar/void buffers carry bytes, not pointer capabilities.
        // Retain the original transfer/fill, overlap behavior and volatility.
        // The actual source initialization and both incoming object extents
        // remain stock verifier obligations; only destinations imply writes.
        extent=std::max(extent,uint64_t(offset.high)+bytes);written|=write;
        continue;
      }
      Value *address=nullptr;Type *type=nullptr;bool write=false;
      if(auto *load=dyn_cast<LoadInst>(user)) {address=load->getPointerOperand();type=load->getType();}
      else if(auto *store=dyn_cast<StoreInst>(user)) {address=store->getPointerOperand();type=store->getValueOperand()->getType();write=true;}
      else if(auto *rmw=dyn_cast<AtomicRMWInst>(user)) {address=rmw->getPointerOperand();type=rmw->getValOperand()->getType();write=true;}
      else if(auto *cmp=dyn_cast<AtomicCmpXchgInst>(user)) {address=cmp->getPointerOperand();type=cmp->getNewValOperand()->getType();write=true;}
      if(address!=value || !type || !type->isIntegerTy() || type->getIntegerBitWidth()>64 || offset.low<0)return 0;
      uint64_t width=layout.getTypeStoreSize(type).getFixedValue();
      // BTF array counts and reference sizes must remain representable. Stock
      // verification still checks every access and every caller's actual bytes.
      if(uint64_t(offset.high)>UINT32_MAX-width)return 0;
      extent=std::max(extent,uint64_t(offset.high)+width);written|=write;
      instructionRead|=!write;
    }
  }
  bool selected=instructionReader ? instructionRead && !written : written;
  return selected && extent && (completeView || !element || extent>element) ? extent : 0;
}
inline uint64_t writableByteExtent(llvm::Argument &argument,llvm::DIType *source,
                                   bool completeView=false) {
  return byteMemoryExtent(argument,source,completeView);
}
inline uint64_t instructionReaderByteExtentImpl(llvm::Argument &argument,llvm::DIType *source,
    llvm::SmallPtrSetImpl<llvm::Argument *> &active) {
  using namespace llvm;
  if(!active.insert(&argument).second)return 0;
  auto pop=make_scope_exit([&]{active.erase(&argument);});
  uint64_t extent=byteMemoryExtent(argument,source,false,true);
  if(extent)return extent;
  // An instruction's bounded footprint is a minimum caller requirement,
  // independently of other uses of this address. It is not a proof that the
  // source object has these bytes. Keep optional and const scalar buffers:
  // NULL branches and qualifications survive in the physical description,
  // and every non-NULL caller must supply the required existing span. Other
  // accesses/calls still undergo their own verifier checks. Never turn a
  // nominal record, pointer slot or annotated address into byte storage.
  bool validSource=true;
  auto strip=[&](DIType *type) {
    SmallPtrSet<DIType *,8> seen;
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
      if(!seen.insert(type).second || !derived->getAnnotations().empty()) {validSource=false;return (DIType *)nullptr;}
      auto tag=derived->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      type=derived->getBaseType();
    }
    return type;
  };
  auto *pointer=dyn_cast_or_null<DIDerivedType>(strip(source));
  const auto &layout=argument.getParent()->getParent()->getDataLayout();
  if(!validSource || !argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      argument.hasByValAttr() || argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
      argument.hasPreallocatedAttr() || !pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      !pointer->getAnnotations().empty() || pointer->getDWARFAddressSpace() ||
      pointer->getSizeInBits()!=layout.getPointerSizeInBits(0))return 0;
  auto *base=strip(pointer->getBaseType());
  auto *basic=dyn_cast_or_null<DIBasicType>(base);
  if(!validSource || (base && (!basic || !basic->getSizeInBits() ||
      basic->getSizeInBits()%8 || basic->getSizeInBits()>64 ||
      (basic->getEncoding()!=dwarf::DW_ATE_signed && basic->getEncoding()!=dwarf::DW_ATE_unsigned &&
       basic->getEncoding()!=dwarf::DW_ATE_signed_char && basic->getEncoding()!=dwarf::DW_ATE_unsigned_char))))return 0;
  extent=basic ? basic->getSizeInBits()/8 : 0;
  bool instructionRead=false;
  // Late scalar rewrites can leave dead arms in the IR until code generation.
  // Do not impose their footprints on callers. Follow only literal branch
  // decisions; parameter values and source NULL checks remain unknown here.
  SmallPtrSet<BasicBlock *,32> reachable;
  SmallVector<BasicBlock *,16> pending{&argument.getParent()->getEntryBlock()};
  while(!pending.empty()) {
    auto *block=pending.pop_back_val();if(!reachable.insert(block).second)continue;
    auto *terminator=block->getTerminator();
    if(auto *branch=dyn_cast<BranchInst>(terminator);branch && branch->isConditional()) {
      if(auto *condition=dyn_cast<ConstantInt>(branch->getCondition())) {
        pending.push_back(branch->getSuccessor(condition->isZero() ? 1:0));continue;
      }
    }
    if(auto *selection=dyn_cast<SwitchInst>(terminator)) {
      if(auto *condition=dyn_cast<ConstantInt>(selection->getCondition())) {
        pending.push_back(selection->findCaseValue(condition)->getCaseSuccessor());continue;
      }
    }
    for(auto *next:successors(block))pending.push_back(next);
  }
  for(Instruction &instruction:instructions(*argument.getParent())) {
    if(!reachable.contains(instruction.getParent()))continue;
    // A source scalar load has the same checked footprint as a decoded
    // scalar read. Keep the load (including volatility/atomic ordering) and
    // infer only a minimum span; dynamic accesses remain verifier obligations.
    if(auto *load=dyn_cast<LoadInst>(&instruction)) {
      auto *type=load->getType();
      if(type->isIntegerTy() && type->getIntegerBitWidth()<=64 &&
          !load->getPointerAddressSpace()) {
        int64_t offset=0;
        uint64_t width=layout.getTypeStoreSize(type).getFixedValue();
        if(GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,layout)==&argument &&
            offset>=0 && uint64_t(offset)<=UINT32_MAX-width) {
          extent=std::max(extent,uint64_t(offset)+width);instructionRead=true;
        }
      }
    }
    auto *call=dyn_cast<CallBase>(&instruction);if(!call)continue;
    for(Use &use:call->args())if(auto memory=protectedStoreMemoryAccess(*call,use);memory && !memory->writes) {
      // Constant offsets are sufficient for this minimum requirement. An
      // unknown/negative offset supplies no new bound and is checked normally.
      int64_t offset=0;
      if(GetPointerBaseWithConstantOffset(use.get(),offset,layout)!=&argument || offset<0 ||
          uint64_t(offset)>UINT32_MAX-memory->bytes)continue;
      extent=std::max(extent,uint64_t(offset)+memory->bytes);
      instructionRead=true;
    }
    // A direct reader's required span is also a caller requirement. Retain
    // the source byte ABI across scalar/void forwarding, without claiming
    // that the incoming object is valid or that the call is mandatory.
    auto *callee=call->getCalledFunction();
    if(!callee || callee->isInterposable() || callee->isVarArg() ||
        call->hasOperandBundles() || call->getFunctionType()!=callee->getFunctionType())continue;
    for(unsigned index=0;index<call->arg_size() && index<callee->arg_size();++index) {
      int64_t offset=0;auto *address=call->getArgOperand(index);
      if(!address->getType()->isPointerTy() || address->getType()->getPointerAddressSpace() ||
          GetPointerBaseWithConstantOffset(address,offset,layout)!=&argument || offset<0)continue;
      auto *formal=callee->getArg(index);
      if(!formal->getType()->isPointerTy() || formal->getType()->getPointerAddressSpace() ||
          formal->hasByValAttr() || formal->hasStructRetAttr() ||
          formal->hasInAllocaAttr() || formal->hasPreallocatedAttr())continue;
      uint64_t bytes=0;
      auto retained=callee->getAttributes().getParamAttr(index,"ebpfos.instruction.reader.extent");
      if(!retained.isStringAttribute())retained=callee->getAttributes().getParamAttr(
          index,"ebpfos.fixed.readonly.extent");
      if(retained.isStringAttribute()) {
        if(retained.getValueAsString().getAsInteger(10,bytes))continue;
      } else if(!callee->isDeclaration())
        bytes=instructionReaderByteExtentImpl(*formal,scalarArgumentSource(*formal,false,true,false,true),active);
      if(!bytes || bytes>UINT32_MAX || uint64_t(offset)>UINT32_MAX-bytes)continue;
      extent=std::max(extent,uint64_t(offset)+bytes);instructionRead=true;
    }
  }
  return instructionRead ? extent : 0;
}
inline uint64_t instructionReaderByteExtent(llvm::Argument &argument,llvm::DIType *source) {
  llvm::SmallPtrSet<llvm::Argument *,32> active;
  return instructionReaderByteExtentImpl(argument,source,active);
}
} // namespace ebpfos
