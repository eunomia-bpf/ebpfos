// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Transforms/Utils/Local.h"
#include "image_nonnull_arguments.h"
#include "relative_pointer_cursors.h"
#include "prefix_local_storage.h"
#include <functional>

namespace ebpfos::returning_steps {
struct IntegerCodec {
  unsigned bits=0;
  llvm::APInt base=llvm::APInt(64,0);
  llvm::APInt maximum=llvm::APInt(64,0);
};
// A pending return is not a source return. The caller retains this private
// record, the original arguments, their lifetimes and the execution context.
struct Plan {
  unsigned loops = 0, cuts = 0, slots = 0;
  unsigned sourceChecks = 0;
  unsigned relativeCursors = 0;
  unsigned prefixLocals = 0;
  llvm::SmallVector<llvm::Type *, 32> fields;
  llvm::DenseMap<llvm::BasicBlock *, unsigned> resumePhases;
  std::string error;
  explicit operator bool() const { return error.empty() && cuts; }
};

// Returning steps have physical frames distinct from the logical source
// invocation. Neither a saved scalar nor the continuation record can stand in
// for a source return slot or stack frame. Refuse those dependencies before
// changing the CFG; observing an implementation frame is not source completion.
inline bool sourceFrameDependent(llvm::Function &function) {
  for (llvm::BasicBlock &block : function)
    for (llvm::Instruction &instruction : block)
      if (auto *call = llvm::dyn_cast<llvm::IntrinsicInst>(&instruction))
        switch (call->getIntrinsicID()) {
          case llvm::Intrinsic::returnaddress:
          case llvm::Intrinsic::frameaddress:
          case llvm::Intrinsic::addressofreturnaddress:
          case llvm::Intrinsic::stacksave:
          case llvm::Intrinsic::stackrestore:
            return true;
          default: break;
        }
  return false;
}

inline bool localCallUse(llvm::CallBase &call, llvm::Value &allocation) {
  using namespace llvm;
  auto *arguments = call.getMetadata("ebpfos.returning.local-arguments");
  if (!arguments) return false;
  bool found = false;
  for (unsigned i = 0; i < call.arg_size(); ++i) if (call.getArgOperand(i) == &allocation) {
    bool allowed = false;
    for (const MDOperand &operand : arguments->operands())
      allowed |= cast<ConstantInt>(cast<ConstantAsMetadata>(operand.get())->getValue())->equalsInt(i);
    if (!allowed) return false;
    found = true;
  }
  return found;
}

inline Plan cut(llvm::Function &function, llvm::Argument &record,
                unsigned reserved = 2, unsigned phaseSlot = 0,
                unsigned resultSlot = 1,
                const llvm::DenseMap<llvm::Value *,IntegerCodec> *integerCodecs=nullptr,
                const llvm::SmallPtrSetImpl<llvm::Value *> *readAddresses=nullptr) {
  using namespace llvm;
  Plan plan;
  auto refuse = [&](StringRef why) { plan.error = why.str(); return plan; };
  if (record.getParent() != &function || !record.getType()->isPointerTy() ||
      !function.getReturnType()->isIntegerTy(64) || reserved <= phaseSlot ||
      reserved <= resultSlot || phaseSlot == resultSlot)
    return refuse("unsupported_record_interface");
  if (sourceFrameDependent(function)) return refuse("source_frame_dependency");
  DominatorTree dominance(function);
  LoopInfo loops(dominance);
  auto sourceLoops = loops.getLoopsInPreorder();
  if (sourceLoops.empty()) return refuse("no_loop");
  SmallVector<std::pair<BasicBlock *, BasicBlock *>, 8> edges;
  SmallVector<BasicBlock *, 8> headers;
  DenseMap<BasicBlock *, SmallVector<Argument *, 4>> sourceChecks;
  for (Loop *loop : sourceLoops) {
    headers.push_back(loop->getHeader());
    for (Argument &argument : function.args())
      if (argument.getType()->isPointerTy() && &argument != &record &&
          ebpfos::image_nonnull_detail::sourceNonnullByBranch(
              &argument, *loop->getHeader()->getTerminator(), dominance))
        sourceChecks[loop->getHeader()].push_back(&argument);
    SmallVector<BasicBlock *, 4> latches;
    loop->getLoopLatches(latches);
    for (BasicBlock *latch : latches) edges.emplace_back(latch, loop->getHeader());
  }
  // Natural-loop latches must cover every cycle, including irreducible ones.
  SmallPtrSet<BasicBlock *, 32> visited, active;
  std::function<bool(BasicBlock *)> acyclic = [&](BasicBlock *block) {
    if (active.contains(block)) return false;
    if (!visited.insert(block).second) return true;
    active.insert(block);
    for (BasicBlock *next : successors(block)) {
      if (llvm::is_contained(edges, std::make_pair(block, next))) continue;
      if (!acyclic(next)) return false;
    }
    active.erase(block);
    return true;
  };
  if (!acyclic(&function.getEntryBlock())) return refuse("uncovered_cycle");
  SmallPtrSet<BasicBlock *, 32> resumed;
  SmallVector<BasicBlock *, 16> reachable(headers.begin(), headers.end());
  for (unsigned i = 0; i < reachable.size(); ++i) {
    BasicBlock *block = reachable[i];
    if (!resumed.insert(block).second) continue;
    for (BasicBlock *next : successors(block)) reachable.push_back(next);
  }
  SmallPtrSet<AllocaInst *, 8> prefixLocals;
  SmallVector<AllocaInst *, 8> prefixOrder;
  SmallPtrSet<IntrinsicInst *, 8> prefixLifetimes;
  auto carried = [](Type *type) {
    return type->isPointerTy() ||
           (type->isIntegerTy() && type->getIntegerBitWidth() <= 64);
  };
  for (BasicBlock &block : function) for (Instruction &inst : block) {
    if (block.isEHPad() || isa<InvokeInst>(inst) || isa<CallBrInst>(inst) ||
        isa<IndirectBrInst>(inst)) return refuse("exception_or_indirect_edge");
    if (auto *call = dyn_cast<CallInst>(&inst); call && call->isMustTailCall())
      return refuse("musttail");
    if (auto *allocation = dyn_cast<AllocaInst>(&inst)) {
      if (allocation->getAlign().value() > 8) return refuse("unsupported_local_alignment");
      if (stepLocalPacket(*allocation) || stepLocalScalar(*allocation)) {
        prefixLocals.insert(allocation);
        prefixOrder.push_back(allocation);
        continue;
      }
      auto *count = dyn_cast<ConstantInt>(allocation->getArraySize());
      if (!count || !count->isOne() || !carried(allocation->getAllocatedType()))
        return refuse("unsupported_local_storage");
      for (User *user : allocation->users()) {
        auto *load = dyn_cast<LoadInst>(user);
        auto *store = dyn_cast<StoreInst>(user);
        if ((load && load->getAlign().value() > 8) ||
            (store && store->getAlign().value() > 8)) return refuse("unsupported_local_alignment");
      }
      if (prefixLocal(*allocation, headers, resumed, dominance, prefixLifetimes)) {
        prefixLocals.insert(allocation);
        prefixOrder.push_back(allocation);
        continue;
      }
      for (User *user : allocation->users()) {
        auto *load = dyn_cast<LoadInst>(user);
        auto *store = dyn_cast<StoreInst>(user);
        if (isa<DbgInfoIntrinsic>(user)) continue;
        if (auto *intrinsic = dyn_cast<IntrinsicInst>(user);
            intrinsic && (intrinsic->getIntrinsicID() == Intrinsic::lifetime_start ||
                          intrinsic->getIntrinsicID() == Intrinsic::lifetime_end)) continue;
        if (store && store->getValueOperand() == allocation)
          return refuse("escaping_local_storage");
        if (auto *call = dyn_cast<CallBase>(user); call && localCallUse(*call, *allocation)) continue;
        if ((!load || load->getPointerOperand() != allocation) &&
            (!store || store->getPointerOperand() != allocation))
          return refuse("escaping_local_storage");
      }
    }
    if (!inst.getType()->isVoidTy() && !isa<AllocaInst>(inst)) {
      bool cross = isa<PHINode>(inst);
      for (User *user : inst.users()) if (auto *use = dyn_cast<Instruction>(user))
        if (!isa<DbgInfoIntrinsic>(use))
          cross |= use->getParent() != &block || isa<PHINode>(use);
      if (cross && !carried(inst.getType())) return refuse("unsupported_carried_type");
    }
  }
  SmallPtrSet<Value *, 16> cursorIntegerOrigins;
  plan.relativeCursors = normalizeRelativeCursors(function, sourceLoops, cursorIntegerOrigins);
  plan.prefixLocals = prefixLocals.size();
  // Nothing below can refuse. Keep edge stores before the pending return;
  // in particular, resuming a nested header must not replay outer effects.
  SmallVector<Instruction *, 32> debug;
  for (BasicBlock &block : function) for (Instruction &inst : block) {
    if (isa<DbgInfoIntrinsic>(inst)) debug.push_back(&inst);
    else if (auto *intrinsic = dyn_cast<IntrinsicInst>(&inst);
             intrinsic && (intrinsic->getIntrinsicID() == Intrinsic::lifetime_start ||
                           intrinsic->getIntrinsicID() == Intrinsic::lifetime_end) &&
             !prefixLifetimes.contains(intrinsic)) debug.push_back(&inst);
    else { inst.setDebugLoc({}); inst.setMetadata(LLVMContext::MD_loop, nullptr); }
  }
  for (Instruction *inst : debug) inst->eraseFromParent();
  // Rebuild pure argument-relative addresses at their uses. This retains the
  // typed base argument instead of storing it in an untyped scalar cell.
  SmallVector<Instruction *, 16> addresses;
  for (BasicBlock &block : function) for (Instruction &inst : block)
    if (inst.getType()->isPointerTy() && relativeAddress(&inst, &cursorIntegerOrigins)) addresses.push_back(&inst);
  std::function<Value *(Value *, Instruction *)> rebuild = [&](Value *value, Instruction *before) -> Value * {
    if (isa<Argument>(value) || isa<Constant>(value) || !value->getType()->isPointerTy()) return value;
    auto *copy = cast<Instruction>(value)->clone();
    for (unsigned i = 0; i < copy->getNumOperands(); ++i)
      if (copy->getOperand(i)->getType()->isPointerTy())
        copy->setOperand(i, rebuild(copy->getOperand(i), before));
    copy->insertBefore(before);
    return copy;
  };
  for (Instruction *address : addresses) {
    SmallVector<Use *, 16> uses;
    for (Use &use : address->uses()) uses.push_back(&use);
    for (Use *use : uses) {
      auto *consumer = cast<Instruction>(use->getUser());
      if (consumer->getParent() == address->getParent() && !isa<PHINode>(consumer)) continue;
      Instruction *before = consumer;
      if (auto *phi = dyn_cast<PHINode>(consumer))
        before = phi->getIncomingBlock(use->getOperandNo())->getTerminator();
      use->set(rebuild(address, before));
    }
  }
  BasicBlock *originalEntry = &function.getEntryBlock();
  Instruction *anchor = originalEntry->getTerminator();
  SmallVector<Instruction *, 64> values;
  SmallVector<PHINode *, 16> phis;
  SmallPtrSet<PHINode *, 16> localPhis;
  // Model every possible re-entry without emitting it yet. A value needs
  // persistent storage only if a resume can reach one of its uses without
  // executing its definition. PHI operands are used on predecessor edges;
  // an iteration's next value need not be saved twice before a header PHI.
  auto withResumeDominance = [&](auto analyze) {
    auto *root = BasicBlock::Create(function.getContext(), "step.analysis", &function,
                                   &function.getEntryBlock());
    IRBuilder<> entry(root);
    auto *dispatch = entry.CreateSwitch(entry.getInt64(0), originalEntry, headers.size());
    for (unsigned i = 0; i < headers.size(); ++i)
      dispatch->addCase(entry.getInt64(i + 1), headers[i]);
    DominatorTree resumedDominance(function);
    analyze(resumedDominance);
    root->eraseFromParent();
  };
  auto survivesCut = [&](Instruction &definition, DominatorTree &tree) {
    for (Use &operand : definition.uses()) {
      auto *use = dyn_cast<Instruction>(operand.getUser());
      if (use && isa<DbgInfoIntrinsic>(use)) continue;
      if (!use) return true;
      BasicBlock *block = use->getParent();
      if (auto *phi = dyn_cast<PHINode>(use))
        block = phi->getIncomingBlock(operand.getOperandNo());
      if (!tree.dominates(definition.getParent(), block)) return true;
    }
    return false;
  };
  auto prefixOnly = [&](Instruction &inst) {
    if (resumed.contains(inst.getParent())) return false;
    for (User *user : inst.users()) {
      if (isa<DbgInfoIntrinsic>(user)) continue;
      auto *use = dyn_cast<Instruction>(user);
      if (!use || resumed.contains(use->getParent())) return false;
    }
    return true;
  };
  // Non-header joins remain in SSA when they survive no cut. Their incoming
  // edges still supply the original values within each finite traversal.
  withResumeDominance([&](DominatorTree &tree) {
    for (BasicBlock &block : function) for (PHINode &phi : block.phis()) {
      bool local = !llvm::is_contained(headers, &block) && !survivesCut(phi, tree);
      if (local || prefixOnly(phi)) localPhis.insert(&phi);
      else phis.push_back(&phi);
    }
  });
  auto collect = [&](bool includePhiUses) {
    values.clear();
    withResumeDominance([&](DominatorTree &tree) {
      for (BasicBlock &block : function) for (Instruction &inst : block) {
        if (isa<PHINode>(inst) || inst.getType()->isVoidTy() || isa<AllocaInst>(inst)) continue;
        if (prefixOnly(inst)) continue;
        bool cross = false;
        for (Use &operand : inst.uses()) if (auto *use = dyn_cast<Instruction>(operand.getUser())) {
          auto *phi = dyn_cast<PHINode>(use);
          if (phi && localPhis.contains(phi) && phi->getIncomingBlock(operand.getOperandNo()) == &block) continue;
          cross |= use->getParent() != &block || (includePhiUses && phi);
        }
        if (cross && survivesCut(inst, tree)) values.push_back(&inst);
      }
    });
  };
  collect(true);
  DenseMap<AllocaInst *,IntegerCodec> spillCodecs;
  SmallPtrSet<AllocaInst *,32> addressSpills;
  auto spill=[&](Instruction *inst) {
    IntegerCodec codec;
    bool address=readAddresses && readAddresses->contains(inst);
    if(integerCodecs)codec=integerCodecs->lookup(inst);
    // Nested-header demotion can introduce another saved copy of a decoded
    // value. Its private storage uses the same exact encode/decode pair.
    if(!codec.bits)if(auto *load=dyn_cast<LoadInst>(inst))
      if(auto *allocation=dyn_cast<AllocaInst>(load->getPointerOperand()))
        codec=spillCodecs.lookup(allocation);
    if(auto *load=dyn_cast<LoadInst>(inst))
      if(auto *allocation=dyn_cast<AllocaInst>(load->getPointerOperand()))
        address|=addressSpills.contains(allocation);
    auto *allocation=DemoteRegToStack(*inst,false,anchor);
    if(codec.bits)spillCodecs[allocation]=codec;
    if(address)addressSpills.insert(allocation);
  };
  for (Instruction *inst : values) spill(inst);
  for (PHINode *phi : phis) {
    IntegerCodec codec;
    if (integerCodecs)codec=integerCodecs->lookup(phi);
    auto *allocation=DemotePHIToStack(phi, anchor);
    if (codec.bits)spillCodecs[allocation]=codec;
    if(readAddresses && readAddresses->contains(phi))addressSpills.insert(allocation);
  }
  collect(false); // Includes loads introduced when nested-header PHIs were demoted.
  for (Instruction *inst : values) spill(inst);
  // Demotion can split a critical latch edge. Cut after its PHI stores,
  // using the current CFG rather than the old predecessor's terminator.
  DominatorTree demotedDominance(function);
  LoopInfo demotedLoops(demotedDominance);
  headers.clear(); edges.clear();
  for (Loop *loop : demotedLoops.getLoopsInPreorder()) {
    headers.push_back(loop->getHeader());
    SmallVector<BasicBlock *, 4> latches;
    loop->getLoopLatches(latches);
    for (BasicBlock *latch : latches) edges.emplace_back(latch, loop->getHeader());
  }
  SmallVector<AllocaInst *, 64> spills;
  for (BasicBlock &block : function) for (Instruction &inst : block)
    if (auto *allocation = dyn_cast<AllocaInst>(&inst);
        allocation && !prefixLocals.contains(allocation)) spills.push_back(allocation);
  SmallVector<ReturnInst *, 8> sourceReturns;
  for (BasicBlock &block : function)
    if (auto *ret = dyn_cast<ReturnInst>(block.getTerminator());
        ret && !ret->getMetadata("ebpfos.returning.status")) sourceReturns.push_back(ret);
  auto &context = function.getContext();
  auto *entry = BasicBlock::Create(context, "step.record", &function, originalEntry);
  auto *dispatchBlock = BasicBlock::Create(context, "step.dispatch", &function, originalEntry);
  auto *invalid = BasicBlock::Create(context, "step.invalid", &function);
  IRBuilder<> bad(invalid); bad.CreateRet(bad.getInt64(2));
  IRBuilder<> guard(entry);
  guard.CreateCondBr(guard.CreateICmpEQ(&record,
      ConstantPointerNull::get(cast<PointerType>(record.getType()))), invalid, dispatchBlock);
  // Keep fixed stack objects at the physical entry. Prefix objects retain
  // their initial-path effects; a step-local packet retains its complete
  // initialization/call/lifetime span in its original block on every visit.
  for (AllocaInst *allocation : prefixOrder)
    allocation->moveBefore(entry->getTerminator());
  IRBuilder<> builder(dispatchBlock);
  plan.slots = reserved + spills.size();
  SmallVector<Value *, 64> fields;
  for (unsigned i = 0; i < plan.slots; ++i)
    fields.push_back(builder.CreateConstGEP1_64(builder.getInt64Ty(), &record, i));
  plan.fields.assign(reserved, builder.getInt64Ty());
  for (unsigned i = 0; i < spills.size(); ++i) {
    AllocaInst *allocation = spills[i];
    Type *type = allocation->getAllocatedType();
    bool address=addressSpills.contains(allocation);
    plan.fields.push_back(address ? builder.getInt64Ty() : type);
    // Preserve typed pointer values and their lifetime obligations. Only a
    // caller-proved loaded read-address representation uses a full-width bit
    // cell; its reconstruction must feed the existing checked readers.
    SmallVector<Instruction *, 16> uses;
    for (User *user : allocation->users()) uses.push_back(cast<Instruction>(user));
    for (Instruction *use : uses) {
      if (auto *load = dyn_cast<LoadInst>(use)) {
        if(address) {
          IRBuilder<> at(load);
          auto *bits=at.CreateLoad(at.getInt64Ty(),fields[reserved+i]);
          load->replaceAllUsesWith(at.CreateIntToPtr(bits,type));
          load->eraseFromParent();continue;
        }
        load->setOperand(0, fields[reserved + i]);
        if (auto codec=spillCodecs.lookup(allocation);codec.bits) {
          // Decode only compiler-private state. Every valid resume has the
          // source-proved value. Normalize spare physical codes into the
          // proved interval too: a rounded bit mask alone loses non-power-of-
          // two bounds. This is real arithmetic, not a verifier assumption.
          SmallVector<Use *,8> users;
          for (Use &operand:load->uses())users.push_back(&operand);
          IRBuilder<> at(load->getNextNode());
          Value *decoded=at.CreateZExt(at.CreateTrunc(load,at.getIntNTy(codec.bits)),type);
          if (!codec.maximum.isZero())
            decoded=at.CreateBinaryIntrinsic(Intrinsic::umin,decoded,
                ConstantInt::get(type,codec.maximum));
          decoded=at.CreateAdd(decoded,ConstantInt::get(type,codec.base));
          for (Use *operand:users)operand->set(decoded);
        }
      }
      else if (auto *call = dyn_cast<CallBase>(use)) {
        for (unsigned argument = 0; argument < call->arg_size(); ++argument)
          if (call->getArgOperand(argument) == allocation)
            call->setArgOperand(argument, fields[reserved + i]);
      }
      else {
        auto *store=cast<StoreInst>(use);store->setOperand(1, fields[reserved + i]);
        if(address) {
          IRBuilder<> at(store);
          store->setOperand(0,at.CreatePtrToInt(store->getValueOperand(),at.getInt64Ty()));
        }
        if (auto codec=spillCodecs.lookup(allocation);codec.bits) {
          IRBuilder<> at(store);
          Value *encoded=at.CreateSub(store->getValueOperand(),ConstantInt::get(type,codec.base));
          encoded=at.CreateZExt(at.CreateTrunc(encoded,at.getIntNTy(codec.bits)),type);
          store->setOperand(0,encoded);
        }
      }
    }
    allocation->eraseFromParent();
  }
  auto *complete = BasicBlock::Create(context, "step.complete", &function);
  IRBuilder<> done(complete); done.CreateRet(done.getInt64(1));
  auto *phase = builder.CreateLoad(builder.getInt64Ty(), fields[phaseSlot]);
  auto *dispatch = builder.CreateSwitch(phase, invalid, headers.size() + 2);
  dispatch->addCase(builder.getInt64(0), originalEntry);
  dispatch->addCase(builder.getInt64(headers.size() + 1), complete);
  for (unsigned i = 0; i < headers.size(); ++i) {
    plan.resumePhases[headers[i]] = i + 1;
    BasicBlock *resume = headers[i];
    auto found = sourceChecks.find(headers[i]);
    if (found != sourceChecks.end()) {
      // Only re-entry bypasses the original dominating NULL check. Frozen
      // arguments of a valid saved call still satisfy it. Keep phase zero's
      // original effects and NULL exit, and completed-call idempotence.
      resume = BasicBlock::Create(context, "step.source.check", &function);
      IRBuilder<> check(resume);
      Value *null = check.getFalse();
      for (Argument *argument : found->second) {
        null = check.CreateOr(null, check.CreateICmpEQ(argument,
            ConstantPointerNull::get(cast<PointerType>(argument->getType()))));
        ++plan.sourceChecks;
      }
      check.CreateCondBr(null, invalid, headers[i]);
    }
    dispatch->addCase(builder.getInt64(i + 1), resume);
  }
  for (auto [latch, header] : edges) {
    auto *pending = BasicBlock::Create(context, "step.pending", &function);
    IRBuilder<> at(pending);
    unsigned ordinal = llvm::find(headers, header) - headers.begin() + 1;
    at.CreateStore(at.getInt64(ordinal), fields[phaseSlot]);
    at.CreateRet(at.getInt64(0));
    auto *term = latch->getTerminator();
    for (unsigned i = 0; i < term->getNumSuccessors(); ++i)
      if (term->getSuccessor(i) == header) term->setSuccessor(i, pending);
  }
  for (ReturnInst *ret : sourceReturns) {
      IRBuilder<> at(ret);
      at.CreateStore(ret->getReturnValue(), fields[resultSlot]);
      at.CreateStore(at.getInt64(headers.size() + 1), fields[phaseSlot]);
      ret->setOperand(0, at.getInt64(1));
  }
  function.setSubprogram(nullptr);
  function.setMetadata("ebpfos.source.value-abi", nullptr);
  function.removeFnAttr("ebpfos.scalar-tail");
  for (auto attr : {Attribute::Memory, Attribute::NoSync, Attribute::NoFree,
                    Attribute::NoReturn, Attribute::WillReturn, Attribute::MustProgress})
    function.removeFnAttr(attr);
  record.removeAttr(Attribute::ReadOnly); record.removeAttr(Attribute::ReadNone);
  record.removeAttr(Attribute::NoCapture);
  function.addFnAttr(Attribute::NoInline);
  DominatorTree finalDominance(function);
  LoopInfo remaining(finalDominance);
  if (!remaining.empty()) report_fatal_error("returning step retained a source cycle");
  plan.loops = headers.size(); plan.cuts = edges.size();
  return plan;
}
} // namespace ebpfos::returning_steps
