// SPDX-License-Identifier: GPL-2.0-only
// Checkpoint scalar retry loops; the L1 entry owns dispatch and the call lease.
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/SSAUpdater.h"
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
#include <cstdlib>
#include <optional>
#include <functional>
#include "loop_iterators.h"

using namespace llvm;

namespace {
bool scalarState(Type *type) {
  if (type->isIntegerTy()) return type->getIntegerBitWidth() <= 64;
  if (auto *structure = dyn_cast<StructType>(type)) {
    if (structure->isOpaque()) return false;
    for (Type *field : structure->elements())
      if (!scalarState(field)) return false;
    return true;
  }
  return false;
}

void describe(FunctionCallee callee, bool returnsInt) {
  auto *function = cast<Function>(callee.getCallee());
  if (function->getSubprogram()) return;
  function->setSection(".ksyms");
  DIBuilder debug(*function->getParent(), true);
  auto *units = function->getParent()->getNamedMetadata("llvm.dbg.cu");
  auto *unit = units && units->getNumOperands() ?
      dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
  auto *file = unit ? unit->getFile() : debug.createFile("loop_steps.c", ".");
  auto *word = debug.createBasicType("unsigned int", 32, dwarf::DW_ATE_unsigned);
  auto *pointer = debug.createPointerType(nullptr, 64);
  auto *aux = debug.createStructType(file, "bpf_prog_aux", file, 0, 0, 0,
      DINode::FlagZero, nullptr, debug.getOrCreateArray({}));
  auto *result = debug.createBasicType("int", 32, dwarf::DW_ATE_signed);
  SmallVector<Metadata *> types{returnsInt ? result : nullptr, pointer, word,
                                debug.createPointerType(aux, 64)};
  function->setSubprogram(debug.createFunction(file, function->getName(),
      function->getName(), file, 1,
      debug.createSubroutineType(debug.getOrCreateTypeArray(types)), 1,
      DINode::FlagZero, DISubprogram::SPFlagZero));
  debug.finalize();
}

// Resume pointers are recomputed from the current call's typed arguments.
// Scalar snapshots retain pre-loop reads/results; their effects run once.
bool canRecompute(Value *value, Loop &loop,
                  SmallPtrSetImpl<Value *> &seen) {
  if (isa<Argument>(value) || isa<Constant>(value)) return true;
  auto *inst = dyn_cast<Instruction>(value);
  if (!inst || loop.contains(inst->getParent())) return false;
  if (!seen.insert(value).second) return true;
  if (!isa<CastInst>(inst) && !isa<GetElementPtrInst>(inst) &&
      !isa<BinaryOperator>(inst) && !isa<CmpInst>(inst) &&
      !isa<SelectInst>(inst)) return false;
  for (Value *operand : inst->operands())
    if (!canRecompute(operand, loop, seen)) return false;
  return true;
}

std::optional<APInt> pointerStride(PHINode &phi, Loop &loop) {
  const DataLayout &layout = phi.getModule()->getDataLayout();
  unsigned bits = layout.getIndexTypeSizeInBits(phi.getType());
  if (bits > 64) return std::nullopt;
  APInt stride(bits, 0);
  Value *next = phi.getIncomingValueForBlock(loop.getLoopLatch());
  while (next != &phi) {
    auto *gep = dyn_cast<GetElementPtrInst>(next);
    APInt part(bits, 0);
    if (!gep || !gep->accumulateConstantOffset(layout, part))
      return std::nullopt;
    stride += part;
    next = gep->getPointerOperand();
  }
  return stride;
}

Value *recompute(Value *value, IRBuilder<> &builder, ValueToValueMapTy &map) {
  if (isa<Argument>(value) || isa<Constant>(value)) return value;
  if (Value *mapped = map.lookup(value)) return mapped;
  auto *copy = cast<Instruction>(value)->clone();
  for (unsigned i = 0; i < copy->getNumOperands(); ++i)
    copy->setOperand(i, recompute(copy->getOperand(i), builder, map));
  copy->setDebugLoc({});
  builder.Insert(copy, "step.invariant");
  map[value] = copy;
  return copy;
}

void dropSourcePromises(Function &function) {
  for (auto attribute : {Attribute::NoReturn, Attribute::WillReturn,
                         Attribute::MustProgress, Attribute::Memory,
                         Attribute::NoSync})
    function.removeFnAttr(attribute);
}

bool typedEntryFor(Function &entry, Function &source) {
  // This metadata is emitted by ebpfos-route-entry. A section name alone
  // does not turn an ordinary caller into an L1 re-entry boundary.
  MDNode *record = entry.getMetadata("ebpfos.route.entry");
  bool context = false;
  if (!record) {
    record = entry.getMetadata("ebpfos.route.context.entry");
    context = true;
  }
  if (!record || record->getNumOperands() < 3) return false;
  auto *version = mdconst::dyn_extract<ConstantInt>(record->getOperand(0));
  auto *name = dyn_cast_or_null<MDString>(record->getOperand(1));
  auto *root = dyn_cast_or_null<MDString>(record->getOperand(2));
  return version && version->equalsInt(1) && name && root &&
         name->getString() == entry.getName() &&
         root->getString() == source.getName() &&
         (context ? entry.getCallingConv() == CallingConv::C &&
                    entry.arg_size() == 1 &&
                    entry.getArg(0)->getType()->isPointerTy() &&
                    entry.getReturnType()->isIntegerTy(32) :
                    entry.getFunctionType() == source.getFunctionType());
}

bool admissionCaller(CallInst &call, Function &entry, Function &source) {
  Function &wrapper = *call.getFunction();
  MDNode *record = wrapper.getMetadata("ebpfos.route.admission");
  if (!typedEntryFor(entry, source) || !record ||
      record->getNumOperands() != 9 || call.getCalledFunction() != &entry ||
      !call.use_empty() || wrapper.size() != 1 || wrapper.arg_size() != 1 ||
      !wrapper.getArg(0)->getType()->isPointerTy() ||
      !wrapper.getReturnType()->isIntegerTy(32) ||
      !wrapper.getSection().starts_with("fentry/") ||
      any_of(wrapper.users(), [](User *user) { return isa<CallBase>(user); }))
    return false;
  auto *name = dyn_cast_or_null<MDString>(record->getOperand(1));
  auto *root = dyn_cast_or_null<MDString>(record->getOperand(8));
  if (!name || !root || name->getString() != entry.getName() ||
      root->getString() != source.getName()) return false;
  // The published root only decodes the unchanged tracing context and
  // discards the typed return. Repeating a store, a volatile read or any
  // completion effect here would require its own continuation state.
  bool called = false;
  for (Instruction &inst : wrapper.getEntryBlock()) {
    if (isa<DbgInfoIntrinsic>(inst)) continue;
    if (&inst == &call) { called = true; continue; }
    if (auto *ret = dyn_cast<ReturnInst>(&inst)) {
      auto *value = dyn_cast_or_null<ConstantInt>(ret->getReturnValue());
      if (!called || !value || !value->isZero()) return false;
      continue;
    }
    if (called) return false;
    if (auto *load = dyn_cast<LoadInst>(&inst)) {
      if (load->isVolatile() || load->isAtomic()) return false;
      Value *address = load->getPointerOperand()->stripPointerCasts();
      while (auto *gep = dyn_cast<GetElementPtrInst>(address)) {
        if (!gep->hasAllConstantIndices()) return false;
        address = gep->getPointerOperand()->stripPointerCasts();
      }
      if (address != wrapper.getArg(0)) return false;
    } else if (!isa<GetElementPtrInst>(inst) && !isa<CastInst>(inst) &&
               !isa<InsertValueInst>(inst)) return false;
  }
  return called;
}

void markAdmissionWrappers(Function &entry) {
  for (User *user : entry.users())
    if (auto *call = dyn_cast<CallInst>(user)) {
      Function &wrapper = *call->getFunction();
      dropSourcePromises(wrapper);
      wrapper.addFnAttr("ebpfos.resumable");
    }
}

bool checkpoint(Function &function, Loop &loop, DominatorTree &dominators) {
  // Resume at the one loop header. Each completed traversal retains its
  // source exits; only the unique backedge can yield.
  Type *resultType = function.getReturnType();
  if (!resultType->isVoidTy() &&
      (!resultType->isIntegerTy() || resultType->getIntegerBitWidth() > 64))
    return false;
  BasicBlock *header = loop.getHeader();
  BasicBlock *latch = loop.getLoopLatch();
  if (!latch) return false;
  BasicBlock *outside = nullptr;
  for (BasicBlock *pred : predecessors(header))
    if (!loop.contains(pred)) {
      if (outside) return false;
      outside = pred;
    }
  auto *branch = dyn_cast<BranchInst>(latch->getTerminator());
  if (!outside || !branch) return false;
  unsigned back = branch->getSuccessor(0) == header ? 0 : 1;
  if (back >= branch->getNumSuccessors()) return false;
  if (branch->getSuccessor(back) != header) return false;

  SmallVector<PHINode *> state;
  SmallVector<Type *> fields;
  struct PointerState { unsigned state; Value *base; APInt stride; };
  SmallVector<PointerState> pointers;
  struct Field { unsigned state; SmallVector<unsigned> path; };
  SmallVector<Field> saved;
  for (PHINode &phi : header->phis()) {
    if (phi.getNumIncomingValues() != 2) return false;
    state.push_back(&phi);
    if (phi.getType()->isPointerTy()) {
      auto stride = pointerStride(phi, loop);
      Value *base = phi.getIncomingValueForBlock(outside);
      SmallPtrSet<Value *, 16> seen;
      if (!stride || !canRecompute(base, loop, seen)) return false;
      pointers.push_back({unsigned(state.size() - 1), base, *stride});
      fields.push_back(IntegerType::get(function.getContext(), stride->getBitWidth()));
      saved.push_back({unsigned(state.size() - 1), {}});
      continue;
    }
    if (!scalarState(phi.getType())) return false;
    // cmpxchg loop PHIs often carry {old_value, success}, but only old_value
    // is live on the next iteration. Save the fields actually read.
    if (phi.getType()->isStructTy()) {
      SmallVector<SmallVector<unsigned>> paths;
      for (User *user : phi.users()) {
        auto *extract = dyn_cast<ExtractValueInst>(user);
        if (!extract || !extract->getType()->isIntegerTy()) return false;
        SmallVector<unsigned> path(extract->getIndices());
        if (!llvm::is_contained(paths, path)) {
          paths.push_back(path);
          fields.push_back(extract->getType());
          saved.push_back({unsigned(state.size() - 1), path});
        }
      }
      if (paths.empty()) return false;
    } else {
      fields.push_back(phi.getType());
      saved.push_back({unsigned(state.size() - 1), {}});
    }
  }
  SmallVector<Value *> invariants;
  DenseMap<Value *, unsigned> snapshots;
  SmallPtrSet<Value *, 16> found;
  for (const auto &pointer : pointers)
    if (isa<Instruction>(pointer.base) && found.insert(pointer.base).second)
      invariants.push_back(pointer.base);
  SmallPtrSet<BasicBlock *, 32> continuation;
  SmallVector<BasicBlock *> pending{header};
  while (!pending.empty()) {
    BasicBlock *block = pending.pop_back_val();
    if (!continuation.insert(block).second) continue;
    for (BasicBlock *successor : successors(block)) pending.push_back(successor);
  }
  for (BasicBlock *block : continuation) for (Instruction &inst : *block) {
    if (isa<DbgInfoIntrinsic>(inst)) continue;
    if (auto *call = dyn_cast<CallBase>(&inst))
      if (auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand()))
        if (!assembly->getAsmString().empty() || !call->arg_empty() ||
            !call->getType()->isVoidTy()) return false;
        // Empty compiler barriers stay in IR; U/P must lift instructions.
    SmallVector<Value *> operands;
    if (auto *phi = dyn_cast<PHINode>(&inst)) {
      for (unsigned i = 0; i < phi->getNumIncomingValues(); ++i)
        if (continuation.contains(phi->getIncomingBlock(i)))
          operands.push_back(phi->getIncomingValue(i));
    } else
      for (Value *operand : inst.operands()) operands.push_back(operand);
    for (Value *operand : operands) {
      auto *external = dyn_cast<Instruction>(operand);
      if (!external || !dominators.dominates(external, header)) continue;
      if (loop.contains(external->getParent())) continue;
      if (!found.insert(operand).second) continue;
      SmallPtrSet<Value *, 16> seen;
      if (!canRecompute(operand, loop, seen)) {
        // Preserve the value, not another execution of a volatile load or
        // call. Pointer snapshots need typed L1 storage, not byte checkpoints.
        if (!operand->getType()->isIntegerTy() ||
            operand->getType()->getIntegerBitWidth() > 64) return false;
        snapshots[operand] = fields.size();
        fields.push_back(operand->getType());
      }
      invariants.push_back(operand);
    }
  }

  Module &module = *function.getParent();
  LLVMContext &context = module.getContext();
  // A memory-only loop without snapshots still needs a resume marker.
  if (fields.empty()) fields.push_back(Type::getInt8Ty(context));
  auto *frameType = StructType::get(context, fields);
  uint64_t bytes = module.getDataLayout().getTypeAllocSize(frameType);
  if (bytes > 64) return false;
  for (const auto &pointer : pointers) {
    PHINode *old = state[pointer.state];
    auto *offset = PHINode::Create(IntegerType::get(context, pointer.stride.getBitWidth()),
                                  2, "step.offset", old);
    offset->addIncoming(ConstantInt::get(offset->getType(), 0), outside);
    IRBuilder<> advance(latch->getTerminator());
    offset->addIncoming(advance.CreateAdd(offset, ConstantInt::get(context, pointer.stride)), latch);
    IRBuilder<> position(&*header->getFirstInsertionPt());
    // Preserve the base's pointer type/provenance. The checkpoint contains
    // only a byte offset, never pointer bits or a reloaded borrowed pointer.
    Value *rebased = position.CreateGEP(Type::getInt8Ty(context), pointer.base, offset);
    rebased->takeName(old);
    old->replaceAllUsesWith(rebased);
    old->eraseFromParent();
    state[pointer.state] = offset;
    errs() << "P_LOOP_POINTER\t" << function.getName() << '\t'
           << pointer.stride.getSExtValue() << '\n';
  }
  auto *pointer = PointerType::getUnqual(context);
  auto *i32 = Type::getInt32Ty(context);
  auto read = module.getOrInsertFunction("bpf_ebpfos_function_step_read",
      FunctionType::get(i32, {pointer, i32, pointer}, false));
  auto save = module.getOrInsertFunction("bpf_ebpfos_function_step_save",
      FunctionType::get(Type::getVoidTy(context), {pointer, i32, pointer}, false));
  describe(read, true);
  describe(save, false);

  BasicBlock *oldEntry = &function.getEntryBlock();
  SmallVector<AllocaInst *> staticStorage;
  for (Instruction &inst : *oldEntry)
    if (auto *alloca = dyn_cast<AllocaInst>(&inst); alloca && alloca->isStaticAlloca())
      staticStorage.push_back(alloca);
  BasicBlock *entry = BasicBlock::Create(context, "step.entry", &function,
                                         oldEntry);
  // Prelude-only storage remains local to one entry. Keep fixed allocas in
  // the actual entry block so inlining does not manufacture stacksave/VLAs.
  // The continuation analysis above still excludes live borrowed storage;
  // source initializers and effects remain on the first-entry path.
  for (AllocaInst *alloca : staticStorage)
    alloca->moveBefore(*entry, entry->end());
  BasicBlock *resume = BasicBlock::Create(context, "step.resume", &function);
  BasicBlock *budget = BasicBlock::Create(context, "step.budget", &function);
  BasicBlock *yield = BasicBlock::Create(context, "step.yield", &function);
  IRBuilder<> builder(entry);
  AllocaInst *frame = builder.CreateAlloca(frameType, nullptr, "step.state");
  // Initialize padding too: the save kfunc reads the complete byte frame.
  builder.CreateMemSet(frame, builder.getInt8(0), bytes, Align(1));
  auto *aux = ConstantPointerNull::get(pointer);
  // The stock verifier replaces the bpf_prog_aux argument with the caller's
  // identity; a BPF program cannot select another invocation's checkpoint.
  Value *ready = builder.CreateCall(read, {frame, builder.getInt32(bytes), aux});
  builder.CreateCondBr(builder.CreateICmpNE(ready, builder.getInt32(0)),
                       resume, oldEntry);

  builder.SetInsertPoint(resume);
  ValueToValueMapTy map;
  SmallVector<std::pair<Value *, Value *>> recovered;
  for (Value *value : invariants) {
    auto slot = snapshots.find(value);
    recovered.emplace_back(value, slot == snapshots.end() ?
        recompute(value, builder, map) :
        builder.CreateLoad(value->getType(),
            builder.CreateStructGEP(frameType, frame, slot->second)));
  }
  SmallVector<Value *> restored;
  for (PHINode *phi : state) restored.push_back(PoisonValue::get(phi->getType()));
  for (unsigned i = 0; i < saved.size(); ++i) {
    Value *slot = builder.CreateStructGEP(frameType, frame, i);
    Value *value = builder.CreateLoad(fields[i], slot);
    unsigned index = saved[i].state;
    restored[index] = saved[i].path.empty() ? value :
        builder.CreateInsertValue(restored[index], value, saved[i].path);
  }
  for (unsigned i = 0; i < state.size(); ++i)
    state[i]->addIncoming(restored[i], resume);
  builder.CreateBr(header);

  // The merge retains the original pre-loop value on the first entry, and
  // the restored/reconstructed value on resume. Backedges keep that invariant.
  SmallVector<std::pair<unsigned, Value *>> snapshotValues;
  for (auto [original, value] : recovered) {
    SmallVector<Use *> uses;
    for (Use &use : original->uses()) {
      auto *inst = dyn_cast<Instruction>(use.getUser());
      if (inst && continuation.contains(inst->getParent()) &&
          !isa<DbgInfoIntrinsic>(inst)) uses.push_back(&use);
    }
    auto *phi = PHINode::Create(original->getType(), 3, "step.typed",
                               &*header->getFirstInsertionPt());
    phi->addIncoming(original, outside);
    phi->addIncoming(value, resume);
    phi->addIncoming(phi, budget);
    auto slot = snapshots.find(original);
    if (slot != snapshots.end()) snapshotValues.emplace_back(slot->second, phi);
    // Exit blocks can also have predecessors that bypass the loop. Preserve
    // their first-entry value, rather than using a non-dominating header PHI.
    SSAUpdater updater;
    updater.Initialize(original->getType(), "step.exit");
    updater.AddAvailableValue(cast<Instruction>(original)->getParent(), original);
    updater.AddAvailableValue(header, phi);
    for (Use *use : uses) updater.RewriteUseAfterInsertions(*use);
  }
  auto *counter = PHINode::Create(i32, 3, "step.iteration",
                                 &*header->getFirstInsertionPt());
  counter->addIncoming(ConstantInt::get(i32, 0), outside);
  counter->addIncoming(ConstantInt::get(i32, 0), resume);
  branch->setSuccessor(back, budget);
  SmallVector<Value *> next;
  for (PHINode *phi : state) {
    int index = phi->getBasicBlockIndex(latch);
    next.push_back(phi->getIncomingValue(index));
    phi->setIncomingBlock(index, budget);
  }
  builder.SetInsertPoint(budget);
  Value *count = builder.CreateAdd(counter, builder.getInt32(1));
  counter->addIncoming(count, budget);
  builder.CreateCondBr(builder.CreateICmpULT(count, builder.getInt32(64)),
                       header, yield);
  builder.SetInsertPoint(yield);
  for (unsigned i = 0; i < saved.size(); ++i) {
    Value *value = next[saved[i].state];
    if (!saved[i].path.empty())
      value = builder.CreateExtractValue(value, saved[i].path);
    builder.CreateStore(value, builder.CreateStructGEP(frameType, frame, i));
  }
  for (auto [slot, value] : snapshotValues)
    builder.CreateStore(value, builder.CreateStructGEP(frameType, frame, slot));
  builder.CreateCall(save, {frame, builder.getInt32(bytes), aux});
  if (resultType->isVoidTy()) builder.CreateRetVoid();
  else builder.CreateRet(Constant::getNullValue(resultType));
  // Checkpoint calls affect memory and may return even for a source that
  // never terminates. Drop source-only progress/effect promises.
  dropSourcePromises(function);
  function.addFnAttr("ebpfos.resumable");
  errs() << "P_LOOP_STEP\t" << function.getName() << '\t' << bytes << "\t64\n";
  return true;
}

#include "loop_graph_steps.h"

void guardEntryReturn(Function &function, CallInst &call) {
  // The continuation flag is private to this linked root/entry pair. It is
  // never a native ABI argument, and no yielded source result is published.
  Module &module = *function.getParent();
  LLVMContext &context = module.getContext();
  SmallVector<Type *> parameters;
  for (Argument &arg : function.args()) parameters.push_back(arg.getType());
  parameters.push_back(PointerType::getUnqual(module.getContext()));
  auto *stepped = Function::Create(FunctionType::get(function.getReturnType(),
      parameters, false), GlobalValue::InternalLinkage,
      function.getName() + ".step", module);
  stepped->copyAttributesFrom(&function);
  stepped->setLinkage(GlobalValue::InternalLinkage);
  ValueToValueMapTy map;
  auto argument = stepped->arg_begin();
  for (Argument &arg : function.args()) map[&arg] = &*argument++;
  Argument *flag = &*argument;
  flag->setName("step.pending");
  SmallVector<ReturnInst *> returns;
  CloneFunctionInto(stepped, &function, map,
                    CloneFunctionChangeType::LocalChangesOnly, returns);
  if (auto *old = stepped->getSubprogram(); old && old->getType()) {
    // The clone has a different, private ABI. Keeping the source's global
    // debug signature makes BTF describe a one-argument native function
    // even though this implementation also receives a continuation pointer.
    // Preserve the source graph, locals and locations, but describe the
    // actual implementation's signature and internal linkage.
    auto signature = old->getType()->getTypeArray();
    if (signature.size() == function.arg_size() + 1) {
      DIBuilder debug(module, true);
      SmallVector<Metadata *> types(signature.begin(), signature.end());
      auto *boolean = debug.createBasicType("bool", 8, dwarf::DW_ATE_boolean);
      auto *pendingType = debug.createPointerType(boolean,
          module.getDataLayout().getPointerSizeInBits());
      types.push_back(pendingType);
      auto flags = static_cast<DISubprogram::DISPFlags>(
          old->getSPFlags() | DISubprogram::SPFlagLocalToUnit);
      auto *scope = DISubprogram::getDistinct(context, old->getScope(),
          stepped->getName(), stepped->getName(), old->getFile(), old->getLine(),
          debug.createSubroutineType(debug.getOrCreateTypeArray(types),
              old->getType()->getFlags(), old->getType()->getCC()),
          old->getScopeLine(), old->getContainingType(), old->getVirtualIndex(),
          old->getThisAdjustment(), old->getFlags(), flags, old->getUnit(),
          old->getTemplateParams(), old->getDeclaration(), nullptr,
          old->getThrownTypes(), old->getAnnotations(), old->getTargetFuncName());
      ValueToValueMapTy metadata;
      metadata.MD()[old] = TrackingMDRef(scope);
      if (auto *source = function.getSubprogram())
        metadata.MD()[source] = TrackingMDRef(scope);
      if (auto *units = module.getNamedMetadata("llvm.dbg.cu"))
        for (auto *unit : units->operands())
          metadata.MD()[unit] = TrackingMDRef(unit);
      for (auto &argument : stepped->args()) metadata[&argument] = &argument;
      for (auto &block : *stepped) {
        metadata[&block] = &block;
        for (auto &instruction : block) metadata[&instruction] = &instruction;
      }
      stepped->setSubprogram(scope);
      metadata.MD()[scope] = TrackingMDRef(scope);
      // Recovered native records can themselves be scoped to the source
      // subprogram. Remap the signature through the same graph as its
      // parameter variables, so their type nodes remain identical.
      scope->replaceType(cast<DISubroutineType>(MapMetadata(scope->getType(),
          metadata, RF_IgnoreMissingLocals)));
      for (auto &instruction : instructions(*stepped))
        RemapInstruction(&instruction, metadata, RF_IgnoreMissingLocals);
      SmallVector<Metadata *> retained;
      for (auto *node : old->getRetainedNodes())
        retained.push_back(MapMetadata(node, metadata, RF_IgnoreMissingLocals));
      auto *variable = debug.createParameterVariable(scope, "step_pending",
          stepped->arg_size(), old->getFile(), old->getLine(), pendingType);
      retained.push_back(variable);
      debug.insertDbgValueIntrinsic(flag, variable, debug.createExpression(),
          DILocation::get(context, old->getLine(), 0, scope),
          &*stepped->getEntryBlock().getFirstInsertionPt());
      debug.finalizeSubprogram(scope);
      debug.finalize();
      scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
    }
  }
  stepped->removeFnAttr(Attribute::NoInline);
  stepped->addFnAttr(Attribute::AlwaysInline);
  // The source ABI disappears below: only the entry can propagate a yield.
  // Tell component assembly which private compiler implementation to fold,
  // without inferring ownership from a generated function name.
  auto *implementation = MDNode::get(module.getContext(), {
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()), 1)),
      MDString::get(module.getContext(), function.getName())});
  stepped->setMetadata("ebpfos.component.implementation", implementation);
  for (Instruction &inst : instructions(*stepped))
    if (auto *save = dyn_cast<CallInst>(&inst);
        save && save->getCalledFunction() &&
        save->getCalledFunction()->getName() == "bpf_ebpfos_function_step_save") {
      IRBuilder<> builder(save->getNextNode());
      builder.CreateStore(builder.getTrue(), flag);
    }
  Function *entry = call.getFunction();
  dropSourcePromises(*entry);
  IRBuilder<> builder(&*entry->getEntryBlock().getFirstInsertionPt());
  AllocaInst *pending = builder.CreateAlloca(builder.getInt1Ty(), nullptr,
                                             "step.pending");
  builder.SetInsertPoint(&call);
  builder.CreateStore(builder.getFalse(), pending);
  SmallVector<Value *> arguments(call.args());
  arguments.push_back(pending);
  CallInst *replacement = builder.CreateCall(stepped, arguments);
  replacement->setCallingConv(call.getCallingConv());
  // The added continuation argument is private, but the source arguments
  // and result retain their ABI attributes (e.g. sign/zero extension).
  replacement->setAttributes(call.getAttributes());
  for (auto attribute : {Attribute::NoReturn, Attribute::WillReturn,
                         Attribute::MustProgress, Attribute::Memory,
                         Attribute::NoSync})
    replacement->removeFnAttr(attribute);
  replacement->setDebugLoc(call.getDebugLoc());
  call.replaceAllUsesWith(replacement);
  call.eraseFromParent();
  BasicBlock *before = replacement->getParent();
  BasicBlock *complete = before->splitBasicBlock(
      replacement->getNextNode(), "step.complete");
  BasicBlock *yield = BasicBlock::Create(module.getContext(), "step.return",
                                        entry);
  IRBuilder<> exit(yield);
  if (entry->getReturnType()->isVoidTy()) exit.CreateRetVoid();
  else exit.CreateRet(Constant::getNullValue(entry->getReturnType()));
  builder.SetInsertPoint(before->getTerminator());
  Value *suspended = builder.CreateLoad(builder.getInt1Ty(), pending);
  before->getTerminator()->eraseFromParent();
  builder.SetInsertPoint(before);
  builder.CreateCondBr(suspended, yield, complete);
  // L1 must retain the native arguments and invocation lease across steps
  // and consume only the final result. Keep the marker on the exported entry.
  entry->addFnAttr("ebpfos.resumable");
  entry->setMetadata("ebpfos.component.entry-only", implementation);
  function.eraseFromParent();
}

struct LoopSteps : PassInfoMixin<LoopSteps> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &manager) {
    const char *root = std::getenv("P_LOOP_ROOT");
    if (!root || !*root) root = std::getenv("EBPFOS_ROUTE_SYMBOL");
    if (!root || !*root) return PreservedAnalyses::all();
    auto &functions = manager.getResult<FunctionAnalysisManagerModuleProxy>(
        module).getManager();
    bool changed = false;
    Function *selected = module.getFunction(root);
    if (!selected || selected->isDeclaration()) return PreservedAnalyses::all();
    Function &function = *selected;
    if (function.hasFnAttribute("ebpfos.bounded-iterator"))
      return PreservedAnalyses::all(); // The iterator scope cannot span a yield.
    // Re-entry requires the same in-place arguments. ABI-owned copies or
    // call-local argument allocations would be recreated on each step.
    for (unsigned i = 0; i < function.arg_size(); ++i)
      for (auto kind : {Attribute::ByVal, Attribute::InAlloca,
                        Attribute::Preallocated})
        if (function.hasParamAttribute(i, kind)) return PreservedAnalyses::all();
    {
      // A yield returns to the entry, not to an ordinary compiled caller.
      // The entry must publish outputs only; arbitrary call chains need CPS.
      bool direct = function.getNumUses() <= 1;
      CallInst *entryCall = nullptr;
      for (User *user : function.users()) {
        auto *call = dyn_cast<CallInst>(user);
        direct &= call && call->getCalledFunction() == &function &&
                  ((call->getFunction()->getSection().starts_with("raw_tracepoint") &&
                    call->getFunction()->getReturnType()->isIntegerTy(32)) ||
                   typedEntryFor(*call->getFunction(), function));
        if (call)
          for (User *entryUser : call->getFunction()->users())
            if (auto *caller = dyn_cast<CallBase>(entryUser)) {
              auto *admission = dyn_cast<CallInst>(caller);
              direct &= admission && admissionCaller(*admission,
                  *call->getFunction(), function);
            } // Ordinary entry callers still need continuation propagation.
        if (call) entryCall = call;
        if (call)
          direct &= functions.getResult<LoopAnalysis>(*call->getFunction()).empty();
      }
      if (!direct || (!function.getReturnType()->isVoidTy() && !entryCall))
        return PreservedAnalyses::all();
      if (function.hasFnAttribute("ebpfos.resumable")) {
        if (!entryCall) return PreservedAnalyses::all();
        Function *entry = entryCall->getFunction();
        functions.clear(function, function.getName());
        guardEntryReturn(function, *entryCall);
        markAdmissionWrappers(*entry);
        functions.invalidate(*entry, PreservedAnalyses::none());
        return PreservedAnalyses::none();
      }
      auto &loops = functions.getResult<LoopAnalysis>(function);
      if (loops.empty()) return PreservedAnalyses::all();
      auto &evolution = functions.getResult<ScalarEvolutionAnalysis>(function);
      bool single = std::distance(loops.begin(), loops.end()) == 1 &&
                    (*loops.begin())->getSubLoops().empty();
      Loop &loop = **loops.begin();
      if (single && !isa<SCEVCouldNotCompute>(evolution.getBackedgeTakenCount(&loop)) &&
          loop_iterators::iteratorBound(loop, evolution))
        return PreservedAnalyses::all(); // Representable bounds use iterators.
      // A finite trip count can exceed the iterator's supported span.
      // Checkpoint it without changing the source predicate or cutting off
      // iterations.
      auto &dominators = functions.getResult<DominatorTreeAnalysis>(function);
      if ((single && checkpoint(function, loop, dominators)) ||
          graph_steps::checkpoint(function, loops, dominators)) {
        changed = true;
        functions.invalidate(function, PreservedAnalyses::none());
        if (entryCall) {
          Function *entry = entryCall->getFunction();
          functions.clear(function, function.getName());
          guardEntryReturn(function, *entryCall);
          markAdmissionWrappers(*entry);
          functions.invalidate(*entry, PreservedAnalyses::none());
        }
      }
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "p-loop-steps", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
    builder.registerPipelineParsingCallback(
        [](StringRef name, ModulePassManager &manager,
           ArrayRef<PassBuilder::PipelineElement>) {
      if (name == "p-loop-steps") manager.addPass(LoopSteps());
      else if (name == "p-loop-iterators")
        manager.addPass(loop_iterators::LoopIterators());
      else return false;
      return true;
    });
  }};
}
