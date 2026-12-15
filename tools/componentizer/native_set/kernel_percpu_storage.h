// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "global_storage_views.h"
#include "../idioms/percpu_symbol_types.h"
#include "../idioms/percpu_effects.h"
#include "../idioms/percpu_instance_expression.h"
#include "../idioms/percpu_pointer_type.h"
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

  // A pointer guard is already a use of one of the casts. Choose an
  // existing evaluation that dominates all others, independent of block
  // order. Never speculate a selection onto a bypass path.
  DominatorTree dom(*address->getFunction());
  Instruction *point=address;
  for(auto *user:sum->users())
    if(dom.dominates(cast<Instruction>(user),point))point=cast<Instruction>(user);
  for(auto *user:sum->users())
    if(point!=user && !dom.dominates(point,cast<Instruction>(user)))return;
  if(point!=address)address->moveBefore(point);
  for(auto *peer:peers) {
    peer->replaceAllUsesWith(address);
    peer->eraseFromParent();
  }
  for(auto *guard:guards) {
    IRBuilder<> test(guard);
    guard->replaceAllUsesWith(test.CreateICmp(guard->getPredicate(),address,
        Constant::getNullValue(address->getType())));
    guard->eraseFromParent();
  }
}

inline bool cpuNullTest(llvm::Use &use) {
  auto *cmp=llvm::dyn_cast<llvm::ICmpInst>(use.getUser());
  return cmp && cmp->isEquality() &&
      llvm::isa<llvm::ConstantPointerNull>(cmp->getOperand(1-use.getOperandNo()));
}

// A source null test can follow a choice between CPU instances. Factor
// the common field displacement only when every arm came from a bound
// selection. Keep each helper on its original path and test the chosen base.
inline llvm::Value *joinCpuSelections(llvm::Instruction *join,
                              const llvm::SmallPtrSetImpl<llvm::Value *> &fields) {
  using namespace llvm;
  unsigned first=isa<SelectInst>(join) ? 1:0;
  Value *offset=nullptr;
  for(unsigned i=first;i<join->getNumOperands();++i) {
    Value *input=join->getOperand(i);
    if(!fields.contains(input))return nullptr;
    auto *index=cast<GetElementPtrInst>(input)->getOperand(1);
    if(offset && offset!=index)return nullptr;
    offset=index;
  }
  auto *point=isa<PHINode>(join) ? join->getParent()->getFirstNonPHI():join->getNextNode();
  if(!offset || point->isEHPad())return nullptr;
  auto *base=join->clone();
  for(unsigned i=first;i<join->getNumOperands();++i)
    base->setOperand(i,cast<GetElementPtrInst>(join->getOperand(i))->getPointerOperand());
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
  SmallPtrSet<Value *,16> fields;
  SmallSetVector<Instruction *,8> joins;
  auto rememberField=[&](Value *field) {
    fields.insert(field);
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
