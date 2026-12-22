// SPDX-License-Identifier: GPL-2.0-only
#ifndef EBPFOS_IMAGE_NONNULL_ARGUMENTS_H
#define EBPFOS_IMAGE_NONNULL_ARGUMENTS_H

#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/ScopeExit.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/GetElementPtrTypeIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "../plan/koperation_result.h"
#include "bounded_writer_offsets.h"
#include <functional>
#include <memory>
#include <string>
#include <vector>

namespace ebpfos {
inline constexpr llvm::StringLiteral InferredNonnullAttribute = "ebpfos.inferred.nonnull";
inline constexpr llvm::StringLiteral ClosedImageNonnullAttribute = "ebpfos.closed.image.nonnull";
inline constexpr llvm::StringLiteral RequiredMemoryAttribute = "ebpfos.required.memory.extent";
inline constexpr llvm::StringLiteral InferredMemoryContractAttribute = "ebpfos.inferred.memory.contract";

struct ImageNonnullOptions {
  // Only the complete linked image may close otherwise externally linked
  // definitions. Address-taking and interposable definitions still refuse.
  bool completeImage = false;
  std::function<bool(const llvm::Argument &)> checkedNonnull;
  // Literal assembler symbol references are not LLVM Value uses. The image
  // preparation supplies their open targets and unresolved call scope here.
  std::function<bool(const llvm::Function &)> openCallers;
  // All initializers/writers and escapes of this original global cell must
  // already be closed. Address nullability grants no modeled pointee.
  std::function<bool(const llvm::LoadInst &)> nonnullGlobalLoad;
};
struct ImageNonnullArgument {
  llvm::Function *function = nullptr;
  unsigned argument = 0;
  unsigned callers = 0;
  bool inferred = false;
  std::string reason;
};
struct ImageNonnullResult {
  std::vector<ImageNonnullArgument> arguments;
  unsigned inferred = 0;
  unsigned rounds = 0;
};

// Existing source contracts are checked later at every BPF call. LLVM's
// optimization-only nonnull attribute and dereferenceable are not contracts.
inline bool checkedNonnullArgument(const llvm::Argument &argument) {
  using namespace llvm;
  auto *scope = argument.getParent()->getSubprogram();
  if (!scope) return false;
  for (DINode *node : scope->getRetainedNodes()) {
    auto *variable = dyn_cast<DILocalVariable>(node);
    if (!variable || variable->getScope() != scope ||
        variable->getArg() != argument.getArgNo() + 1) continue;
    auto *annotations = variable->getAnnotations().get();
    if (!annotations) continue;
    for (const MDOperand &metadata : annotations->operands()) {
      auto *tuple = dyn_cast_or_null<MDNode>(metadata.get());
      if (!tuple || tuple->getNumOperands() != 2) continue;
      auto *kind = dyn_cast_or_null<MDString>(tuple->getOperand(0));
      auto *value = dyn_cast_or_null<MDString>(tuple->getOperand(1));
      if (kind && value && kind->getString() == "btf_decl_tag" &&
          value->getString() == "arg:nonnull") return true;
    }
  }
  return false;
}

// Generated preconditions are checked by the verifier, but cannot seed the
// original-source caller analysis again after its call graph changes.
inline bool sourceNonnullArgument(const llvm::Argument &argument) {
  return !argument.getParent()->getAttributes().hasParamAttr(
      argument.getArgNo(),InferredMemoryContractAttribute) && checkedNonnullArgument(argument);
}

// A mandatory bounded access can require an incoming memory object without
// asserting a source non-null fact. The global call contract checks the actual
// pointer and its existing extent; do not seed all-caller inference or LLVM's
// null-undefined optimizations with this requirement. NULL-sensitive interfaces
// retain their source branches and their nullable ABI. A store establishes only
// this entry requirement; its permissions, value type and lifetime remain
// independent verifier obligations under the existing memory contract.
static inline bool storedAddressBitsOnly(llvm::PtrToIntInst &cast) {
  using namespace llvm;
  SmallVector<Value *,8> pending{&cast};SmallPtrSet<Value *,16> seen;
  bool stored=false;
  while(!pending.empty()) {
    Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(User *user:value->users()) {
      if(isa<DbgInfoIntrinsic>(user))continue;
      if(auto *store=dyn_cast<StoreInst>(user)) {
        if(store->getValueOperand()!=value)return false;
        stored=true;continue;
      }
      // Preserve Linux's parent/color representation. This does not prove
      // the stored pointer's type or lifetime, or permit reloading its bits
      // as a dereferenceable pointer. Those remain separate obligations.
      auto *binary=dyn_cast<BinaryOperator>(user);
      if(!binary || (binary->getOpcode()!=Instruction::And &&
          binary->getOpcode()!=Instruction::Or && binary->getOpcode()!=Instruction::Xor))return false;
      Value *other=binary->getOperand(0)==value ? binary->getOperand(1) : binary->getOperand(0);
      if(!isa<ConstantInt>(other))return false;
      pending.push_back(binary);
    }
  }
  return stored;
}
static inline bool requiresIncomingMemoryObjectImpl(llvm::Argument &argument,uint64_t bytes,
    llvm::SmallPtrSetImpl<llvm::Argument *> &active,
    llvm::DenseMap<std::pair<llvm::Argument *,uint64_t>,bool> &known) {
  using namespace llvm;
  // A recursive call supplies no new source requirement. Keep these facts
  // local to this query; the source graph and its contracts are still mutable.
  auto key=std::make_pair(&argument,bytes);
  if(auto found=known.find(key);found!=known.end())return found->second;
  if(!active.insert(&argument).second)return false;
  bool required=false;
  auto pop=make_scope_exit([&]{active.erase(&argument);known[key]=required;});
  if(!bytes || !argument.getType()->isPointerTy() ||
      argument.getType()->getPointerAddressSpace() || argument.hasByValAttr() ||
      argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
      argument.hasPreallocatedAttr())return false;
  Function &function=*argument.getParent();
  // A lazy linked source still owns its real body. Inspect that body before
  // extraction turns it into a declaration; unavailable IR supplies no fact.
  if(function.isMaterializable())
    if(auto error=function.materialize()) {consumeError(std::move(error));return false;}

  SmallVector<Value *,16> pending{&argument};SmallPtrSet<Value *,32> seen;
  while(!pending.empty()) {
    Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(User *user:value->users()) {
      if(isa<DbgInfoIntrinsic>(user))continue;
      if(auto *cast=dyn_cast<PtrToIntInst>(user))
        if(!storedAddressBitsOnly(*cast))return false;
      if(auto *comparison=dyn_cast<ICmpInst>(user))
        if(isa<ConstantPointerNull>(comparison->getOperand(0)) ||
            isa<ConstantPointerNull>(comparison->getOperand(1)))return false;
      if(isa<GetElementPtrInst>(user) || isa<BitCastInst>(user) ||
          isa<PHINode>(user) || isa<SelectInst>(user) || isa<FreezeInst>(user))
        if(user->getType()->isPointerTy())pending.push_back(user);
    }
  }
  DominatorTree dominance(function);
  SmallVector<ReturnInst *,8> returns;
  for(BasicBlock &block:function)
    if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator()))
      if(dominance.isReachableFromEntry(&block))returns.push_back(ret);
  if(returns.empty())return false;
  const DataLayout &layout=function.getParent()->getDataLayout();
  SmallPtrSet<BasicBlock *,32> accessBlocks;
  for(Instruction &instruction:instructions(function)) {
    Value *pointer=nullptr;Type *access=nullptr;
    SmallVector<Value *,2> pointers;
    uint64_t operationBytes=0;
    if(auto *load=dyn_cast<LoadInst>(&instruction)) {
      pointer=load->getPointerOperand();access=load->getType();
    } else if(auto *store=dyn_cast<StoreInst>(&instruction)) {
      pointer=store->getPointerOperand();access=store->getValueOperand()->getType();
    } else if(auto *atomic=dyn_cast<AtomicRMWInst>(&instruction)) {
      pointer=atomic->getPointerOperand();access=atomic->getValOperand()->getType();
    } else if(auto *atomic=dyn_cast<AtomicCmpXchgInst>(&instruction)) {
      pointer=atomic->getPointerOperand();access=atomic->getCompareOperand()->getType();
    } else if(auto *memory=dyn_cast<MemIntrinsic>(&instruction)) {
      // A nonempty constant transfer/fill accesses its actual memory operands.
      // Zero/dynamic lengths and lifetime/prefetch intrinsics imply no object.
      auto *length=dyn_cast<ConstantInt>(memory->getLength());
      if(!length || length->getValue().getActiveBits()>64 || length->isZero())continue;
      operationBytes=length->getZExtValue();
      pointers.push_back(memory->getRawDest());
      if(auto *copy=dyn_cast<MemTransferInst>(memory))pointers.push_back(copy->getRawSource());
    } else if(auto *call=dyn_cast<CallBase>(&instruction)) {
      for(Use &use:call->args())if(auto memory=koperationMemoryAccess(*call,use)) {
        pointer=use.get();operationBytes=memory->bytes;break;
      }
      // Forwarding does not make a mandatory source access optional. Inspect
      // the actual direct callee body, retaining the same null-observation,
      // bounded-access and returning-path conditions as a local access.
      // An extracted declaration can retain the source's checked requirement.
      // Optimizer-only pointer attributes and unknown targets grant no fact.
      auto *callee=call->getCalledFunction();
      if(callee && !callee->isInterposable() && !call->hasOperandBundles())
        for(unsigned index=0;index<call->arg_size() && index<callee->arg_size();++index) {
          Value *address=call->getArgOperand(index);
          if(!address->getType()->isPointerTy() || address->getType()->getPointerAddressSpace())continue;
          int64_t offset=0;
          if(GetPointerBaseWithConstantOffset(address,offset,layout)!=&argument ||
              offset<0 || uint64_t(offset)>=bytes)continue;
          auto *formal=callee->getArg(index);
          if(!formal->getType()->isPointerTy() || formal->getType()->getPointerAddressSpace() ||
              formal->hasByValAttr() || formal->hasStructRetAttr() ||
              formal->hasInAllocaAttr() || formal->hasPreallocatedAttr())continue;
          // A source-declared non-NULL call precondition must also be checked
          // at a forwarding entry. This is not an optimizer attribute and
          // establishes neither accessible bytes nor pointee trust. Require
          // the unchanged address: non-NULL of p+N does not imply p != NULL.
          bool needsObject=!offset && checkedNonnullArgument(*formal) &&
              !callee->getAttributes().hasParamAttr(index,InferredMemoryContractAttribute);
          if(!needsObject && callee->isDeclaration()) {
            auto contract=callee->getAttributes().getParamAttr(index,RequiredMemoryAttribute);
            uint64_t extent=0;
            needsObject=contract.isStringAttribute() &&
                !contract.getValueAsString().getAsInteger(10,extent) && extent &&
                extent<=bytes-uint64_t(offset);
          } else if(!needsObject)needsObject=requiresIncomingMemoryObjectImpl(*formal,bytes-uint64_t(offset),active,known);
          if(!needsObject)continue;
          if(llvm::all_of(returns,[&](ReturnInst *ret){return dominance.dominates(call,ret);}))return required=true;
          accessBlocks.insert(instruction.getParent());
        }
    }
    if(pointer)pointers.push_back(pointer);
    if(!operationBytes && (!access || !access->isSized()))continue;
    auto width=operationBytes ? TypeSize::getFixed(operationBytes) : layout.getTypeStoreSize(access);
    if(width.isScalable() || !width.getFixedValue())continue;
    for(Value *address:pointers) {
      if(address->getType()->getPointerAddressSpace())continue;
      auto offsets=joinedWriterOffsets(address,argument,layout);
      if(!offsets || offsets->low<0 || uint64_t(offsets->high)>=bytes ||
          width.getFixedValue()>bytes-uint64_t(offsets->high))continue;
      if(llvm::all_of(returns,[&](ReturnInst *ret){return dominance.dominates(&instruction,ret);}))return required=true;
      accessBlocks.insert(instruction.getParent());
    }
  }
  // Alternative source branches can each require this same incoming object
  // without one access dominating every return. Look for a returning path
  // that avoids all proved bounded accesses; cycles supply no new fact.
  SmallVector<BasicBlock *,16> blocks{&function.getEntryBlock()};
  SmallPtrSet<BasicBlock *,32> visited;
  while(!blocks.empty()) {
    BasicBlock *block=blocks.pop_back_val();
    if(!visited.insert(block).second || accessBlocks.contains(block))continue;
    if(isa<ReturnInst>(block->getTerminator()))return false;
    for(BasicBlock *next:successors(block))blocks.push_back(next);
  }
  return required=!accessBlocks.empty();
}
static inline bool requiresIncomingMemoryObject(llvm::Argument &argument,uint64_t bytes) {
  llvm::SmallPtrSet<llvm::Argument *,32> active;
  llvm::DenseMap<std::pair<llvm::Argument *,uint64_t>,bool> known;
  return requiresIncomingMemoryObjectImpl(argument,bytes,active,known);
}

// Preserve this checked source requirement before scalar packets introduce
// their own missing-packet return. This descriptor is never an LLVM nonnull
// fact and does not authorize a store, stored value or pointee access.
inline unsigned retainRequiredMemoryArguments(llvm::Function &function) {
  using namespace llvm;
  Module &module=*function.getParent();
  unsigned count=0;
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
  auto *scope=function.getSubprogram();
  if(function.isDeclaration() || !scope || !scope->getType())return 0;
  auto signature=scope->getType()->getTypeArray();
  if(signature.size()!=function.arg_size()+1)return 0;
  for(Argument &argument:function.args()) {
    auto *source=dyn_cast_or_null<DIType>(signature[argument.getArgNo()+1]);
    auto *pointer=dyn_cast_or_null<DIDerivedType>(ordinary(source));
    auto *extent=pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
        !pointer->getDWARFAddressSpace() ? ordinary(pointer->getBaseType()) : nullptr;
    if(!extent || !extent->getSizeInBits() || extent->getSizeInBits()%8 ||
        pointer->getSizeInBits()!=module.getDataLayout().getPointerSizeInBits(0) ||
        (isa<DICompositeType>(extent) && cast<DICompositeType>(extent)->isForwardDecl()))continue;
    bool described=false,conflict=false;
    for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))
      if(variable->getScope()==scope && variable->getArg()==argument.getArgNo()+1) {
        described=true;conflict|=variable->getType()!=source || !variable->getAnnotations().empty();
      }
    if(!described || conflict ||
        function.getAttributes().hasParamAttr(argument.getArgNo(),RequiredMemoryAttribute) ||
        !requiresIncomingMemoryObject(argument,extent->getSizeInBits()/8))continue;
    argument.addAttr(Attribute::get(module.getContext(),RequiredMemoryAttribute,
        std::to_string(extent->getSizeInBits()/8)));++count;
  }
  return count;
}
inline unsigned retainRequiredMemoryArguments(llvm::Module &module) {
  unsigned count=0;
  for(llvm::Function &function:module)count+=retainRequiredMemoryArguments(function);
  return count;
}

namespace image_nonnull_detail {
inline bool closedCalls(llvm::Value &value, llvm::Function &function,
    llvm::SmallPtrSetImpl<llvm::Value *> &seen,
    llvm::SmallVectorImpl<llvm::CallBase *> &calls) {
  using namespace llvm;
  if (!seen.insert(&value).second) return true;
  for (Use &use : value.uses()) {
    User *user = use.getUser();
    if (auto *call = dyn_cast<CallBase>(user)) {
      if (!call->isCallee(&use) || call->getCalledOperand()->stripPointerCastsAndAliases() != &function ||
          call->getFunctionType() != function.getFunctionType() ||
          call->getCallingConv() != function.getCallingConv()) return false;
      if (llvm::find(calls, call) == calls.end()) calls.push_back(call);
    } else if (auto *alias = dyn_cast<GlobalAlias>(user)) {
      if (!alias->hasLocalLinkage() || alias->isInterposable() ||
          !closedCalls(*alias, function, seen, calls)) return false;
    } else if (auto *operation = dyn_cast<Operator>(user)) {
      if (operation->getOpcode() != Instruction::BitCast ||
          !closedCalls(*cast<Value>(user), function, seen, calls)) return false;
    } else return false;
  }
  return true;
}

// A candidate is an original pointer expression, including pointer-typed
// loads and ordinary direct-call returns when the source checks NULL. Such a
// check establishes address bits only, not a modeled pointee. The declared
// contract must also pass every actual verifier call check for pointer type,
// bounds, address space and lifetime. Integer-to-pointer conversions, poison
// and opaque assembly are excluded even if the source compares them to NULL.
// Extracting a pointer member from an ordinary source call result has the
// same origin status as returning that pointer directly. This is eligibility
// for an exact source NULL check, never a non-null or lifetime fact itself.
// Do not accept inserted, loaded, intrinsic or integer-built aggregates here.
inline bool ordinarySourceCallResult(llvm::Value *value) {
  using namespace llvm;
  while(auto *extract=dyn_cast<ExtractValueInst>(value))
    value=extract->getAggregateOperand();
  auto *call=dyn_cast<CallBase>(value);
  auto *callee=call ? dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases()) : nullptr;
  return callee && !callee->isIntrinsic();
}
inline bool sourceOrigin(llvm::Value *value,
                        llvm::SmallPtrSetImpl<llvm::Value *> &active) {
  using namespace llvm;
  if (isa<ConstantPointerNull>(value) || active.contains(value)) return false;
  SmallVector<Value *, 16> pending{value}, grounded;
  SmallPtrSet<Value *, 16> seen, known;
  DenseMap<Value *, SmallVector<Value *, 4>> parents;
  auto edge = [&](Value *parent, Value *child, bool nullable) {
    if (!child->getType()->isPointerTy() || active.contains(child)) return false;
    if (isa<ConstantPointerNull>(child)) {
      if (!nullable) return false;
      if (known.insert(child).second) grounded.push_back(child);
    }
    parents[child].push_back(parent);
    pending.push_back(child);
    return true;
  };
  // Validate every alternative first. A backedge is an ordinary dependency,
  // not evidence by itself; integer casts, poison and opaque leaves refuse.
  for (unsigned i = 0; i < pending.size(); ++i) {
    Value *candidate = pending[i];
    if (!candidate->getType()->isPointerTy()) return false;
    if (!seen.insert(candidate).second) continue;
    bool leaf = isa<Argument>(candidate) || isa<AllocaInst>(candidate) ||
        isa<GlobalVariable>(candidate) || isa<LoadInst>(candidate) ||
        isa<ConstantPointerNull>(candidate);
    leaf |= ordinarySourceCallResult(candidate);
    if (leaf) {
      if (known.insert(candidate).second) grounded.push_back(candidate);
    } else if (auto *cast = dyn_cast<BitCastOperator>(candidate)) {
      if (!edge(candidate, cast->getOperand(0), false)) return false;
    } else if (auto *gep = dyn_cast<GEPOperator>(candidate)) {
      if (!edge(candidate, gep->getPointerOperand(), false)) return false;
    } else if (auto *select = dyn_cast<SelectInst>(candidate)) {
      if (!edge(candidate, select->getTrueValue(), true) ||
          !edge(candidate, select->getFalseValue(), true)) return false;
    } else if (auto *phi = dyn_cast<PHINode>(candidate)) {
      if (!phi->getNumIncomingValues()) return false;
      for (Value *incoming : phi->incoming_values())
        if (!edge(candidate, incoming, true)) return false;
    } else return false;
  }
  // Every node must reach an established source leaf. This least fixed point
  // accepts grounded loop joins without allowing one good alternative to
  // conceal a separate ungrounded cycle. It proves origin, never non-null.
  for (unsigned i = 0; i < grounded.size(); ++i)
    for (Value *parent : parents.lookup(grounded[i]))
      if (known.insert(parent).second) grounded.push_back(parent);
  return llvm::all_of(seen, [&](Value *candidate) { return known.contains(candidate); });
}

inline bool nonnullCondition(llvm::Value *value, llvm::Value *condition, bool truth,
                            llvm::SmallPtrSetImpl<llvm::Value *> &active) {
  using namespace llvm;
  if (!active.insert(condition).second) return false;
  bool result = false;
  if (auto *comparison = dyn_cast<ICmpInst>(condition)) {
    Value *left = comparison->getOperand(0), *right = comparison->getOperand(1);
    if (isa<ConstantPointerNull>(left)) std::swap(left, right);
    if (left == value && isa<ConstantPointerNull>(right))
      result = (comparison->getPredicate() == CmpInst::ICMP_NE && truth) ||
          (comparison->getPredicate() == CmpInst::ICMP_EQ && !truth);
    // A strict unsigned ordering between two runtime addresses excludes
    // zero only for the larger operand. Keep literal sentinels and other
    // address spaces out of this rule. This establishes no object range.
    if (comparison->isUnsigned() && (value == left || value == right) &&
        value->getType()->isPointerTy() &&
        !value->getType()->getPointerAddressSpace() &&
        !isa<Constant>(left) && !isa<Constant>(right) &&
        !comparison->getModule()->getDataLayout().isNonIntegralPointerType(value->getType())) {
      auto predicate = truth ? comparison->getPredicate() : comparison->getInversePredicate();
      result = (predicate == CmpInst::ICMP_UGT && value == left) ||
               (predicate == CmpInst::ICMP_ULT && value == right);
    }
  } else if (auto *selection = dyn_cast<SelectInst>(condition)) {
    if (selection->getType()->isIntegerTy(1)) {
      bool feasible = false;
      result = true;
      for (unsigned arm = 0; arm < 2; ++arm) {
        bool selected = arm == 0;
        Value *expression = selected ? selection->getTrueValue() : selection->getFalseValue();
        if (auto *choice=dyn_cast<ConstantInt>(selection->getCondition());
            choice && (!choice->isZero() != selected)) continue;
        if (auto *constant=dyn_cast<ConstantInt>(expression);
            constant && (!constant->isZero() != truth)) continue;
        feasible = true;
        // Each feasible way to reach this source edge must establish the
        // exact pointer's NULL comparison, in the selector or selected arm.
        // An unchecked alternative never inherits another arm's proof.
        result &= nonnullCondition(value,selection->getCondition(),selected,active) ||
            nonnullCondition(value,expression,truth,active);
      }
      result &= feasible;
    }
  } else if (auto *operation = dyn_cast<BinaryOperator>(condition)) {
    if (operation->getType()->isIntegerTy(1)) {
      if ((operation->getOpcode() == Instruction::And && truth) ||
          (operation->getOpcode() == Instruction::Or && !truth))
        result = nonnullCondition(value,operation->getOperand(0),truth,active) ||
            nonnullCondition(value,operation->getOperand(1),truth,active);
      else if (operation->getOpcode() == Instruction::Xor)
        for (unsigned i = 0; i < 2; ++i)
          if (auto *constant = dyn_cast<ConstantInt>(operation->getOperand(i)))
            result |= nonnullCondition(value,operation->getOperand(1-i),
                truth != !constant->isZero(),active);
    }
  }
  active.erase(condition);
  return result;
}
// Read the actual source branch edges, including earlier NULL comparisons
// and conjunctions. Optimization attributes and assumptions are not inputs.
inline bool nonzeroIncomingEdge(llvm::Value *value, llvm::BasicBlock &from,
                                llvm::BasicBlock &to);
inline bool sourceNonnullByBranch(llvm::Value *value, llvm::Instruction &site,
                                  llvm::DominatorTree &dominance,
                                  llvm::SmallPtrSetImpl<llvm::Value *> *incomingPath=nullptr) {
  using namespace llvm;
  for (auto *node = dominance.getNode(site.getParent()); node; node = node->getIDom()) {
    BasicBlock *block = node->getBlock();
    if (auto *dispatch = dyn_cast<SwitchInst>(block->getTerminator())) {
      auto *target = dispatch->getDefaultDest();
      if (nonzeroIncomingEdge(value,*block,*target) &&
          dominance.dominates(BasicBlockEdge(block,target),site.getParent())) return true;
      continue;
    }
    auto *branch = dyn_cast<BranchInst>(block->getTerminator());
    if (!branch || !branch->isConditional() || branch->getSuccessor(0) == branch->getSuccessor(1)) continue;
    for (unsigned edge = 0; edge < 2; ++edge) {
      if (!dominance.dominates(BasicBlockEdge(block,branch->getSuccessor(edge)),site.getParent())) continue;
      SmallPtrSet<Value *,16> active;
      if (nonnullCondition(value,branch->getCondition(),edge == 0,active)) return true;
    }
  }
  // Loop rotation checks incoming pointers on the preheader/backedge, then
  // merges them into a PHI. No single edge dominates the body on every
  // iteration, but each actual incoming value still has its source check.
  auto *phi=dyn_cast<PHINode>(value);
  if(!phi || !phi->getNumIncomingValues() || !dominance.dominates(phi,&site))return false;
  SmallPtrSet<Value *,16> localPath;
  auto &path=incomingPath ? *incomingPath:localPath;
  if(!path.insert(value).second)return false;
  auto leave=make_scope_exit([&]{path.erase(value);});
  for(unsigned i=0;i<phi->getNumIncomingValues();++i) {
    Value *input=phi->getIncomingValue(i);
    BasicBlock *from=phi->getIncomingBlock(i);
    if(!nonzeroIncomingEdge(input,*from,*phi->getParent()) &&
       !sourceNonnullByBranch(input,*from->getTerminator(),dominance,&path))return false;
  }
  return true;
}
inline bool nonzeroIncomingEdge(llvm::Value *value, llvm::BasicBlock &from,
                                llvm::BasicBlock &to) {
  using namespace llvm;
  // A sentinel switch can route zero away from its default edge. Require
  // the exact source pointer and its full integral address representation.
  if (auto *dispatch = dyn_cast<SwitchInst>(from.getTerminator())) {
    auto *bits = dyn_cast<PtrToIntInst>(dispatch->getCondition());
    if (!bits || bits->getPointerOperand() != value || dispatch->getDefaultDest() != &to ||
        value->getType()->getPointerAddressSpace() != 0) return false;
    const auto &layout = dispatch->getModule()->getDataLayout();
    if (layout.isNonIntegralPointerType(value->getType()) ||
        bits->getType() != layout.getIntPtrType(value->getType())) return false;
    for (auto arm : dispatch->cases())
      if (arm.getCaseValue()->isZero()) return arm.getCaseSuccessor() != &to;
    return false;
  }
  auto *branch = dyn_cast<BranchInst>(from.getTerminator());
  if (!branch || !branch->isConditional() || branch->getSuccessor(0) == branch->getSuccessor(1)) return false;
  SmallPtrSet<Value *,16> active;
  unsigned edge = branch->getSuccessor(0) == &to ? 0 : 1;
  return branch->getSuccessor(edge) == &to && nonnullCondition(value,branch->getCondition(),edge == 0,active);
}

// Evaluate source byte offsets in wider signed arithmetic rather than GEP's
// wrapping index arithmetic. A wrapped index/multiply/sum is not object proof.
inline bool constantGEPByteOffset(const llvm::GEPOperator &gep,
                                 const llvm::DataLayout &layout, llvm::APInt &offset) {
  using namespace llvm;
  unsigned bits = layout.getIndexTypeSizeInBits(gep.getType());
  if (!bits || bits > 64) return false;
  offset = APInt(128,0);
  for (auto index = gep_type_begin(&gep), end = gep_type_end(&gep); index != end; ++index) {
    auto *constant = dyn_cast<ConstantInt>(index.getOperand());
    if (!constant || !constant->getValue().isSignedIntN(bits)) return false;
    APInt term(128,0);
    if (index.isStruct()) {
      auto *type = index.getStructType();
      if (constant->isNegative() || constant->getValue().getActiveBits() > 64 ||
          constant->getZExtValue() >= type->getNumElements()) return false;
      term = APInt(128,layout.getStructLayout(type)->getElementOffset(constant->getZExtValue()));
    } else {
      if (!index.getIndexedType()->isSized() ||
          (index.isVector() && !layout.typeSizeEqualsStoreSize(index.getIndexedType()))) return false;
      auto stride = index.getSequentialElementStride(layout);
      if (stride.isScalable()) return false;
      bool overflow = false;
      term = constant->getValue().sextOrTrunc(128).smul_ov(APInt(128,stride.getFixedValue()),overflow);
      if (overflow || !term.isSignedIntN(bits)) return false;
    }
    bool overflow = false;
    offset = offset.sadd_ov(term,overflow);
    if (overflow || !offset.isSignedIntN(bits)) return false;
  }
  return true;
}
inline bool constantAddress(llvm::Value *value,const llvm::DataLayout &layout,
                            llvm::Value *&base,llvm::APInt &offset) {
  using namespace llvm;
  offset = APInt(128,0);
  unsigned bits = value->getType()->isPointerTy() ? layout.getIndexTypeSizeInBits(value->getType()) : 0;
  if (!bits || bits > 64) return false;
  SmallPtrSet<Value *,16> seen;
  while (seen.insert(value).second) {
    if (auto *cast = dyn_cast<BitCastOperator>(value)) value = cast->getOperand(0);
    else if (auto *gep = dyn_cast<GEPOperator>(value)) {
      APInt delta(128,0);
      if (!constantGEPByteOffset(*gep,layout,delta)) return false;
      bool overflow = false;
      offset = offset.sadd_ov(delta,overflow);
      if (overflow || !offset.isSignedIntN(bits)) return false;
      value = gep->getPointerOperand();
    } else {base = value;return true;}
  }
  return false;
}
inline bool objectAddress(llvm::Value *value, const llvm::DataLayout &layout,
                          llvm::SmallPtrSetImpl<llvm::Value *> &active,
                          uint64_t &bytes, uint64_t &offset) {
  using namespace llvm;
  if (!active.insert(value).second) return false;
  Value *base = nullptr;APInt address(128,0);
  bool result = constantAddress(value,layout,base,address);
  if (result) {
    result = false;
    if (auto *global = dyn_cast<GlobalVariable>(base)) {
      if (!global->hasExternalWeakLinkage() && global->getValueType()->isSized()) {
        TypeSize size = layout.getTypeAllocSize(global->getValueType());
        if (!size.isScalable() && size.getFixedValue()) {bytes = size.getFixedValue();result = true;}
      }
    } else if (auto *allocation = dyn_cast<AllocaInst>(base)) {
      auto size = allocation->getAllocationSize(layout);
      if (size && !size->isScalable() && size->getFixedValue()) {bytes = size->getFixedValue();result = true;}
    }
    if (result) {
      result = !address.isNegative() && address.ult(APInt(128,bytes));
      if (result) offset = address.getZExtValue();
    }
  }
  active.erase(value);
  return result;
}
// Equality to a real object can refine a nullable join. Cycles here only
// check origin eligibility; they never seed a nullability fact. Poison and
// integer address alternatives remain disallowed even on an equality edge.
inline bool equalitySourceOrigin(llvm::Value *value,llvm::SmallPtrSetImpl<llvm::Value *> &active) {
  using namespace llvm;
  if (!value->getType()->isPointerTy()) return false;
  if (!active.insert(value).second) return true;
  bool result = isa<Argument>(value) || isa<AllocaInst>(value) || isa<GlobalVariable>(value) ||
      isa<LoadInst>(value) || isa<ConstantPointerNull>(value) || ordinarySourceCallResult(value);
  if (auto *cast = dyn_cast<BitCastOperator>(value)) result = equalitySourceOrigin(cast->getOperand(0),active);
  else if (auto *gep = dyn_cast<GEPOperator>(value)) result = equalitySourceOrigin(gep->getPointerOperand(),active);
  else if (auto *call = dyn_cast<CallBase>(value)) {
    auto *callee = dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
    result = callee && !callee->isIntrinsic();
  } else if (auto *select = dyn_cast<SelectInst>(value))
    result = equalitySourceOrigin(select->getTrueValue(),active) && equalitySourceOrigin(select->getFalseValue(),active);
  else if (auto *phi = dyn_cast<PHINode>(value)) {
    result = phi->getNumIncomingValues() != 0;
    for (Value *input : phi->incoming_values()) result &= equalitySourceOrigin(input,active);
  }
  active.erase(value);return result;
}
inline bool dominatingObjectEquality(llvm::Value *value,llvm::Instruction &site,
                                     llvm::DominatorTree &dominance) {
  using namespace llvm;
  const DataLayout &layout = site.getModule()->getDataLayout();
  SmallPtrSet<Value *,16> eligible;
  if (!equalitySourceOrigin(value,eligible)) return false;
  Value *base = nullptr;APInt offset(128,0);
  if (!constantAddress(value,layout,base,offset) || isa<ConstantPointerNull>(base)) return false;
  for (auto *node = dominance.getNode(site.getParent());node;node = node->getIDom()) {
    BasicBlock *block = node->getBlock();
    auto *branch = dyn_cast<BranchInst>(block->getTerminator());
    if (!branch || !branch->isConditional() || branch->getSuccessor(0) == branch->getSuccessor(1)) continue;
    auto *comparison = dyn_cast<ICmpInst>(branch->getCondition());
    if (!comparison || (comparison->getPredicate() != CmpInst::ICMP_EQ &&
                        comparison->getPredicate() != CmpInst::ICMP_NE)) continue;
    unsigned equalityEdge = comparison->getPredicate() == CmpInst::ICMP_EQ ? 0 : 1;
    if (!dominance.dominates(BasicBlockEdge(block,branch->getSuccessor(equalityEdge)),site.getParent())) continue;
    for (unsigned side = 0;side != 2;++side) {
      Value *tested = comparison->getOperand(side), *fixed = comparison->getOperand(1-side);
      if (tested->getType() != value->getType()) continue;
      Value *testedBase = nullptr;APInt testedOffset(128,0);
      if (!constantAddress(tested,layout,testedBase,testedOffset) || testedBase != base) continue;
      SmallPtrSet<Value *,16> path;uint64_t bytes = 0,fixedOffset = 0;
      if (!objectAddress(fixed,layout,path,bytes,fixedOffset)) continue;
      bool overflow = false;
      APInt delta = offset.ssub_ov(testedOffset,overflow);
      unsigned bits = layout.getIndexTypeSizeInBits(value->getType());
      if (overflow || !delta.isSignedIntN(bits)) continue;
      APInt final = APInt(128,fixedOffset).sadd_ov(delta,overflow);
      if (!overflow && !final.isNegative() && final.ult(APInt(128,bytes))) return true;
    }
  }
  return false;
}
} // namespace image_nonnull_detail

// Reusable nullability evidence at the original source call/store. A source
// NULL edge or an established formal can justify declaring a nonnull contract;
// each actual call must still pass L1 pointer/type/bounds/lifetime checks.
// LLVM nonnull attributes, dereferences and assumptions do not seed inference.
inline bool sourceNonnullAt(llvm::Value *value, llvm::Instruction &site,
    llvm::DominatorTree &dominance,
    const llvm::SmallPtrSetImpl<const llvm::Argument *> &inferred,
    const ImageNonnullOptions &options = {},
    llvm::SmallPtrSetImpl<llvm::Value *> *incomingPath = nullptr) {
  using namespace llvm;
  const DataLayout &layout = site.getModule()->getDataLayout();
  // A NULL alternative is an eligible source origin inside a join, so the
  // source may check that joined value. Literal NULL never proves non-null.
  if (isa<ConstantPointerNull>(value)) return false;
  SmallPtrSet<Value *, 16> active;
  if (!image_nonnull_detail::sourceOrigin(value, active))
    return image_nonnull_detail::dominatingObjectEquality(value,site,dominance);
  if (image_nonnull_detail::sourceNonnullByBranch(value,site,dominance)) return true;
  SmallPtrSet<Value *,16> localPath;
  auto &path = incomingPath ? *incomingPath : localPath;
  // An origin cycle is allowed, but a cycle of incoming-edge proofs cannot
  // establish non-null without a source check. Share this path across edges.
  if (!path.insert(value).second) return false;
  auto leavePath = make_scope_exit([&] {path.erase(value);});
  std::function<bool(Value *)> prove = [&](Value *candidate) {
    if (!active.insert(candidate).second) return false;
    bool result = false;
    if (isa<Argument>(candidate) || isa<LoadInst>(candidate) || isa<CallBase>(candidate)) {
      // A select may combine several independently source-checked values.
      // Check each exact operand at this use, rather than requiring a new
      // source comparison of the selected value itself.
      if (image_nonnull_detail::sourceNonnullByBranch(candidate,site,dominance)) {
        active.erase(candidate);return true;
      }
    }
    if (auto *argument = dyn_cast<Argument>(candidate))
      result = inferred.count(argument) || sourceNonnullArgument(*argument) ||
          (options.checkedNonnull && options.checkedNonnull(*argument));
    else if (auto *load = dyn_cast<LoadInst>(candidate))
      result = options.nonnullGlobalLoad && options.nonnullGlobalLoad(*load);
    else if (auto *cast = dyn_cast<BitCastOperator>(candidate)) result = prove(cast->getOperand(0));
    else if (auto *select = dyn_cast<SelectInst>(candidate)) {
      result = true;
      for (unsigned arm = 0; arm != 2; ++arm) {
        bool selected = arm == 0;
        if (auto *constant = dyn_cast<ConstantInt>(select->getCondition());
            constant && (!constant->isZero() != selected)) continue;
        Value *input = selected ? select->getTrueValue() : select->getFalseValue();
        // The source selector guards this exact arm even when there is no
        // separate branch at the use. Every feasible arm needs its own proof;
        // a checked pointer cannot establish another operand or a stale load.
        SmallPtrSet<Value *,16> condition;
        result &= prove(input) || image_nonnull_detail::nonnullCondition(
            input,select->getCondition(),selected,condition);
      }
    }
    else if (auto *phi = dyn_cast<PHINode>(candidate)) {
      result = phi->getNumIncomingValues() != 0;
      for (unsigned i = 0; i < phi->getNumIncomingValues(); ++i) {
        Value *input = phi->getIncomingValue(i);
        // Each predecessor may itself contain the source NULL branch.
        Instruction &edge = *phi->getIncomingBlock(i)->getTerminator();
        if (input == candidate ||
            (!image_nonnull_detail::nonzeroIncomingEdge(input, *phi->getIncomingBlock(i), *phi->getParent()) &&
             !sourceNonnullAt(input, edge, dominance, inferred, options, &path))) {result = false; break;}
      }
    } else {
      SmallPtrSet<Value *,16> path;
      uint64_t bytes = 0, offset = 0;
      result = image_nonnull_detail::objectAddress(candidate, layout, path, bytes, offset);
    }
    active.erase(candidate);
    return result;
  };
  return prove(value) || image_nonnull_detail::dominatingObjectEquality(value,site,dominance);
}

inline ImageNonnullResult inferImageNonnullArguments(llvm::Module &module,
                                                      const ImageNonnullOptions &options = {}) {
  using namespace llvm;
  ImageNonnullResult result;
  struct Definition { Function *function; SmallVector<CallBase *,8> calls; bool closed; bool physical; };
  std::vector<Definition> definitions;
  SmallPtrSet<const Argument *,32> facts;
  DenseMap<Function *, std::unique_ptr<DominatorTree>> dominators;
  DenseMap<Function *, SmallVector<CallBase *,8>> directCalls;
  for (Function &caller : module) for (Instruction &instruction : instructions(caller))
    if (auto *call = dyn_cast<CallBase>(&instruction))
      if (auto *target = dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases()))
        directCalls[target].push_back(call);
  for (Function &function : module) {
    // Old inference is never an input seed: rerunning after a new NULL caller
    // must remove the old contract. Genuine checked source contracts remain.
    for (Argument &argument : function.args()) function.removeParamAttr(argument.getArgNo(), InferredNonnullAttribute);
    if (function.isDeclaration()) continue;
    Definition definition{&function, {}, false, options.openCallers && options.openCallers(function)};
    SmallPtrSet<Value *,16> seen;
    SmallVector<CallBase *,8> observed;
    bool closedUses = image_nonnull_detail::closedCalls(function, function, seen, observed);
    definition.calls = std::move(directCalls[&function]);
    definition.closed = !definition.physical && !function.isVarArg() && !function.isInterposable() &&
        (function.hasLocalLinkage() || options.completeImage) && closedUses && !definition.calls.empty();
    definitions.push_back(std::move(definition));
  }
  // One iteration consumes only previously grounded facts, never a proposed
  // result from its own caller cycle. Finite pointer formals bound termination.
  bool changed;
  do {
    changed = false;
    SmallVector<const Argument *,32> next;
    for (Definition &definition : definitions) {
      if (!definition.closed) continue;
      for (Argument &argument : definition.function->args()) {
        if (!argument.getType()->isPointerTy() || facts.count(&argument)) continue;
        bool all = true;
        for (CallBase *call : definition.calls) {
          auto &tree = dominators[call->getFunction()];
          if (!tree) tree = std::make_unique<DominatorTree>(*call->getFunction());
          if (argument.getArgNo() >= call->arg_size() ||
              !sourceNonnullAt(call->getArgOperand(argument.getArgNo()), *call, *tree, facts, options)) { all = false; break; }
        }
        if (all) next.push_back(&argument);
      }
    }
    for (const Argument *argument : next) changed |= facts.insert(argument).second;
    ++result.rounds;
  } while (changed);
  for (Definition &definition : definitions) {
    for (Argument &argument : definition.function->args()) {
      if (!argument.getType()->isPointerTy()) continue;
      bool inferred = facts.count(&argument);
      result.arguments.push_back({definition.function, argument.getArgNo(),
          unsigned(definition.calls.size()), inferred,
          inferred ? "all-callers-nonnull" : definition.physical ? "open-physical-callers" : definition.closed ? "unproved-caller" : "open-call-uses"});
      if (inferred) { definition.function->addParamAttr(argument.getArgNo(),
          Attribute::get(module.getContext(), InferredNonnullAttribute)); ++result.inferred; }
    }
  }
  return result;
}
} // namespace ebpfos
#endif
