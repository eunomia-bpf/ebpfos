// SPDX-License-Identifier: GPL-2.0-only
// Give statically bounded loops the stock numeric-iterator proof boundary.
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"

namespace loop_iterators {
using namespace llvm;
static constexpr uint64_t span = 1U << 23;

static const SCEVConstant *iteratorBound(Loop &loop, ScalarEvolution &evolution) {
  auto *bound = dyn_cast<SCEVConstant>(
      evolution.getConstantMaxBackedgeTakenCount(&loop));
  // Two stock iterators cover large proven bounds without truncating them.
  if (!bound || bound->getAPInt().getActiveBits() > 47 ||
      bound->getAPInt().getZExtValue() > span * span) return nullptr;
  return bound;
}

static void describe(Module &module, FunctionCallee create,
                     FunctionCallee next, FunctionCallee destroy) {
  DIBuilder debug(module, true);
  auto *units = module.getNamedMetadata("llvm.dbg.cu");
  auto *unit = units && units->getNumOperands() ?
      dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
  auto *file = unit ? unit->getFile() : debug.createFile("loop_iterators.c", ".");
  auto *word = debug.createBasicType("unsigned long long", 64,
                                     dwarf::DW_ATE_unsigned);
  auto *integer = debug.createBasicType("int", 32, dwarf::DW_ATE_signed);
  auto *storage = debug.createArrayType(64, 64, word,
      debug.getOrCreateArray({debug.getOrCreateSubrange(0, 1)}));
  auto *field = debug.createMemberType(file, "__opaque", file, 0, 64, 64,
                                       0, DINode::FlagZero, storage);
  auto *state = debug.createStructType(file, "bpf_iter_num", file, 0, 64, 64,
      DINode::FlagZero, nullptr, debug.getOrCreateArray({field}));
  auto *pointer = debug.createPointerType(state, 64);
  auto prototype = [&](FunctionCallee callee, ArrayRef<Metadata *> types) {
    auto *function = cast<Function>(callee.getCallee());
    function->setSection(".ksyms");
    if (function->getSubprogram()) return;
    function->setSubprogram(debug.createFunction(file, function->getName(),
        function->getName(), file, 0,
        debug.createSubroutineType(debug.getOrCreateTypeArray(types)), 0,
        DINode::FlagPrototyped, DISubprogram::SPFlagOptimized));
  };
  prototype(create, {integer, pointer, integer, integer});
  prototype(next, {debug.createPointerType(integer, 64), pointer});
  prototype(destroy, {nullptr, pointer});
  debug.finalize();
}

struct IteratorStorage {
  AllocaInst *inner = nullptr;
  AllocaInst *outer = nullptr;
};

static bool lower(Function &function, Loop &loop, ScalarEvolution &evolution,
                  IteratorStorage &storage) {
  if (!loop.getSubLoops().empty()) return false;
  BasicBlock *preheader = loop.getLoopPreheader();
  BasicBlock *predecessor = loop.getLoopPredecessor();
  BasicBlock *latch = loop.getLoopLatch();
  if ((!preheader && !predecessor) || !latch) return false;
  auto *branch = dyn_cast<BranchInst>(latch->getTerminator());
  if (!branch || !branch->isConditional()) return false;
  unsigned backedge = branch->getSuccessor(0) == loop.getHeader() ? 0 : 1;
  BasicBlock *exit = branch->getSuccessor(1 - backedge);
  if (branch->getSuccessor(backedge) != loop.getHeader() ||
      loop.contains(exit)) return false;
  SmallVector<std::pair<BasicBlock *, BasicBlock *>> exitEdges;
  loop.getExitEdges(exitEdges);
  // Cleanup belongs to each loop exit edge, not to a shared destination:
  // a predecessor that bypasses the loop has no initialized iterator.
  for (auto [from, to] : exitEdges)
    if (!isa<BranchInst>(from->getTerminator())) return false;
  auto *bound = iteratorBound(loop, evolution);
  if (!bound) return false;
  uint64_t backedges = bound->getAPInt().getZExtValue();
  if (!backedges) return false;
  bool nested = backedges > span;
  uint64_t chunks = (backedges + span - 1) / span;
  SmallVector<std::pair<PHINode *, ConstantInt *>, 4> induction;
  for (PHINode &phi : loop.getHeader()->phis()) {
    if (!phi.getType()->isIntegerTy()) continue;
    auto *recurrence = dyn_cast<SCEVAddRecExpr>(evolution.getSCEV(&phi));
    if (!recurrence || recurrence->getLoop() != &loop ||
        !recurrence->isAffine()) continue;
    auto *step = dyn_cast<SCEVConstant>(recurrence->getStepRecurrence(evolution));
    if (step) induction.emplace_back(&phi, step->getValue());
  }
  if (induction.empty()) return false;
  // A source guard often shares the unique outside predecessor with a
  // bypass edge. Initialize iterators only on its edge into the loop.
  if (!preheader) preheader = SplitEdge(predecessor, loop.getHeader());

  Module &module = *function.getParent();
  LLVMContext &context = module.getContext();
  IRBuilder<> builder(&*function.getEntryBlock().getFirstInsertionPt());
  // Source leaf loops cannot overlap. Every exit destroys their iterators,
  // so the next leaf can reuse the same stack slots, including on re-entry
  // through a containing loop. Large bounds need two concurrent iterators.
  auto allocate = [&](AllocaInst *&slot, StringRef name) {
    if (!slot) {
      slot = builder.CreateAlloca(builder.getInt64Ty(), nullptr, name);
      slot->setAlignment(Align(8));
    }
    return slot;
  };
  auto *state = allocate(storage.inner, "loop.iterator");
  AllocaInst *outer = nested ? allocate(storage.outer, "loop.outer") : nullptr;
  auto create = module.getOrInsertFunction("bpf_iter_num_new",
      FunctionType::get(builder.getInt32Ty(),
          {builder.getPtrTy(), builder.getInt32Ty(), builder.getInt32Ty()}, false));
  auto next = module.getOrInsertFunction("bpf_iter_num_next",
      FunctionType::get(builder.getPtrTy(), {builder.getPtrTy()}, false));
  auto destroy = module.getOrInsertFunction("bpf_iter_num_destroy",
      FunctionType::get(builder.getVoidTy(), {builder.getPtrTy()}, false));
  describe(module, create, next, destroy);
  builder.SetInsertPoint(preheader->getTerminator());
  if (outer) builder.CreateCall(create, {outer, builder.getInt32(1),
                                        builder.getInt32(chunks)});
  builder.CreateCall(create, {state, builder.getInt32(0),
                              builder.getInt32(nested ? span : backedges)});

  // Preserve the source's first iteration and original exit predicate. The
  // iterator covers only traversals of its backedge. Exhaustion cannot occur
  // before the proven source bound, but remains visible to the verifier.
  BasicBlock *cleanup = nullptr;
  SmallVector<std::pair<BasicBlock *, BasicBlock *>> split;
  for (auto edge : exitEdges) {
    if (llvm::is_contained(split, edge)) continue;
    split.push_back(edge);
    BasicBlock *block = SplitEdge(edge.first, edge.second);
    block->setName("loop.iterator.destroy");
    builder.SetInsertPoint(block->getTerminator());
    builder.CreateCall(destroy, {state});
    if (outer) builder.CreateCall(destroy, {outer});
    if (edge.first == latch && edge.second == exit) cleanup = block;
  }
  BasicBlock *budget = BasicBlock::Create(context, "loop.iterator.next",
                                         &function, cleanup);
  BasicBlock *check = BasicBlock::Create(context, "loop.iterator.range",
                                        &function, cleanup);
  BasicBlock *resume = BasicBlock::Create(context, "loop.iterator.resume",
                                         &function, cleanup);
  branch->setSuccessor(backedge, budget);
  for (PHINode &phi : loop.getHeader()->phis())
    phi.setIncomingBlock(phi.getBasicBlockIndex(latch), resume);
  builder.SetInsertPoint(budget);
  PHINode *chunk = nullptr;
  PHINode *currentChunk = nullptr;
  BasicBlock *advance = nullptr;
  if (outer) {
    chunk = PHINode::Create(builder.getInt64Ty(), 2, "loop.chunk",
                            &*loop.getHeader()->begin());
    chunk->addIncoming(builder.getInt64(0), preheader);
    currentChunk = builder.CreatePHI(builder.getInt64Ty(), 2, "loop.current.chunk");
    currentChunk->addIncoming(chunk, latch);
    advance = BasicBlock::Create(context, "loop.outer.next", &function, cleanup);
  }
  Value *item = builder.CreateCall(next, {state});
  builder.CreateCondBr(builder.CreateIsNotNull(item), check, outer ? advance : cleanup);
  BasicBlock *exhaustion = budget;
  if (outer) {
    builder.SetInsertPoint(advance);
    Value *part = builder.CreateCall(next, {outer});
    BasicBlock *restart = BasicBlock::Create(context, "loop.inner.restart", &function, cleanup);
    builder.CreateCondBr(builder.CreateIsNotNull(part), restart, cleanup);
    exhaustion = advance;
    builder.SetInsertPoint(restart);
    Value *base = builder.CreateMul(builder.CreateZExt(
        builder.CreateLoad(builder.getInt32Ty(), part), builder.getInt64Ty()),
        builder.getInt64(span));
    builder.CreateCall(destroy, {state});
    builder.CreateCall(create, {state, builder.getInt32(0), builder.getInt32(span)});
    builder.CreateBr(budget);
    currentChunk->addIncoming(base, restart);
    chunk->addIncoming(currentChunk, resume);
  }
  // SplitEdge can create LCSSA PHIs in the cleanup block. Its new
  // exhaustion edge carries the same last-iteration values as the latch.
  for (PHINode &phi : cleanup->phis())
    phi.addIncoming(phi.getIncomingValueForBlock(latch), exhaustion);
  builder.SetInsertPoint(check);
  Value *ordinal = builder.CreateZExt(
      builder.CreateLoad(builder.getInt32Ty(), item), builder.getInt64Ty());
  if (outer) ordinal = builder.CreateAdd(currentChunk, ordinal);
  // Iterator termination is known to the verifier, but the loaded ordinal's
  // range is not. Expose the proven source bound before rebuilding PHIs or
  // using their values in addresses. Valid iterator/source traversals always
  // satisfy this guard, including the last partial chunk of a large bound.
  builder.CreateCondBr(builder.CreateICmpULT(ordinal, builder.getInt64(backedges)),
                       resume, cleanup);
  for (PHINode &phi : cleanup->phis())
    phi.addIncoming(phi.getIncomingValueForBlock(latch), check);
  builder.SetInsertPoint(resume);
  ordinal = builder.CreateAdd(ordinal, builder.getInt64(1));
  // An independent incrementing counter prevents iterator-state convergence.
  // Reconstruct affine PHIs from the iterator ordinal instead; the first
  // source iteration remains untouched. Arithmetic keeps the source width.
  for (auto entry : induction) {
    PHINode *phi = entry.first;
    Value *index = builder.CreateZExtOrTrunc(ordinal, phi->getType());
    Value *value = builder.CreateAdd(phi->getIncomingValueForBlock(preheader),
                                    builder.CreateMul(index, entry.second));
    phi->setIncomingValue(phi->getBasicBlockIndex(resume), value);
  }
  builder.CreateBr(loop.getHeader());
  function.removeFnAttr(Attribute::Memory);
  function.addFnAttr("ebpfos.bounded-iterator");
  errs() << "P_LOOP_ITERATOR\t" << function.getName() << '\t'
         << backedges << '\n';
  return true;
}

struct LoopIterators : PassInfoMixin<LoopIterators> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &manager) {
    const char *root = std::getenv("P_LOOP_ROOT");
    if (!root) root = std::getenv("EBPFOS_ROUTE_SYMBOL");
    if (!root) return PreservedAnalyses::all();
    Function *function = module.getFunction(root);
    if (!function || function->isDeclaration() ||
        function->hasFnAttribute("ebpfos.bounded-iterator") ||
        function->hasFnAttribute("ebpfos.resumable"))
      return PreservedAnalyses::all();
    auto &functions = manager.getResult<FunctionAnalysisManagerModuleProxy>(
        module).getManager();
    SmallVector<BasicBlock *> headers;
    // An outer loop can contain a bounded inner loop even when its own trip
    // count is unknown. Keep source leaf identities: generated iterator
    // loops must not become new candidates during this traversal.
    SmallVector<Loop *> pending;
    for (Loop *loop : reverse(functions.getResult<LoopAnalysis>(*function)))
      pending.push_back(loop);
    while (!pending.empty()) {
      Loop *loop = pending.pop_back_val();
      if (loop->getSubLoops().empty()) headers.push_back(loop->getHeader());
      else for (Loop *inner : reverse(loop->getSubLoops())) pending.push_back(inner);
    }
    IteratorStorage storage;
    bool changed = false;
    for (BasicBlock *header : headers) {
      // Lowering changes the CFG and invalidates SCEV/LoopInfo. Keep only
      // source block identities and obtain fresh analyses for each loop.
      auto &loops = functions.getResult<LoopAnalysis>(*function);
      Loop *loop = loops.getLoopFor(header);
      auto &evolution = functions.getResult<ScalarEvolutionAnalysis>(*function);
      if (loop && loop->getHeader() == header &&
          lower(*function, *loop, evolution, storage)) {
        changed = true;
        functions.invalidate(*function, PreservedAnalyses::none());
      }
    }
    if (changed)
      InstCombinePass(InstCombineOptions().setMaxIterations(4)
                          .setVerifyFixpoint(true)).run(*function, functions);
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace loop_iterators
