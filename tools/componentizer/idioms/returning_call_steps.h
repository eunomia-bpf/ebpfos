// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "returning_loop_steps.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/IR/InstIterator.h"
#include "image_nonnull_arguments.h"
#include "source_normal_returns.h"

namespace ebpfos::returning_steps {
struct Child {
  llvm::Function *step;
  Plan plan;
};
struct CallFrame {
  llvm::Function *source;
  Child child;
  llvm::BasicBlock *poll;
  llvm::CallInst *invoke;
  unsigned resumePhase = 0;
};
struct Calls {
  llvm::SmallVector<CallFrame, 8> frames;
  std::string error;
};

// Relocation must preserve pointer identity as well as lifetime. Restrict it
// to memory uses (and NULL tests); follow real defined
// forwarding bodies, refusing unknown calls or pointer arithmetic/identity.
inline bool localMemoryUses(llvm::Value &pointer,
                            llvm::SmallPtrSetImpl<llvm::Value *> &active) {
  using namespace llvm;
  if (!active.insert(&pointer).second) return false;
  bool allowed = true;
  for (Use &operand : pointer.uses()) {
    auto *user = operand.getUser();
    if (isa<DbgInfoIntrinsic>(user)) continue;
    if (auto *load = dyn_cast<LoadInst>(user);
        load && load->getPointerOperand() == &pointer && load->getAlign().value() <= 8) continue;
    if (auto *store = dyn_cast<StoreInst>(user);
        store && store->getPointerOperand() == &pointer && store->getValueOperand() != &pointer &&
        store->getAlign().value() <= 8) continue;
    if (auto *compare = dyn_cast<ICmpInst>(user);
        compare && isa<ConstantPointerNull>(compare->getOperand(1 - operand.getOperandNo()))) continue;
    if (auto *cast = dyn_cast<BitCastInst>(user); cast && localMemoryUses(*cast, active)) continue;
    if (auto *address = dyn_cast<GetElementPtrInst>(user);
        address && address->hasAllZeroIndices() && localMemoryUses(*address, active)) continue;
    if (auto *call = dyn_cast<CallBase>(user); call && call->isArgOperand(&operand)) {
      auto *callee = call->getCalledFunction();
      unsigned index = call->getArgOperandNo(&operand);
      if (callee && sourceRetainedDefinition(*callee) &&
          call->getFunctionType() == callee->getFunctionType() &&
          call->getCallingConv() == callee->getCallingConv() &&
          index < callee->arg_size() &&
          callee->hasParamAttribute(index, Attribute::NoCapture) &&
          (!callee->getParamAlign(index) || callee->getParamAlign(index)->value() <= 8) &&
          localMemoryUses(*callee->getArg(index), active)) continue;
    }
    allowed = false; break;
  }
  active.erase(&pointer); return allowed;
}

// The original arguments remain SSA values. The parent cut saves them at
// their actual types, including pointer address spaces; no integer encoding
// is introduced. Child storage belongs exclusively to this source call site.
inline Calls lowerCalls(llvm::Function &parent, llvm::Argument &record,
                       const llvm::DenseMap<llvm::Function *, Child> &children) {
  using namespace llvm;
  Calls result;
  SmallVector<CallInst *, 8> calls;
  for (Instruction &inst : instructions(parent))
    if (auto *call = dyn_cast<CallBase>(&inst);
        call && children.count(dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts()))) {
      auto *source = cast<Function>(call->getCalledOperand()->stripPointerCasts());
      auto *ordinary = dyn_cast<CallInst>(call);
      if (!sourceRetainedDefinition(*source)) {
        result.error = "unbound_suspended_source_definition"; return result;
      }
      if (call->getFunctionType() != source->getFunctionType()) {
        result.error = "suspended_call_prototype_mismatch"; return result;
      }
      if (!ordinary || ordinary->isMustTailCall() || ordinary->hasOperandBundles()) {
        result.error = "unsupported_suspended_call";
        return result;
      }
      calls.push_back(ordinary);
    }
  for (CallInst *call : calls) {
    auto *source = call->getCalledFunction();
    Child child = children.lookup(source);
    SmallVector<Metadata *, 8> nonnullArguments;
    DominatorTree sourceDominance(parent);
    SmallPtrSet<const Argument *, 32> noInferredArguments;
    for (unsigned i = 0; i < call->arg_size(); ++i)
      if (call->getArgOperand(i)->getType()->isPointerTy() &&
          ebpfos::sourceNonnullAt(call->getArgOperand(i), *call, sourceDominance, noInferredArguments))
        nonnullArguments.push_back(ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(parent.getContext()), i)));
    unsigned site = result.frames.size();
    auto &context = parent.getContext();
    auto *initial = call->getParent();
    auto *after = initial->splitBasicBlock(call, "child.return");
    initial->getTerminator()->eraseFromParent();
    auto *poll = BasicBlock::Create(context, "child.poll", &parent, after);
    auto *pending = BasicBlock::Create(context, "child.pending", &parent, after);
    auto *check = BasicBlock::Create(context, "child.check", &parent, after);
    auto *failed = BasicBlock::Create(context, "child.failed", &parent, after);
    IRBuilder<> builder(initial);
    auto base = [&]() {
      // Patched after parent spills establish the final disjoint layout.
      // Cloned argument-relative addresses retain this compiler metadata.
      auto *address = cast<GetElementPtrInst>(builder.CreateConstGEP1_64(
          builder.getInt64Ty(), &record, 1048576 + site));
      address->setMetadata("ebpfos.returning.child", MDNode::get(context,
          ConstantAsMetadata::get(builder.getInt32(site))));
      return address;
    };
    builder.CreateStore(builder.getInt64(0), base());
    builder.CreateBr(poll);
    builder.SetInsertPoint(poll);
    SmallVector<Value *, 8> arguments;
    for (Use &argument : call->args()) arguments.push_back(argument.get());
    arguments.push_back(base());
    auto *status = builder.CreateCall(child.step, arguments);
    // Checked source facts survive the local's relocation into its live
    // private frame. L1 still checks the actual pointer at every emitted call.
    status->setMetadata("ebpfos.returning.nonnull-arguments", MDNode::get(context, nonnullArguments));
    SmallVector<Metadata *, 8> localArguments;
    for (unsigned i = 0; i < source->arg_size(); ++i) {
      SmallPtrSet<Value *, 16> active;
      if (isa<AllocaInst>(arguments[i]) && source->hasParamAttribute(i, Attribute::NoCapture) &&
          (!source->getParamAlign(i) || source->getParamAlign(i)->value() <= 8) &&
          localMemoryUses(*source->getArg(i), active))
        localArguments.push_back(ConstantAsMetadata::get(builder.getInt32(i)));
    }
    // Original no-capture parameters cannot retain a local past the logical
    // call. Its physical steps may retain it in their private child record;
    // lift the local into the parent's same live invocation before cutting.
    status->setMetadata("ebpfos.returning.local-arguments", MDNode::get(context, localArguments));
    builder.CreateCondBr(builder.CreateICmpEQ(status, builder.getInt64(0)), pending, check);
    builder.SetInsertPoint(pending); builder.CreateBr(poll);
    builder.SetInsertPoint(check);
    builder.CreateCondBr(builder.CreateICmpEQ(status, builder.getInt64(1)), after, failed);
    builder.SetInsertPoint(failed);
    auto *failure = builder.CreateRet(builder.getInt64(2));
    // This is a compiler protocol return, never an original source result.
    failure->setMetadata("ebpfos.returning.status", MDNode::get(context, {}));
    builder.SetInsertPoint(call);
    if (!call->getType()->isVoidTy()) {
      Value *answer = builder.CreateLoad(builder.getInt64Ty(),
          builder.CreateConstGEP1_64(builder.getInt64Ty(), base(), 1));
      call->replaceAllUsesWith(builder.CreateTruncOrBitCast(answer, call->getType()));
    }
    call->eraseFromParent();
    result.frames.push_back({source, child, poll, status});
  }
  return result;
}

inline void finishCalls(llvm::Function &parent, llvm::Argument &record,
                        Plan &plan, Calls &calls) {
  using namespace llvm;
  SmallVector<unsigned, 8> offsets;
  for (CallFrame &frame : calls.frames) {
    offsets.push_back(plan.slots);
    plan.slots += frame.child.plan.slots;
    plan.fields.append(frame.child.plan.fields.begin(), frame.child.plan.fields.end());
    frame.resumePhase = plan.resumePhases.lookup(frame.poll);
    if (!frame.resumePhase) report_fatal_error("missing suspended call phase");
    // Save the suspended-call phase before invoking the child, also on its
    // first entry. A failed child must not replay argument evaluation or
    // caller effects when the saved call is resumed.
    IRBuilder<> before(frame.invoke);
    before.CreateStore(before.getInt64(frame.resumePhase),
        before.CreateConstGEP1_64(before.getInt64Ty(), &record, 0));
  }
  for (Instruction &inst : instructions(parent))
    if (auto *tag = inst.getMetadata("ebpfos.returning.child")) {
      unsigned site = cast<ConstantInt>(cast<ConstantAsMetadata>(tag->getOperand(0))->getValue())->getZExtValue();
      auto *address = cast<GetElementPtrInst>(&inst);
      address->setOperand(1, ConstantInt::get(address->getOperand(1)->getType(), offsets[site]));
      address->setMetadata("ebpfos.returning.child", nullptr);
    }
}
} // namespace ebpfos::returning_steps
