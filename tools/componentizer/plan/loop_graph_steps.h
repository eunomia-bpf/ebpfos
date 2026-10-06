// SPDX-License-Identifier: GPL-2.0-only
#pragma once

// Natural-loop continuations. Each backedge spends the same per-entry budget;
// saved LLVM values and a header ordinal describe where native control resumes.
// Split the original CFG at backedges and resume the original headers.
namespace graph_steps {
struct Header {
  BasicBlock *block, *outside, *latch;
  unsigned back;
  SmallVector<PHINode *> phis;
  SmallVector<Value *> live;
  SmallPtrSet<Value *, 32> needed;
};

static bool readOnly(Value *value, SmallPtrSetImpl<Value *> &seen) {
  if (!seen.insert(value).second) return true;
  for (User *user : value->users()) {
    if (isa<DbgInfoIntrinsic>(user) || isa<CmpInst>(user)) continue;
    if (auto *load = dyn_cast<LoadInst>(user)) {
      if (load->getPointerOperand() != value) return false;
      if (!load->getType()->isPointerTy()) continue;
    } else if (!isa<GetElementPtrInst>(user) && !isa<PHINode>(user) &&
               !isa<SelectInst>(user) && !isa<BitCastInst>(user)) return false;
    if (!readOnly(cast<Value>(user), seen)) return false;
  }
  return true;
}

// TypeRecovery supplies the actual native BTF ID and offset. A readonly cast
// grants no write/trusted-pointer authority and does not acquire a reference.
static unsigned pointerType(Value *value) {
  auto *inst = dyn_cast<Instruction>(value);
  auto *record = inst ? inst->getMetadata("ebpfos.btf.pointee") : nullptr;
  if (!record || record->getNumOperands() != 2) return 0;
  auto *id = mdconst::dyn_extract<ConstantInt>(record->getOperand(0));
  auto *offset = mdconst::dyn_extract<ConstantInt>(record->getOperand(1));
  SmallPtrSet<Value *, 32> seen;
  if (!id || !offset || !offset->isZero() || !id->getValue().isIntN(32) ||
      !readOnly(value, seen)) return 0;
  return id->getZExtValue();
}

static bool pure(Instruction *inst) {
  return isa<CastInst>(inst) || isa<GetElementPtrInst>(inst) ||
         isa<BinaryOperator>(inst) || isa<CmpInst>(inst) || isa<SelectInst>(inst);
}

struct Capture {
  SmallVector<Value *> values;
  DenseMap<Value *, unsigned> slot;
  DenseMap<Value *, unsigned> pointerTypes;
  bool add(Value *value) {
    if (slot.contains(value)) return true;
    Type *type = value->getType();
    if (type->isPointerTy()) {
      if (type->getPointerAddressSpace() != 0) return false;
      unsigned id = pointerType(value);
      // Loaded pointers, not stack addresses or acquired resources.
      if (!id || (!isa<LoadInst>(value) && !isa<PHINode>(value))) return false;
      pointerTypes[value] = id;
    } else if (!type->isIntegerTy() || type->getIntegerBitWidth() > 64)
      return false;
    slot[value] = values.size() + 1; // slot zero is the continuation ordinal.
    values.push_back(value);
    return true;
  }
};

static bool collect(Value *value, BasicBlock *header, DominatorTree &dt,
                    Capture &capture, SmallPtrSetImpl<Value *> &seen) {
  if (isa<Argument>(value) || isa<Constant>(value)) return true;
  auto *inst = dyn_cast<Instruction>(value);
  if (!inst || !dt.dominates(inst, header)) return false;
  if (!seen.insert(value).second) return true;
  if (!pure(inst)) return capture.add(value);
  for (Value *operand : inst->operands())
    if (!collect(operand, header, dt, capture, seen)) return false;
  return true;
}

static Value *recover(Value *value, IRBuilder<> &builder,
                      ValueToValueMapTy &map) {
  if (isa<Argument>(value) || isa<Constant>(value)) return value;
  if (Value *ready = map.lookup(value)) return ready;
  auto *copy = cast<Instruction>(value)->clone();
  for (unsigned i = 0; i < copy->getNumOperands(); ++i)
    copy->setOperand(i, recover(copy->getOperand(i), builder, map));
  copy->setDebugLoc({});
  builder.Insert(copy, "step.recomputed");
  map[value] = copy;
  return copy;
}

static void describeCast(FunctionCallee cast) {
  auto *function = llvm::cast<Function>(cast.getCallee());
  if (function->getSubprogram()) return;
  function->setSection(".ksyms");
  DIBuilder debug(*function->getParent(), true);
  auto *file = debug.createFile("loop_graph_steps.h", ".");
  auto *ptr = debug.createPointerType(nullptr, 64);
  auto *id = debug.createBasicType("unsigned int", 32, dwarf::DW_ATE_unsigned);
  function->setSubprogram(debug.createFunction(file, function->getName(),
      function->getName(), file, 1,
      debug.createSubroutineType(debug.getOrCreateTypeArray({ptr, ptr, id})),
      1, DINode::FlagZero, DISubprogram::SPFlagZero));
  debug.finalize();
}

static bool checkpoint(Function &function, LoopInfo &loops,
                       DominatorTree &dt) {
  Type *result = function.getReturnType();
  if (loops.empty() || (!result->isVoidTy() &&
      (!result->isIntegerTy() || result->getIntegerBitWidth() > 64))) return false;
  // No borrowed stack storage, live reference/iterator or native scope may
  // cross the native entry boundary. Existing one-loop lowering is broader.
  for (Instruction &inst : instructions(function)) {
    if (isa<AllocaInst>(inst)) return false;
    if (auto *call = dyn_cast<CallBase>(&inst)) {
      if (isa<DbgInfoIntrinsic>(inst)) continue;
      if (auto *intrinsic = dyn_cast<IntrinsicInst>(&inst)) {
        if (intrinsic->getIntrinsicID() == Intrinsic::sideeffect) continue;
        if (!intrinsic->mayHaveSideEffects()) continue;
      }
      auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand());
      if (!assembly || !assembly->getAsmString().empty() ||
          !call->arg_empty() || !call->getType()->isVoidTy()) return false;
    }
  }
  SmallVector<Header, 2> headers;
  Capture capture;
  for (Loop *loop : loops.getLoopsInPreorder()) {
    Header plan{loop->getHeader(), nullptr, loop->getLoopLatch(), 0, {}, {}, {}};
    if (!plan.latch) return false;
    for (BasicBlock *pred : predecessors(plan.block))
      if (!loop->contains(pred)) {
        if (plan.outside) return false;
        plan.outside = pred;
      }
    auto *branch = dyn_cast<BranchInst>(plan.latch->getTerminator());
    if (!branch || !plan.outside) return false;
    if (branch->getSuccessor(0) != plan.block) plan.back = 1;
    if (plan.back >= branch->getNumSuccessors() ||
        branch->getSuccessor(plan.back) != plan.block) return false;
    for (PHINode &phi : plan.block->phis()) {
      if (phi.getNumIncomingValues() != 2 || !capture.add(&phi)) return false;
      plan.phis.push_back(&phi);
    }
    SmallPtrSet<BasicBlock *, 32> continuation;
    SmallVector<BasicBlock *> pending{plan.block};
    while (!pending.empty()) {
      BasicBlock *block = pending.pop_back_val();
      if (!continuation.insert(block).second) continue;
      for (BasicBlock *successor : successors(block)) pending.push_back(successor);
    }
    SmallPtrSet<Value *, 32> found, visited;
    for (BasicBlock *block : continuation) for (Instruction &inst : *block) {
      if (isa<DbgInfoIntrinsic>(inst)) continue;
      SmallVector<Value *> operands;
      if (auto *phi = dyn_cast<PHINode>(&inst)) {
        for (unsigned i = 0; i < phi->getNumIncomingValues(); ++i)
          if (continuation.contains(phi->getIncomingBlock(i)))
            operands.push_back(phi->getIncomingValue(i));
      } else for (Value *operand : inst.operands()) operands.push_back(operand);
      for (Value *operand : operands) {
        auto *external = dyn_cast<Instruction>(operand);
        if (!external || external->getParent() == plan.block ||
            !dt.dominates(external, plan.block) || !found.insert(operand).second)
          continue;
        if (!collect(operand, plan.block, dt, capture, visited)) return false;
        plan.live.push_back(operand);
      }
    }
    headers.push_back(std::move(plan));
  }
  for (Header &plan : headers) {
    std::function<void(Value *)> need = [&](Value *value) {
      if (isa<Argument>(value) || isa<Constant>(value) ||
          !plan.needed.insert(value).second || capture.slot.contains(value)) return;
      for (Value *operand : cast<Instruction>(value)->operands()) need(operand);
    };
    for (Value *value : plan.live) need(value);
  }
  // Natural loops cover all cycles only in a reducible CFG.
  SmallPtrSet<BasicBlock *, 32> visited, active;
  std::function<bool(BasicBlock *)> acyclic = [&](BasicBlock *block) {
    if (active.contains(block)) return false;
    if (!visited.insert(block).second) return true;
    active.insert(block);
    for (BasicBlock *next : successors(block)) {
      if (dt.dominates(next, block)) continue; // Every such edge must be split.
      if (!acyclic(next)) return false;
    }
    active.erase(block);
    return true;
  };
  if (!acyclic(&function.getEntryBlock())) return false;
  for (BasicBlock &block : function) for (BasicBlock *next : successors(&block))
    if (dt.dominates(next, &block) && !llvm::any_of(headers, [&](const Header &h) {
          return h.block == next && h.latch == &block;
        })) return false;

  Module &module = *function.getParent();
  LLVMContext &context = module.getContext();
  Type *i32 = Type::getInt32Ty(context), *i64 = Type::getInt64Ty(context);
  auto *ptr = PointerType::getUnqual(context);
  SmallVector<Type *> fields{i32};
  for (Value *value : capture.values)
    fields.push_back(value->getType()->isPointerTy() ? i64 : value->getType());
  auto *frameType = StructType::get(context, fields);
  unsigned bytes = module.getDataLayout().getTypeAllocSize(frameType);
  if (bytes > 64) return false;
  auto read = module.getOrInsertFunction("bpf_ebpfos_function_step_read",
      FunctionType::get(i32, {ptr, i32, ptr}, false));
  auto save = module.getOrInsertFunction("bpf_ebpfos_function_step_save",
      FunctionType::get(Type::getVoidTy(context), {ptr, i32, ptr}, false));
  describe(read, true); describe(save, false);
  FunctionCallee castPointer;
  if (!capture.pointerTypes.empty()) {
    castPointer = module.getOrInsertFunction("bpf_rdonly_cast",
        FunctionType::get(ptr, {ptr, i32}, false));
    describeCast(castPointer);
  }
  auto *oldEntry = &function.getEntryBlock();
  auto *entry = BasicBlock::Create(context, "step.entry", &function, oldEntry);
  auto *dispatch = BasicBlock::Create(context, "step.dispatch", &function);
  IRBuilder<> builder(entry);
  auto *frame = builder.CreateAlloca(frameType, nullptr, "step.state");
  // Full-width spills retain scalar ranges in the stock verifier. A u32
  // stack store becomes miscellaneous bytes, losing the induction proof.
  auto *counter = builder.CreateAlloca(i64, nullptr, "step.budget");
  builder.CreateStore(builder.getInt64(0), counter);
  builder.CreateMemSet(frame, builder.getInt8(0), bytes, Align(1));
  auto *aux = ConstantPointerNull::get(ptr);
  Value *ready = builder.CreateCall(read, {frame, builder.getInt32(bytes), aux});
  builder.CreateCondBr(builder.CreateICmpNE(ready, builder.getInt32(0)), dispatch, oldEntry);
  builder.SetInsertPoint(dispatch);
  Value *ordinal = builder.CreateLoad(i32, builder.CreateStructGEP(frameType, frame, 0));
  auto *select = builder.CreateSwitch(ordinal, oldEntry, headers.size());

  DenseMap<Value *, SmallVector<std::pair<BasicBlock *, Value *>>> available;
  for (unsigned ordinal = 0; ordinal < headers.size(); ++ordinal) {
    Header &plan = headers[ordinal];
    auto *resume = BasicBlock::Create(context, "step.resume", &function);
    auto *budget = BasicBlock::Create(context, "step.backedge", &function);
    auto *yield = BasicBlock::Create(context, "step.yield", &function);
    select->addCase(builder.getInt32(ordinal + 1), resume);
    builder.SetInsertPoint(resume);
    ValueToValueMapTy map;
    for (Value *value : capture.values) {
      if (!plan.needed.contains(value) && !llvm::is_contained(plan.phis, value)) continue;
      Value *loaded = builder.CreateLoad(fields[capture.slot[value]],
          builder.CreateStructGEP(frameType, frame, capture.slot[value]));
      if (unsigned id = capture.pointerTypes.lookup(value))
        loaded = builder.CreateCall(castPointer,
            {builder.CreateIntToPtr(loaded, ptr), builder.getInt32(id)});
      map[value] = loaded;
      if (!llvm::is_contained(plan.phis, value))
        available[value].emplace_back(resume, loaded);
    }
    for (Value *value : plan.live)
      if (!capture.slot.contains(value))
        available[value].emplace_back(resume, recover(value, builder, map));
    for (PHINode *phi : plan.phis) phi->addIncoming(map.lookup(phi), resume);
    builder.CreateBr(plan.block);
    // Snapshot values before redirecting the latch edge; source exits remain.
    SmallVector<Value *> next;
    for (PHINode *phi : plan.phis) {
      int index = phi->getBasicBlockIndex(plan.latch);
      next.push_back(phi->getIncomingValue(index));
      phi->setIncomingBlock(index, budget);
    }
    cast<BranchInst>(plan.latch->getTerminator())->setSuccessor(plan.back, budget);
    builder.SetInsertPoint(budget);
    Value *count = builder.CreateAdd(builder.CreateLoad(i64, counter), builder.getInt64(1));
    builder.CreateStore(count, counter);
    builder.CreateCondBr(builder.CreateICmpULT(count, builder.getInt64(64)), plan.block, yield);
    builder.SetInsertPoint(yield);
    builder.CreateStore(builder.getInt32(ordinal + 1), builder.CreateStructGEP(frameType, frame, 0));
    // Only values live at this header have defined snapshots at this yield.
    // Dependencies of recomputed expressions are among the captured values.
    for (unsigned i = 0; i < plan.phis.size(); ++i) {
      Value *value = next[i];
      if (value->getType()->isPointerTy()) value = builder.CreatePtrToInt(value, i64);
      builder.CreateStore(value, builder.CreateStructGEP(frameType, frame, capture.slot[plan.phis[i]]));
    }
    for (Value *value : capture.values)
      if (plan.needed.contains(value) && !llvm::is_contained(plan.phis, value)) {
        Value *current = value;
        if (current->getType()->isPointerTy()) current = builder.CreatePtrToInt(current, i64);
        builder.CreateStore(current, builder.CreateStructGEP(frameType, frame, capture.slot[value]));
      }
    builder.CreateCall(save, {frame, builder.getInt32(bytes), aux});
    if (result->isVoidTy()) builder.CreateRetVoid();
    else builder.CreateRet(Constant::getNullValue(result));
  }
  // Install all resume edges first. A value which dominated an inner loop
  // can now also arrive from its resume, or from an enclosing loop's resume.
  // Repair the complete CFG together, including PHI edges and yield stores.
  for (auto &[original, definitions] : available) {
    SmallVector<Use *> uses;
    for (Use &use : original->uses())
      if (auto *inst = dyn_cast<Instruction>(use.getUser()); inst && !isa<DbgInfoIntrinsic>(inst))
        uses.push_back(&use);
    SSAUpdater updater;
    updater.Initialize(original->getType(), "step.live");
    updater.AddAvailableValue(cast<Instruction>(original)->getParent(), original);
    for (auto [block, value] : definitions) updater.AddAvailableValue(block, value);
    for (Use *use : uses) updater.RewriteUseAfterInsertions(*use);
  }
  DominatorTree updated(function);
  PromoteMemToReg({counter}, updated);
  dropSourcePromises(function);
  // A pointer PHI can contain an argument's address. Saving its bits escapes
  // that address beyond this private step's return. A restored pointer also
  // no longer derives from the new invocation's argument for alias analysis.
  if (!capture.pointerTypes.empty())
    for (Argument &argument : function.args()) {
      argument.removeAttr(Attribute::NoCapture);
      argument.removeAttr(Attribute::NoAlias);
    }
  function.addFnAttr("ebpfos.resumable");
  errs() << "P_LOOP_GRAPH\t" << function.getName() << '\t' << headers.size()
         << '\t' << bytes << "\t64\n";
  return true;
}
} // namespace graph_steps
