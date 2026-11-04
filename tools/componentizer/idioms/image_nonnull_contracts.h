// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "image_nonnull_arguments.h"
#include "../scope/tiers.h"
#include "../btf_image.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/ConstantRange.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/DebugProgramInstruction.h"

namespace ebpfos {
inline bool hasUntrustedNonnullArguments(const BTF &image) {
  auto ids = image.find(BTF_KIND_STRUCT, "bpf_subprog_arg_info");
  if (ids.size() != 1) return false;
  auto *record = image.type(ids.front());
  for (unsigned i = 0; i < btf_vlen(record); ++i)
    if (llvm::StringRef(btf__name_by_offset(image.data,
          btf_members(record)[i].name_off)) == "nonnull") return true;
  return false;
}

// Emit a caller precondition, never an optimizer assumption or pointer trust.
// Existing address spaces and size/read-only contracts remain attached to the
// exact physical parameter. An older verifier cannot check the new untrusted
// combination, so retain its previous contract on that image.
template<class Select>
inline unsigned describeNonnullArguments(llvm::Module &module,
    bool untrustedSupported, Select select, llvm::StringRef contract="arg:nonnull", bool nullable=false) {
  using namespace llvm;
  unsigned count = 0;
  for (Function &function : module) {
    auto *scope = function.getSubprogram();
    if (function.isDeclaration() || function.hasLocalLinkage() || !scope ||
        !scope->getType()) continue;
    auto signature = scope->getType()->getTypeArray();
    if (signature.size() != function.arg_size() + 1) continue;
    DenseMap<DILocalVariable *, DILocalVariable *> replacements;
    auto remap = [&](DILocalVariable *variable) -> DILocalVariable * {
      auto found = replacements.find(variable);
      if (found != replacements.end()) return found->second;
      unsigned index = variable->getArg();
      if (!index || index > function.arg_size() || variable->getScope() != scope)
        return variable;
      Argument *argument = function.getArg(index - 1);
      if (!select(*argument) ||
          !argument->getType()->isPointerTy() ||
          argument->getType()->getPointerAddressSpace() ||
          variable->getType() != signature[index] ||
          llvm::all_of(argument->users(), [](User *user) {
            return isa<DbgInfoIntrinsic>(user);
          })) return variable;
      SmallVector<Metadata *, 8> annotations;
      bool blocked = false, untrusted = false, hasNullable=false;
      const bool owner = contract == "arg:trusted";
      const bool inferred = function.getAttributes().hasParamAttr(
          index - 1, InferredMemoryContractAttribute);
      if (auto *array = variable->getAnnotations().get())
        for (const MDOperand &operand : array->operands()) {
          auto *tuple = dyn_cast_or_null<MDNode>(operand.get());
          auto *kind = tuple && tuple->getNumOperands()==2 ?
              dyn_cast_or_null<MDString>(tuple->getOperand(0)) : nullptr;
          auto *value = kind ? dyn_cast_or_null<MDString>(tuple->getOperand(1)) : nullptr;
          StringRef tag = kind && value && kind->getString()=="btf_decl_tag" ?
              value->getString() : StringRef();
          // Only a compiler-derived byte view may be replaced by the exact
          // typed object requirement. Explicit roles and read-only/bounds/
          // address-space/nullable contracts remain authoritative.
          if (owner && inferred && (tag=="arg:nonnull" || tag=="arg:untrusted"))
            continue;
          annotations.push_back(operand.get());
          if (owner) {
            hasNullable |= tag=="arg:nullable";
            blocked |= tag.starts_with("arg:") && !(nullable && tag=="arg:nullable");
          } else {
            untrusted |= tag=="arg:untrusted";
            if (tag.starts_with("arg:") && tag!="arg:untrusted" &&
                tag!="arg:readonly" && !tag.starts_with("arg:sz:") &&
                !(contract.starts_with("arg:nonnull-if-count:") &&
                  tag.starts_with("arg:nonnull-if-count:") && tag!=contract)) blocked=true;
          }
        }
      if (blocked || (untrusted && !untrustedSupported)) return variable;
      annotations.push_back(MDTuple::get(module.getContext(), {
          MDString::get(module.getContext(), "btf_decl_tag"),
          MDString::get(module.getContext(), contract)}));
      if(nullable && !hasNullable)
        annotations.push_back(MDTuple::get(module.getContext(),{
            MDString::get(module.getContext(),"btf_decl_tag"),
            MDString::get(module.getContext(),"arg:nullable")}));
      auto *replacement = DILocalVariable::get(module.getContext(), scope,
          variable->getName(), variable->getFile(), variable->getLine(),
          variable->getType(), index, variable->getFlags(),
          variable->getAlignInBits(), MDTuple::get(module.getContext(), annotations));
      argument->addAttr(Attribute::get(module.getContext(),InferredMemoryContractAttribute));
      replacements[variable] = replacement;
      if (owner || contract.starts_with("arg:nonnull-if-count:"))
        ebpfos::scope::record(function,"B");
      ++count;
      return replacement;
    };
    SmallVector<Metadata *, 8> retained;
    for (DINode *node : scope->getRetainedNodes())
      retained.push_back(isa<DILocalVariable>(node) ?
          remap(cast<DILocalVariable>(node)) : node);
    for (Instruction &instruction : instructions(function)) {
      if (auto *debug = dyn_cast<DbgVariableIntrinsic>(&instruction))
        debug->setVariable(remap(debug->getVariable()));
      for (DPValue &debug : instruction.getDbgValueRange())
        debug.setVariable(remap(debug.getVariable()));
    }
    scope->replaceRetainedNodes(MDTuple::get(module.getContext(), retained));
  }
  return count;
}

// Only an original, exact callback formal used as a mandatory call target
// supplies this entry requirement. It grants neither a target set nor effects.
// NULL-sensitive, escaping, cast and optional callbacks retain their ABI.
inline bool requiresIncomingCallback(llvm::Argument &argument, llvm::Argument *count=nullptr) {
  using namespace llvm;
  Function &function=*argument.getParent();auto *scope=function.getSubprogram();
  if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      !scope || !scope->getType() || scope->getType()->getTypeArray().size()!=function.arg_size()+1)
    return false;
  auto *type=dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[argument.getArgNo()+1]);
  auto ordinary=[](DIType *type) {
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
      if(!derived->getAnnotations().empty())return static_cast<DIType *>(nullptr);
      auto tag=derived->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      type=derived->getBaseType();
    }
    return type;
  };
  auto *pointer=dyn_cast_or_null<DIDerivedType>(ordinary(type));
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      !pointer->getAnnotations().empty() || pointer->getDWARFAddressSpace() ||
      pointer->getSizeInBits()!=function.getParent()->getDataLayout().getPointerSizeInBits(0) ||
      !isa_and_nonnull<DISubroutineType>(ordinary(pointer->getBaseType())))return false;
  if(count) {
    if(count->getParent()!=&function || !count->getType()->isIntegerTy())return false;
    auto *word=dyn_cast_or_null<DIBasicType>(ordinary(
        dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[count->getArgNo()+1])));
    if(!word || word->getEncoding()!=dwarf::DW_ATE_unsigned ||
        (word->getSizeInBits()!=32 && word->getSizeInBits()!=64) ||
        word->getSizeInBits()!=count->getType()->getIntegerBitWidth())return false;
  }
  SmallVector<CallInst *,4> calls;
  for(Use &use:argument.uses()) {
    if(isa<DbgInfoIntrinsic>(use.getUser()))continue;
    auto *call=dyn_cast<CallInst>(use.getUser());
    if(!call || !call->isCallee(&use) || call->getCalledOperand()!=&argument ||
        call->getFunctionType()->isVarArg() || call->getCallingConv()!=CallingConv::C ||
        call->hasOperandBundles())return false;
    calls.push_back(call);
  }
  if(calls.empty())return false;
  if(count) {
    unsigned width=count->getType()->getIntegerBitWidth();
    ConstantRange nonzero(APInt(width,1),APInt(width,0));
    SmallVector<std::pair<BasicBlock *,bool>,16> paths{{&function.getEntryBlock(),false}};
    DenseMap<BasicBlock *,unsigned> visited;bool returns=false;
    while(!paths.empty()) {
      auto [block,called]=paths.pop_back_val();unsigned bit=called ? 2:1;
      if(visited[block]&bit)continue;
      visited[block]|=bit;
      for(Instruction &instruction:*block)called|=is_contained(calls,&instruction);
      auto *terminator=block->getTerminator();
      if(isa<ReturnInst>(terminator)) {
        if(!called)return false;
        returns=true;continue;
      }
      if(auto *branch=dyn_cast<BranchInst>(terminator);branch && branch->isConditional())
        if(auto *compare=dyn_cast<ICmpInst>(branch->getCondition())) {
          Value *value=compare->getOperand(0);
          auto *constant=dyn_cast<ConstantInt>(compare->getOperand(1));
          auto predicate=compare->getPredicate();
          if(!constant) {
            value=compare->getOperand(1);
            constant=dyn_cast<ConstantInt>(compare->getOperand(0));
            predicate=CmpInst::getSwappedPredicate(predicate);
          }
          if(value==count && constant) {
            auto allowed=ConstantRange::makeExactICmpRegion(predicate,constant->getValue());
            if(allowed.contains(nonzero)) {
              paths.push_back({branch->getSuccessor(0),called});continue;
            }
            if(allowed.intersectWith(nonzero).isEmptySet()) {
              paths.push_back({branch->getSuccessor(1),called});continue;
            }
          }
        }
      for(BasicBlock *successor:successors(block))paths.push_back({successor,called});
    }
    return returns;
  }
  DominatorTree dominance(function);SmallVector<ReturnInst *,4> returns;
  for(BasicBlock &block:function)
    if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator()))
      if(dominance.isReachableFromEntry(&block))returns.push_back(ret);
  return !returns.empty() && any_of(calls,[&](CallInst *call) {
    return all_of(returns,[&](ReturnInst *ret){return dominance.dominates(call,ret);});
  });
}
inline unsigned describeImageNonnullArguments(llvm::Module &module,
                                              bool untrustedSupported) {
  return describeNonnullArguments(module,untrustedSupported,[](llvm::Argument &argument) {
    auto &function=*argument.getParent();unsigned index=argument.getArgNo();
    auto required=function.getAttributes().getParamAttr(index,RequiredMemoryAttribute);
    uint64_t bytes=0;
    // The retained original-source access is a caller obligation too. Keep
    // it when an earlier pass selected a nullable/untrusted byte view; this
    // grants neither pointee trust nor an optimizer nonnull assumption.
    bool memory=required.isStringAttribute() &&
        !required.getValueAsString().getAsInteger(10,bytes) && bytes;
    return memory || function.getAttributes().hasParamAttr(index,InferredNonnullAttribute) ||
        function.getAttributes().hasParamAttr(index,ClosedImageNonnullAttribute);
  });
}
inline unsigned describeRequiredCallbackArguments(llvm::Module &module) {
  unsigned described=describeNonnullArguments(module,false,
      [](llvm::Argument &argument){return requiresIncomingCallback(argument);});
  llvm::DenseMap<unsigned,llvm::SmallPtrSet<llvm::Argument *,4>> conditional;
  for(llvm::Function &function:module)if(!function.isDeclaration())
    for(llvm::Argument &callback:function.args())
      if(!requiresIncomingCallback(callback))
        for(llvm::Argument &count:function.args())
          if(requiresIncomingCallback(callback,&count))
            conditional[count.getArgNo()].insert(&callback);
  for(auto &entry:conditional) {
    std::string tag="arg:nonnull-if-count:"+std::to_string(entry.first);
    described+=describeNonnullArguments(module,false,
        [&](llvm::Argument &argument){return entry.second.contains(&argument);},tag);
  }
  return described;
}

// A byte view cannot retain a callback field's prototype. Require the exact
// source object when this function uses its callback field as a call target,
// or passes the object to an identical source-record callback formal,
// and the source retains the owner guard and either the callback's NULL
// guard or its checked incoming mandatory/count protocol. A
// nullable typed input may be unused on an early-return path; its checked
// type requirement does not assert that such a path dereferences it.
// Non-nullable owners still need an access on every returning path. This
// is a checked entry requirement, not trust inferred from loaded address bits.
inline bool requiresCallbackOwner(llvm::Argument &argument, bool *nullableResult=nullptr) {
  using namespace llvm;
  auto qualified=[](DINodeArray annotations) {
    auto *array=annotations.get();if(!array)return false;
    for(const MDOperand &operand:array->operands()) {
      auto *tuple=dyn_cast_or_null<MDNode>(operand.get());
      auto *kind=tuple && tuple->getNumOperands()==2 ?
          dyn_cast_or_null<MDString>(tuple->getOperand(0)):nullptr;
      auto *value=kind ? dyn_cast_or_null<MDString>(tuple->getOperand(1)):nullptr;
      if(kind && value && kind->getString()=="btf_decl_tag") {
        StringRef spelling=value->getString();uint64_t alignment=0;
        if(spelling.consume_front("bpf:abi-align:") &&
            !spelling.getAsInteger(10,alignment) && isPowerOf2_64(alignment))
          continue; // Preserved physical-layout metadata, not a type qualifier.
      }
      return true;
    }
    return false;
  };
  auto ordinary=[&](DIType *type,bool mutableObject=false) {
    while(auto *d=dyn_cast_or_null<DIDerivedType>(type)) {
      if(qualified(d->getAnnotations()))return static_cast<DIType *>(nullptr);
      auto tag=d->getTag();
      if(mutableObject && (tag==dwarf::DW_TAG_const_type || tag==dwarf::DW_TAG_volatile_type))
        return static_cast<DIType *>(nullptr);
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      type=d->getBaseType();
    }
    return type;
  };
  auto &function=*argument.getParent();auto *scope=function.getSubprogram();
  if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      argument.hasByValAttr() || argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
      argument.hasPreallocatedAttr() || !scope || !scope->getType())return false;
  auto signature=scope->getType()->getTypeArray();
  if(signature.size()!=function.arg_size()+1)return false;
  const auto &layout=function.getParent()->getDataLayout();
  auto sourceRecord=[&](Argument &input)->DICompositeType * {
    if(input.getParent()!=&function || !input.getType()->isPointerTy() ||
        input.getType()->getPointerAddressSpace() || input.hasByValAttr() ||
        input.hasStructRetAttr() || input.hasInAllocaAttr() || input.hasPreallocatedAttr())
      return nullptr;
    auto *pointer=dyn_cast_or_null<DIDerivedType>(ordinary(
        dyn_cast_or_null<DIType>(signature[input.getArgNo()+1])));
    if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
        pointer->getDWARFAddressSpace() || qualified(pointer->getAnnotations()) ||
        pointer->getSizeInBits()!=layout.getPointerSizeInBits(0))return nullptr;
    auto *record=dyn_cast_or_null<DICompositeType>(ordinary(pointer->getBaseType(),true));
    if(!record || record->getTag()!=dwarf::DW_TAG_structure_type || record->isForwardDecl() ||
        record->getName().empty() || qualified(record->getAnnotations()) ||
        !record->getSizeInBits() || record->getSizeInBits()%8)return nullptr;
    return record;
  };
  auto *record=sourceRecord(argument);if(!record)return false;
  uint64_t bytes=record->getSizeInBits()/8;
  bool nullable=false;
  SmallVector<Value *,8> pending{&argument};SmallPtrSet<Value *,16> seen;
  while(!pending.empty()) {
    Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(User *user:value->users()) {
      if(isa<PtrToIntInst>(user))return false;
      if(auto *cmp=dyn_cast<ICmpInst>(user))
        if(isa<ConstantPointerNull>(cmp->getOperand(0)) ||
            isa<ConstantPointerNull>(cmp->getOperand(1))) {
          // A nullable owner is still the exact typed object on its non-NULL
          // paths. Only the incoming value itself can establish that split.
          if(value!=&argument || !cmp->isEquality())return false;
          nullable=true;
        }
      if((isa<GetElementPtrInst>(user) || isa<BitCastInst>(user) ||
          isa<PHINode>(user) || isa<SelectInst>(user)) && user->getType()->isPointerTy())
        pending.push_back(user);
    }
  }
  if(nullable && (argument.hasNonNullAttr() || argument.getDereferenceableBytes()))
    return false; // A nullable descriptor must not waive an existing LLVM input promise.
  auto displacement=[&](Value *address)->std::optional<uint64_t> {
    Value *base=nullptr;APInt offset(128,0);
    if(!image_nonnull_detail::constantAddress(address,layout,base,offset) ||
        base!=&argument || offset.isNegative() || offset.getActiveBits()>64)return {};
    return offset.getZExtValue();
  };
  SmallPtrSet<DIType *,16> active;
  std::function<DISubroutineType *(DIType *,uint64_t)> callable=
      [&](DIType *type,uint64_t offset)->DISubroutineType * {
    type=ordinary(type);if(!type || !active.insert(type).second)return nullptr;
    auto leave=make_scope_exit([&]{active.erase(type);});
    if(auto *p=dyn_cast<DIDerivedType>(type)) {
      if(offset || p->getTag()!=dwarf::DW_TAG_pointer_type ||
          p->getDWARFAddressSpace() || qualified(p->getAnnotations()) ||
          p->getSizeInBits()!=layout.getPointerSizeInBits(0))return nullptr;
      return dyn_cast_or_null<DISubroutineType>(ordinary(p->getBaseType()));
    }
    auto *r=dyn_cast<DICompositeType>(type);
    if(!r || r->isForwardDecl() || qualified(r->getAnnotations()))return nullptr;
    if(r->getTag()==dwarf::DW_TAG_array_type) {
      auto *element=ordinary(r->getBaseType());uint64_t bits=element ? element->getSizeInBits():0;
      return bits && bits%8==0 && r->getSizeInBits()%bits==0 &&
          offset<r->getSizeInBits()/8 ? callable(element,offset%(bits/8)):nullptr;
    }
    if(r->getTag()!=dwarf::DW_TAG_structure_type)return nullptr;
    for(auto *node:r->getElements())if(auto *member=dyn_cast<DIDerivedType>(node)) {
      if(member->getTag()!=dwarf::DW_TAG_member || member->isBitField() ||
          member->getOffsetInBits()%8 || member->getSizeInBits()%8)continue;
      uint64_t begin=member->getOffsetInBits()/8,size=member->getSizeInBits()/8;
      if(offset>=begin && offset-begin<size)
        if(auto *prototype=callable(member->getBaseType(),offset-begin))return prototype;
    }
    return nullptr;
  };
  // Retain the exact source prototype of this own-body call, never targets
  // behind a callee chain or a consumer's cast of an erased data pointer.
  auto callPrototype=[&](Value *target)->DISubroutineType * {
    target=target->stripPointerCasts();
    if(auto *formal=dyn_cast<Argument>(target)) {
      if(formal->getParent()!=&function)return nullptr;
      return callable(dyn_cast_or_null<DIType>(signature[formal->getArgNo()+1]),0);
    }
    auto *load=dyn_cast<LoadInst>(target);
    if(!load || !load->getType()->isPointerTy() || load->getType()->getPointerAddressSpace())
      return nullptr;
    Value *base=nullptr;APInt offset(128,0);
    if(!image_nonnull_detail::constantAddress(load->getPointerOperand(),layout,base,offset) ||
        offset.isNegative() || offset.getActiveBits()>64)return nullptr;
    auto *owner=dyn_cast<Argument>(base);
    auto *object=owner ? sourceRecord(*owner):nullptr;
    uint64_t at=offset.getZExtValue(),size=object ? object->getSizeInBits()/8:0;
    if(!object || at>size || layout.getPointerSize(0)>size-at)return nullptr;
    return callable(object,at);
  };
  // Scalar-only records already have a valid bounded-memory ABI. Require
  // nominal data inputs only for records whose storage carries pointers;
  // never strengthen a supported scalar buffer merely because it is passed.
  SmallPtrSet<DIType *,16> storageSeen;
  std::function<bool(DIType *)> hasPointerStorage=[&](DIType *type) {
    if(!type || !storageSeen.insert(type).second)return false;
    if(auto *derived=dyn_cast<DIDerivedType>(type)) {
      auto tag=derived->getTag();
      if(tag==dwarf::DW_TAG_pointer_type)return true;
      return (tag==dwarf::DW_TAG_typedef || tag==dwarf::DW_TAG_const_type ||
          tag==dwarf::DW_TAG_volatile_type || tag==dwarf::DW_TAG_restrict_type) &&
          hasPointerStorage(derived->getBaseType());
    }
    auto *object=dyn_cast<DICompositeType>(type);if(!object)return false;
    if(object->getTag()==dwarf::DW_TAG_array_type)
      return hasPointerStorage(object->getBaseType());
    if(object->getTag()!=dwarf::DW_TAG_structure_type &&
        object->getTag()!=dwarf::DW_TAG_union_type)return false;
    for(auto *node:object->getElements())if(auto *member=dyn_cast<DIDerivedType>(node))
      if(member->getTag()==dwarf::DW_TAG_member && !member->isStaticMember() &&
          hasPointerStorage(member->getBaseType()))return true;
    return false;
  };
  const bool pointerData=hasPointerStorage(record);
  DominatorTree dominance(function);
  // A source join preserves each exact loaded value and its original NULL
  // edge. This checks the selected alternatives, not a non-NULL field
  // invariant, and never follows a callee or invents a callback target.
  auto callbackTargets=[&](CallBase &call) {
    SmallVector<Value *,4> leaves;
    SmallPtrSet<Value *,16> active;
    std::function<bool(Value *,Instruction &,bool)> collect=
        [&](Value *value,Instruction &site,bool guarded) {
      value=value->stripPointerCasts();
      if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace() ||
          !active.insert(value).second)return false;
      auto leave=make_scope_exit([&]{active.erase(value);});
      guarded|=image_nonnull_detail::sourceNonnullByBranch(value,site,dominance);
      if(auto *phi=dyn_cast<PHINode>(value)) {
        if(!phi->getNumIncomingValues())return false;
        for(unsigned i=0;i<phi->getNumIncomingValues();++i) {
          Value *input=phi->getIncomingValue(i);
          BasicBlock *from=phi->getIncomingBlock(i);
          bool edge=guarded || image_nonnull_detail::nonzeroIncomingEdge(
              input,*from,*phi->getParent());
          if(!collect(input,*from->getTerminator(),edge))return false;
        }
        return true;
      }
      if(auto *selection=dyn_cast<SelectInst>(value)) {
        for(unsigned i=0;i<2;++i) {
          Value *input=selection->getOperand(i+1);
          SmallPtrSet<Value *,16> conditions;
          bool edge=guarded || image_nonnull_detail::nonnullCondition(
              input,selection->getCondition(),i==0,conditions);
          if(!collect(input,*selection,edge))return false;
        }
        return true;
      }
      if(!guarded) {
        // An exact incoming callable may instead have a checked mandatory
        // or count-dependent source protocol. Its data formal still names
        // the original record. This retains only that nominal data ABI:
        // neither its NULL domain nor the callback's checks are waived.
        auto *formal=dyn_cast<Argument>(value);
        if(!formal || !(requiresIncomingCallback(*formal) ||
            any_of(function.args(),[&](Argument &count) {
              return requiresIncomingCallback(*formal,&count);
            })))return false;
      }
      if(!isa<ConstantPointerNull>(value))leaves.push_back(value);
      return true;
    };
    if(!collect(call.getCalledOperand(),call,false))leaves.clear();
    return leaves;
  };
  bool called=false, forwarded=false;
  for(Instruction &instruction:instructions(function))if(auto *call=dyn_cast<CallBase>(&instruction)) {
    if(call->isInlineAsm())continue;
    auto targets=callbackTargets(*call);
    // A source object passed to a guarded or protocol-checked typed callback
    // retains its nominal input contract. Require the identical source
    // record (not equal byte size or spelling); ordinary callers must prove
    // that type. The mandatory-access/NULL-guard proof below still applies.
    if(pointerData && !call->getCalledFunction() && !call->getFunctionType()->isVarArg() &&
        call->getCallingConv()==CallingConv::C && !call->hasOperandBundles() &&
        !targets.empty()) {
      for(unsigned index=0;index<call->arg_size();++index) {
        if(call->getArgOperand(index)->stripPointerCasts()!=&argument)continue;
        if(all_of(targets,[&](Value *target) {
          auto *prototype=callPrototype(target);if(!prototype)return false;
          auto parameters=prototype->getTypeArray();
          if(parameters.size()!=call->arg_size()+1)return false;
          auto *formal=dyn_cast_or_null<DIDerivedType>(
              ordinary(dyn_cast_or_null<DIType>(parameters[index+1])));
          return formal && formal->getTag()==dwarf::DW_TAG_pointer_type &&
              !formal->getDWARFAddressSpace() && !qualified(formal->getAnnotations()) &&
              formal->getSizeInBits()==layout.getPointerSizeInBits(0) &&
              ordinary(formal->getBaseType(),true)==record;
        }))called=forwarded=true;
      }
    }
    auto *load=dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCasts());
    if(!load) {
      bool own=false;
      if(!targets.empty() && all_of(targets,[&](Value *target){return callPrototype(target)!=nullptr;})) {
        for(Value *target:targets)if(auto *field=dyn_cast<LoadInst>(target)) {
          auto at=displacement(field->getPointerOperand());
          own|=at && *at<=bytes && layout.getPointerSize(0)<=bytes-*at && callable(record,*at);
        }
      }
      called|=own;continue;
    }
    if(!load->getType()->isPointerTy() || load->getType()->getPointerAddressSpace())continue;
    auto offset=displacement(load->getPointerOperand());
    if(offset && *offset<=bytes && layout.getPointerSize(0)<=bytes-*offset &&
        callable(record,*offset)) {
      // Retain the source NULL test of this exact loaded value. A typed
      // object entry does not make optional callback fields non-null.
      if(!image_nonnull_detail::sourceNonnullByBranch(load,*call,dominance))return false;
      called=true;
    }
  }
  if(!called)return false;
  SmallPtrSet<Instruction *,16> accesses;
  for(Instruction &instruction:instructions(function)) {
    Value *address=nullptr;Type *type=nullptr;
    if(auto *load=dyn_cast<LoadInst>(&instruction)) {
      address=load->getPointerOperand();type=load->getType();
    } else if(auto *store=dyn_cast<StoreInst>(&instruction)) {
      address=store->getPointerOperand();type=store->getValueOperand()->getType();
    }
    if(!address || !type || !type->isSized())continue;
    auto offset=displacement(address);auto size=layout.getTypeStoreSize(type);
    if(!offset || size.isScalable() || !size.getFixedValue() || *offset>bytes ||
        size.getFixedValue()>bytes-*offset)continue;
    // Preserve the original owner guard too. No nullable entry may rely on
    // a dereference to turn raw address bits into a trusted object.
    if(nullable && !image_nonnull_detail::sourceNonnullByBranch(
        &argument,instruction,dominance))return false;
    accesses.insert(&instruction);
  }
  if(accesses.empty()) {
    // Passing the exact record to a checked typed callback is itself a
    // nominal data protocol. No dereference proves non-NULL here: retain
    // literal NULL as an input, and let each callback argument check decide
    // whether its selected path permits it. This grants no loaded-field
    // value, writer permission, target set or provider effect.
    if(!forwarded || argument.hasNonNullAttr() || argument.getDereferenceableBytes() ||
        none_of(function,[&](BasicBlock &block) {
          return isa<ReturnInst>(block.getTerminator()) &&
              dominance.isReachableFromEntry(&block);
        }))return false;
    if(nullableResult)*nullableResult=true;
    return true;
  }
  // Explore the original CFG with only the incoming owner assumed non-NULL.
  // A non-nullable returning path must encounter a bounded owner access.
  // Nullable entries instead retain their original guard at every access:
  // an early return may leave even a non-NULL input unused. The checked ABI
  // still requires a typed object or literal NULL, never scalar address bits.
  // The two states per block (accessed/not accessed) are finite through loops;
  // no source loop is truncated and no condition on another input is assumed.
  SmallVector<std::pair<BasicBlock *,bool>,16> paths{{&function.getEntryBlock(),false}};
  DenseMap<BasicBlock *,unsigned> visited;
  bool returns=false;
  while(!paths.empty()) {
    auto [block,accessed]=paths.pop_back_val();
    unsigned bit=accessed ? 2:1;
    if(visited[block]&bit)continue;
    visited[block]|=bit;
    for(Instruction &instruction:*block)accessed|=accesses.contains(&instruction);
    auto *terminator=block->getTerminator();
    if(isa<ReturnInst>(terminator)) {
      if(!accessed && !nullable)return false;
      returns=true;continue;
    }
    if(auto *branch=dyn_cast<BranchInst>(terminator);branch && branch->isConditional()) {
      if(auto *test=dyn_cast<ICmpInst>(branch->getCondition());test && test->isEquality()) {
        Value *left=test->getOperand(0),*right=test->getOperand(1);
        if((left==&argument && isa<ConstantPointerNull>(right)) ||
            (right==&argument && isa<ConstantPointerNull>(left))) {
          paths.push_back({branch->getSuccessor(test->getPredicate()==CmpInst::ICMP_NE ? 0:1),accessed});
          continue;
        }
      }
    }
    for(BasicBlock *successor:successors(block))paths.push_back({successor,accessed});
  }
  if(returns && nullableResult)*nullableResult=nullable;
  return returns;
}
inline unsigned describeCallbackOwnerArguments(llvm::Module &module) {
  auto select=[](llvm::Argument &argument,bool wantNullable) {
    bool nullable=false;
    return requiresCallbackOwner(argument,&nullable) && nullable==wantNullable;
  };
  unsigned count=describeNonnullArguments(module,false,
      [&](llvm::Argument &argument){return select(argument,false);},"arg:trusted");
  return count+describeNonnullArguments(module,false,
      [&](llvm::Argument &argument){return select(argument,true);},"arg:trusted",true);
}
} // namespace ebpfos
