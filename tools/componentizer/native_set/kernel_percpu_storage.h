// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "global_storage_views.h"
#include "../idioms/percpu_symbol_types.h"
#include "../idioms/percpu_effects.h"
#include "../idioms/percpu_instance_expression.h"
#include "../idioms/percpu_pointer_type.h"
#include "../idioms/pointer_predicates.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SetVector.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Transforms/Utils/Local.h"

namespace ebpfos::native_set {
// Keep pointer and integer zero tests of the same address on one
// helper result. A second selection would need its own null check.
inline void shareCpuAddressTest(llvm::IntToPtrInst *address) {
  using namespace llvm;
  using namespace llvm::PatternMatch;
  auto *sum=address->getOperand(0);
  if(sum->hasOneUse())return;
  SmallVector<ICmpInst *,2> guards;
  SmallVector<IntToPtrInst *,4> peers;
  for(Use &use:sum->uses()) {
    if(auto *peer=dyn_cast<IntToPtrInst>(use.getUser())) {
      if(peer->getType()!=address->getType())return;
      if(peer!=address)peers.push_back(peer);
      continue;
    }
    auto *cmp=dyn_cast<ICmpInst>(use.getUser());
    if(!cmp || !cmp->isEquality() ||
        !match(cmp->getOperand(1-use.getOperandNo()),m_Zero()))return;
    guards.push_back(cmp);
  }

  // Start at the earliest existing test or cast dominating this cast.
  // Independent branches keep their own selections. Never move one
  // onto a path that bypasses its test.
  DominatorTree dom(*address->getFunction());
  Instruction *point=address;
  for(auto *user:sum->users())
    if(dom.dominates(cast<Instruction>(user),point))point=cast<Instruction>(user);
  if(point!=address)address->moveBefore(point);
  for(auto *peer:peers) {
    if(!dom.dominates(address,peer))continue;
    peer->replaceAllUsesWith(address);
    peer->eraseFromParent();
  }
  for(auto *guard:guards) {
    if(!dom.dominates(address,guard))continue;
    IRBuilder<> test(guard);
    guard->replaceAllUsesWith(test.CreateICmp(guard->getPredicate(),address,
        Constant::getNullValue(address->getType())));
    guard->eraseFromParent();
  }
}

inline bool cpuNullTest(llvm::Use &use) {
  return addressZeroComparison(use) || addressWordNullTest(use.getUser());
}

// Adding a field displacement to an explicit null arm would change its
// value. Only form the field for uses reached through the non-null edge.
inline bool guardedCpuFieldUses(llvm::Instruction *join) {
  using namespace llvm;
  SmallVector<BasicBlockEdge,4> nonnull;
  auto collect=[&](User *test) {
    auto *cmp=cast<ICmpInst>(test);
    for(User *user:cmp->users()) {
      auto *branch=dyn_cast<BranchInst>(user);
      if(!branch || !branch->isConditional() || branch->getCondition()!=cmp)continue;
      auto *target=branch->getSuccessor(cmp->getPredicate()==ICmpInst::ICMP_EQ);
      nonnull.emplace_back(branch->getParent(),target);
    }
  };
  for(Use &use:join->uses()) {
    if(!cpuNullTest(use))continue;
    if(auto *word=dyn_cast<PtrToIntInst>(use.getUser())) {
      for(User *test:word->users())collect(test);
    } else collect(use.getUser());
  }
  if(nonnull.empty())return false;
  // Independent branches can guard different reads of the same choice.
  // Every field use still needs a dominating non-null edge of its own.
  DominatorTree dom(*join->getFunction());
  return all_of(join->uses(),[&](Use &use) {
    return cpuNullTest(use) || any_of(nonnull,[&](const BasicBlockEdge &edge) {
      return dom.dominates(edge,use);
    });
  });
}

// Factor a common displacement from bound selections, keeping each
// helper on its original path and testing the chosen base.
inline llvm::Value *joinCpuSelections(llvm::Instruction *join,
                              llvm::DenseMap<llvm::Value *,llvm::Value *> &fields) {
  using namespace llvm;
  unsigned first=isa<SelectInst>(join) ? 1:0;
  Value *offset=nullptr;
  bool nullableArm=false;
  for(unsigned i=first;i<join->getNumOperands();++i) {
    Value *input=join->getOperand(i);
    if(isa<ConstantPointerNull>(input)) {nullableArm=true;continue;}
    auto *index=fields.lookup(input);
    if(!index || (offset && offset!=index))return nullptr;
    if(!isa<GetElementPtrInst>(input))nullableArm=true;
    offset=index;
  }
  auto *point=isa<PHINode>(join) ? join->getParent()->getFirstNonPHI():join->getNextNode();
  if(!offset || point->isEHPad())return nullptr;
  // Defer a nullable choice used only by another choice. Leave the
  // original values intact until the final guard and all offsets agree.
  if(nullableArm && join->hasOneUse() && isa<PHINode,SelectInst>(*join->user_begin())) {
    fields[join]=offset;
    return join;
  }
  if(nullableArm && !guardedCpuFieldUses(join))return nullptr;
  auto *base=join->clone();
  SmallVector<Instruction *,4> pending{base};
  while(!pending.empty()) {
    auto *choice=pending.pop_back_val();
    for(Use &input:choice->operands()) {
      if(auto *field=dyn_cast<GetElementPtrInst>(input.get()))
        input.set(field->getPointerOperand());
      else if(input->getType()->isPointerTy() && isa<PHINode,SelectInst>(input.get()))
        pending.push_back(cast<Instruction>(input.get()));
    }
  }
  base->insertBefore(join);
  IRBuilder<> builder(point);
  auto *field=builder.CreateGEP(builder.getInt8Ty(),base,offset,"kernel.cpu.field");
  join->replaceUsesWithIf(base,cpuNullTest);
  join->replaceAllUsesWith(field);
  join->eraseFromParent();
  return field;
}

// Select the same original CPU instance as Linux's offset-array expression.
// The source array must already be bound to immutable native storage. Neither
// its numeric contents nor a cast can manufacture the selected capability.
inline unsigned selectKernelCpuInstances(llvm::Module &module,
    bool nativeOffsetsAfterInit,const ebpfos::BTF &image,
    const llvm::SmallPtrSetImpl<llvm::GlobalVariable *> &boundGlobals) {
  using namespace llvm;
  if(!nativeOffsetsAfterInit)return 0;
  auto *offsets=module.getGlobalVariable("__per_cpu_offset",true);
  if(!offsets || offsets->getSection()!=".ksyms" || offsets->hasInitializer())return 0;
  SmallVector<WeakTrackingVH,16> addresses;
  SmallSetVector<Instruction *,8> guarded;
  for(Function &function:module)for(Instruction &instruction:instructions(function)) {
    if(auto *address=dyn_cast<IntToPtrInst>(&instruction))addresses.push_back(address);
    else if(isa<PHINode,SelectInst>(instruction) && instruction.getType()->isPointerTy() &&
            any_of(instruction.uses(),cpuNullTest))guarded.insert(&instruction);
  }
  // Trace only choices feeding a source null test. An unguarded merge
  // should keep its original field addresses and debug locations.
  for(unsigned i=0;i<guarded.size();++i)
    for(Value *input:guarded[i]->operands())
      if(input->getType()->isPointerTy() && isa<PHINode,SelectInst>(input))
        guarded.insert(cast<Instruction>(input));
  DenseMap<Value *,Value *> fields;
  SmallSetVector<Instruction *,8> joins;
  auto rememberField=[&](Value *field) {
    if(auto *gep=dyn_cast<GetElementPtrInst>(field))fields[field]=gep->getOperand(1);
    for(User *user:field->users())
      if(auto *use=dyn_cast<Instruction>(user);use && guarded.contains(use))joins.insert(use);
  };
  unsigned changed=0;
  for(auto &candidate:addresses) {
    auto *address=dyn_cast_or_null<IntToPtrInst>(candidate);if(!address)continue;
    auto source=ebpfos::cpuInstanceExpression(*address,offsets);if(!source)continue;
    Value *cpu=nullptr,*templateAddress=source->templateAddress;
    auto cpuIndex=[&]()->Value * {
      if(!cpu)cpu=ebpfos::materializeCpuInstanceIndex(*source,offsets,address);
      return cpu;
    };
    auto eraseAddress=[&](Value *replacement) {
      auto *sum=cast<Instruction>(address->getOperand(0));
      address->replaceAllUsesWith(replacement);address->eraseFromParent();
      RecursivelyDeleteTriviallyDeadInstructions(sum);
    };
    auto field=x86_effects::cpuFieldAddress(templateAddress,1,module.getDataLayout());
    Value *root=nullptr;uint64_t displacement=0;
    if(field && field->indices.empty() && x86_effects::cpuAreaBound(*field->global) &&
        field->global->getMetadata("ebpfos.percpu.symbol")) {
      IRBuilder<> builder(address);builder.SetCurrentDebugLocation(address->getDebugLoc());
      root=x86_effects::cpuTemplate(*field->global);if(!root)continue;
      x86_effects::exposeCpuSymbol(*field->global);
      displacement=x86_effects::cpuAreaNumber(*field->global,2)+field->first;
    } else if(auto *loaded=dyn_cast<LoadInst>(templateAddress)) {
      auto *global=dyn_cast<GlobalVariable>(loaded->getPointerOperand()->stripPointerCasts());
      if(!global || !boundGlobals.contains(global))continue;
      auto ids=image.storageVariables(global->getName());if(ids.size()!=1)continue;
      // The bound VAR can describe the pointer directly or through a storage view.
      unsigned storage=image.type(ids.front())->type;
      unsigned value=globalStorageValue(image.data,storage);
      if(!kernelCpuPointer(image,value ? value : storage))continue;
      // A positive key can guard a single word in a resident CPU slot.
      // Keep the original offset table and slot load together so the kernel
      // can match both addresses against the subsystem's registered borrow.
      auto *block=address->getParent();
      auto *pred=block->getSinglePredecessor();
      auto *branch=pred ? dyn_cast<BranchInst>(pred->getTerminator()) : nullptr;
      auto *read=address->hasOneUse() ? dyn_cast<LoadInst>(*address->user_begin()) : nullptr;
      if(read && read->getParent()==block && read->isVolatile() && !read->isAtomic() &&
         read->getType()->isIntegerTy(64) && loaded->getParent()==block &&
         branch && branch->isConditional() && branch->getSuccessor(0)==block) {
        auto *test=dyn_cast<ICmpInst>(branch->getCondition());
        auto *key=test ? dyn_cast<LoadInst>(test->getOperand(0)) : nullptr;
        if(key && key->isVolatile() && key->getType()->isIntegerTy(32) &&
           test->getPredicate()==ICmpInst::ICMP_SGT && isa<ConstantInt>(test->getOperand(1)) &&
           cast<ConstantInt>(test->getOperand(1))->isZero() &&
           boundGlobals.contains(dyn_cast<GlobalVariable>(key->getPointerOperand())))
          continue;
      }
      // Retain this exact load (including volatile/atomic ordering). The
      // common helper-argument rule checks NULL before selection; ordinary
      // pointer provenance and per-CPU lifetime remain verifier obligations.
      root=loaded;
    } else continue;
    shareCpuAddressTest(address);
    IRBuilder<> builder(address);builder.SetCurrentDebugLocation(address->getDebugLoc());
    auto *signature=FunctionType::get(builder.getPtrTy(),{builder.getPtrTy(),builder.getInt32Ty()},false);
    auto *helper=ConstantExpr::getIntToPtr(builder.getInt64(153),PointerType::getUnqual(signature));
    auto *selected=builder.CreateCall(signature,helper,{root,builder.CreateZExtOrTrunc(cpuIndex(),builder.getInt32Ty())},"kernel.cpu");
    // The helper selects the enclosing area, not the source symbol. Preserve
    // existing null tests on that selection: adding the symbol displacement
    // to a null result would turn it into a non-null address.
    if(field)for(Use &use:make_early_inc_range(address->uses()))
      if(cpuNullTest(use))use.set(selected);
    // Stock bpf_per_cpu_ptr remains nullable; the verifier checks every use.
    Value *replacement=builder.CreateGEP(builder.getInt8Ty(),selected,
        field ? builder.CreateAdd(x86_effects::cpuAreaDisplacement(*field->global),
            builder.getInt64(displacement-x86_effects::cpuAreaNumber(*field->global,2))) :
            builder.getInt64(displacement),"kernel.cpu.field");
    eraseAddress(replacement);++changed;
    if(field)rememberField(replacement);
  }
  // Revisit a downstream choice when its last incoming field is ready.
  // Cycles cannot supply their own missing input.
  while(!joins.empty())
    if(auto *field=joinCpuSelections(joins.pop_back_val(),fields))rememberField(field);
  return changed;
}
} // namespace ebpfos::native_set
