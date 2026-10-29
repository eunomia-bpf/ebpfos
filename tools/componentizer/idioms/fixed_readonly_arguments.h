// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "readonly_argument_contracts.h"
#include "image_nonnull_arguments.h"
#include "scalar_source_storage.h"

namespace ebpfos {
inline constexpr llvm::StringLiteral FixedReadonlyExtentAttribute="ebpfos.fixed.readonly.extent";
inline bool fixedReadonlySourceNonnull(llvm::Argument &argument) {
  auto attributes=argument.getParent()->getAttributes();unsigned index=argument.getArgNo();
  return attributes.hasParamAttr(index,InferredNonnullAttribute) ||
      attributes.hasParamAttr(index,ClosedImageNonnullAttribute) ||
      (checkedNonnullArgument(argument) && !attributes.hasParamAttr(index,InferredMemoryContractAttribute));
}
// A compiler byte profile can impose a checked entry requirement without
// making a source non-NULL fact. Only the producer's mandatory reader profile
// qualifies; explicit probe interfaces and optional profiles keep their roles.
inline bool requiredReadonlyProfile(llvm::Argument &argument) {
  auto attributes=argument.getParent()->getAttributes();unsigned index=argument.getArgNo();
  auto extent=attributes.getParamAttr(index,"ebpfos.instruction.reader.extent");
  uint64_t bytes=0;
  return attributes.hasParamAttr(index,InferredMemoryContractAttribute) &&
      checkedNonnullArgument(argument) && extent.isStringAttribute() &&
      !extent.getValueAsString().getAsInteger(10,bytes) && bytes && bytes<=INT32_MAX &&
      requiresIncomingMemoryObject(argument,bytes);
}
inline bool boundedFixedReadonlyUses(llvm::Argument &argument,uint64_t bytes) {
  using namespace llvm;
  const auto &layout=argument.getParent()->getParent()->getDataLayout();
  // Keep each callee's local argument as the root of its offset proof. The
  // caller prefix remains separate, so joins cannot exchange unrelated roots.
  struct View {Value *value;Argument *root;WriterOffsets offset,prefix;};
  SmallVector<View,16> pending{{&argument,&argument,{},{}}};
  DenseMap<Value *,WriterOffsets> seen;
  bool read=false;
  while(!pending.empty()) {
    auto [value,root,offset,prefix]=pending.pop_back_val();
    auto [entry,inserted]=seen.try_emplace(value,offset);
    if(!inserted) {if(!(entry->second==offset))return false;continue;}
    for(Use &use:value->uses()) {
      User *user=use.getUser();if(isa<DbgVariableIntrinsic>(user))continue;
      if(auto *load=dyn_cast<LoadInst>(user)) {
        auto width=layout.getTypeStoreSize(load->getType());
        if(load->getPointerOperand()!=value || !load->getType()->isIntegerTy() ||
            width.isScalable() || offset.low<0 || uint64_t(offset.high)>=bytes ||
            width.getFixedValue()>bytes-uint64_t(offset.high))return false;
        read=true;
        continue;
      }
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        auto next=offset;
        if(gep->getPointerOperand()!=value || !advanceWriterOffsets(*gep,layout,next))return false;
        pending.push_back({gep,root,next,prefix});continue;
      }
      if(isa<BitCastInst>(user) || isa<FreezeInst>(user)) {
        if(!user->getType()->isPointerTy() || user->getType()->getPointerAddressSpace())return false;
        pending.push_back({cast<Value>(user),root,offset,prefix});continue;
      }
      if(isa<PHINode>(user) || isa<SelectInst>(user)) {
        auto next=joinedWriterOffsets(cast<Value>(user),*root,layout);
        if(!next || __builtin_add_overflow(next->low,prefix.low,&next->low) ||
            __builtin_add_overflow(next->high,prefix.high,&next->high))return false;
        pending.push_back({cast<Value>(user),root,*next,prefix});continue;
      }
      if(auto *compare=dyn_cast<ICmpInst>(user)) {
        if(!compare->isEquality())return false;
        continue;
      }
      auto *call=dyn_cast<CallBase>(user);
      auto *callee=call ? call->getCalledFunction() : nullptr;
      if(!call || !call->isArgOperand(&use) || call->hasOperandBundles() ||
          !callee || callee->isInterposable() || callee->isVarArg() || offset.low<0 ||
          uint64_t(offset.high)>=bytes)return false;
      unsigned index=call->getArgOperandNo(&use);if(index>=callee->arg_size())return false;
      auto *formal=callee->getArg(index);
      if(!formal->getType()->isPointerTy() || formal->getType()->getPointerAddressSpace() ||
          formal->hasByValAttr() || formal->hasStructRetAttr() ||
          formal->hasInAllocaAttr() || formal->hasPreallocatedAttr())return false;
      if(callee->isDeclaration()) {
        auto extent=callee->getAttributes().getParamAttr(index,FixedReadonlyExtentAttribute);
        uint64_t count=0;
        if(!extent.isStringAttribute() || extent.getValueAsString().getAsInteger(10,count) ||
            !count || count>bytes-uint64_t(offset.high))return false;
        read=true;
      } else pending.push_back({formal,formal,offset,offset});
    }
  }
  return read;
}
// A required scalar object can retain its checked extent across a read-only
// call. This is a caller obligation, never a pointer fact or LLVM assumption.
inline uint64_t fixedReadonlyArgumentExtent(llvm::Argument &argument) {
  using namespace llvm;
  // A retained compiler read profile may use source caller facts or its
  // checked mandatory entry requirement, independently of source non-NULL.
  // Explicit probe interfaces and optimizer-only attributes stay unchanged.
  bool inferredRead=(fixedReadonlySourceNonnull(argument) || requiredReadonlyProfile(argument)) &&
      argument.getParent()->getAttributes().hasParamAttr(argument.getArgNo(),InferredMemoryContractAttribute);
  auto *source=scalarArgumentSource(argument,inferredRead,true);
  if(!source || !argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      argument.hasByValAttr() || argument.hasStructRetAttr() ||
      argument.hasInAllocaAttr() || argument.hasPreallocatedAttr())return 0;
  auto ordinary=[](DIType *type) {
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
      if(!derived->getAnnotations().empty())return static_cast<DIType *>(nullptr);
      unsigned tag=derived->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      type=derived->getBaseType();
    }
    return type;
  };
  auto *pointer=dyn_cast_or_null<DIDerivedType>(ordinary(source));
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type || pointer->getDWARFAddressSpace() ||
      pointer->getSizeInBits()!=argument.getParent()->getParent()->getDataLayout().getPointerSizeInBits(0))return 0;
  auto *scalar=ordinary(pointer->getBaseType());
  auto *basic=dyn_cast_or_null<DIBasicType>(scalar);
  auto *enumeration=dyn_cast_or_null<DICompositeType>(scalar);
  if(!basic && (!enumeration || enumeration->isForwardDecl() ||
      !enumeration->getAnnotations().empty() || !scalarSourceStorage(enumeration)))return 0;
  if(basic && basic->getEncoding()!=dwarf::DW_ATE_signed &&
      basic->getEncoding()!=dwarf::DW_ATE_unsigned &&
      basic->getEncoding()!=dwarf::DW_ATE_signed_char &&
      basic->getEncoding()!=dwarf::DW_ATE_unsigned_char &&
      basic->getEncoding()!=dwarf::DW_ATE_boolean)return 0;
  uint64_t bits=scalar->getSizeInBits();
  if(!bits || bits%8 || bits/8>INT32_MAX)return 0;
  bool readOnly=(argument.onlyReadsMemory() &&
      (argument.hasNoCaptureAttr() || readonly_arguments::noPointerEscape(argument))) ||
      readonly_arguments::scalarMemoryReads(argument) || readonly_arguments::addressEquality(argument);
  if(!readOnly || !boundedFixedReadonlyUses(argument,bits/8))return 0;
  return bits/8;
}

inline bool forwardsFixedReadonlyRequirement(llvm::Argument &argument,uint64_t bytes,
    const llvm::DenseMap<llvm::Argument *,uint64_t> &selected) {
  using namespace llvm;
  auto &function=*argument.getParent();
  SmallPtrSet<BasicBlock *,16> calls;
  for(Instruction &instruction:instructions(function)) {
    auto *call=dyn_cast<CallBase>(&instruction);
    auto *callee=call ? call->getCalledFunction() : nullptr;
    if(!callee || callee->isInterposable() || call->hasOperandBundles())continue;
    for(unsigned index=0;index<call->arg_size() && index<callee->arg_size();++index) {
      int64_t offset=0;auto *address=call->getArgOperand(index);
      if(!address->getType()->isPointerTy() ||
          GetPointerBaseWithConstantOffset(address,offset,function.getParent()->getDataLayout())!=&argument ||
          offset<0 || uint64_t(offset)>=bytes)continue;
      uint64_t extent=selected.lookup(callee->getArg(index));
      if(!extent && callee->isDeclaration()) {
        auto contract=callee->getAttributes().getParamAttr(index,FixedReadonlyExtentAttribute);
        if(contract.isStringAttribute() && contract.getValueAsString().getAsInteger(10,extent))extent=0;
      }
      if(extent && extent<=bytes-uint64_t(offset))calls.insert(call->getParent());
    }
  }
  if(calls.empty())return false;
  SmallVector<BasicBlock *,16> pending{&function.getEntryBlock()};SmallPtrSet<BasicBlock *,32> seen;
  while(!pending.empty()) {
    auto *block=pending.pop_back_val();
    if(!seen.insert(block).second || calls.contains(block))continue;
    if(isa<ReturnInst>(block->getTerminator()))return false;
    for(BasicBlock *next:successors(block))pending.push_back(next);
  }
  auto retained=function.getAttributes().getParamAttr(argument.getArgNo(),RequiredMemoryAttribute);
  return requiresIncomingMemoryObject(argument,bytes) ||
      (retained.isStringAttribute() && retained.getValueAsString()==std::to_string(bytes));
}

inline unsigned describeFixedReadonlyArguments(llvm::Module &module) {
  using namespace llvm;
  DenseMap<Argument *,uint64_t> candidates,selected;
  // Analyze the source before adding any call contracts. Generated contracts
  // cannot become original-source requirements in a different module order.
  for(Function &function:module) {
    if(function.isDeclaration() || function.hasLocalLinkage())continue;
    for(Argument &argument:function.args())
      if(auto bytes=fixedReadonlyArgumentExtent(argument)) {
        candidates[&argument]=bytes;
        // A mandatory original-source access can impose a checked entry
        // requirement too. This asserts no source non-NULL fact: callers
        // still establish the complete region. A prior byte profile instead
        // needs its own mandatory source access and checked entry requirement.
        bool original=!function.getAttributes().hasParamAttr(
            argument.getArgNo(),InferredMemoryContractAttribute);
        if(fixedReadonlySourceNonnull(argument) || requiredReadonlyProfile(argument) ||
            (original && requiresIncomingMemoryObject(argument,bytes)))
          selected[&argument]=bytes;
      }
  }
  bool changed;
  do {
    changed=false;
    for(auto [argument,bytes]:candidates)
      if(!selected.count(argument) && forwardsFixedReadonlyRequirement(*argument,bytes,selected)) {
        selected[argument]=bytes;changed=true;
      }
  } while(changed);
  unsigned count=0;auto &context=module.getContext();
  for(Function &function:module) {
    auto *scope=function.getSubprogram();if(!scope)continue;
    SmallVector<Metadata *,8> retained;
    DenseMap<DILocalVariable *,DILocalVariable *> replacements;
    for(DINode *node:scope->getRetainedNodes()) {
      auto *variable=dyn_cast<DILocalVariable>(node);
      unsigned index=variable ? variable->getArg() : 0;
      if(!index || index>function.arg_size() || variable->getScope()!=scope ||
          !selected.contains(function.getArg(index-1))) {retained.push_back(node);continue;}
      SmallVector<Metadata *,4> annotations;
      if(auto *array=variable->getAnnotations().get())
        for(const MDOperand &entry:array->operands()) {
          auto *pair=dyn_cast_or_null<MDNode>(entry.get());
          auto *value=pair && pair->getNumOperands()==2 ? dyn_cast<MDString>(pair->getOperand(1)) : nullptr;
          if(value && value->getString()=="arg:untrusted")continue;
          annotations.push_back(entry.get());
        }
      auto tag=[&](StringRef value) {
        for(Metadata *entry:annotations) {
          auto *pair=dyn_cast_or_null<MDNode>(entry);
          auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast<MDString>(pair->getOperand(0)) : nullptr;
          auto *text=pair && pair->getNumOperands()==2 ? dyn_cast<MDString>(pair->getOperand(1)) : nullptr;
          if(kind && text && kind->getString()=="btf_decl_tag" && text->getString()==value)return;
        }
        annotations.push_back(MDTuple::get(context,{
          MDString::get(context,"btf_decl_tag"),MDString::get(context,value)}));
      };
      if(annotations.empty()) {
        tag("arg:nonnull");
        function.getArg(index-1)->addAttr(Attribute::get(context,InferredMemoryContractAttribute));
      }
      tag("arg:readonly");
      auto fixed=Attribute::get(context,FixedReadonlyExtentAttribute,
          std::to_string(selected.lookup(function.getArg(index-1))));
      auto required=Attribute::get(context,RequiredMemoryAttribute,
          std::to_string(selected.lookup(function.getArg(index-1))));
      bool attributesChanged=function.getAttributes().getParamAttr(index-1,FixedReadonlyExtentAttribute)!=fixed ||
          function.getAttributes().getParamAttr(index-1,RequiredMemoryAttribute)!=required;
      function.getArg(index-1)->addAttr(fixed);function.getArg(index-1)->addAttr(required);
      auto *next=DILocalVariable::get(context,scope,variable->getName(),variable->getFile(),
          variable->getLine(),variable->getType(),index,variable->getFlags(),
          variable->getAlignInBits(),MDTuple::get(context,annotations));
      retained.push_back(next);
      if(next==variable && !attributesChanged)continue;
      if(next!=variable)replacements[variable]=next;
      ++count;
    }
    if(replacements.empty())continue;
    scope->replaceRetainedNodes(MDTuple::get(context,retained));
    for(Instruction &instruction:instructions(function)) {
      if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))
        if(auto *next=replacements.lookup(debug->getVariable()))debug->setVariable(next);
      for(DPValue &debug:instruction.getDbgValueRange())
        if(auto *next=replacements.lookup(debug.getVariable()))debug.setVariable(next);
    }
  }
  return count;
}
}
