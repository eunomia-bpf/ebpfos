// SPDX-License-Identifier: GPL-2.0-only
// Give statically bounded loops the stock numeric-iterator proof boundary.
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"

namespace loop_iterators {
using namespace llvm;

static const SCEVConstant *iteratorBound(Loop &loop, ScalarEvolution &evolution) {
  auto *bound = dyn_cast<SCEVConstant>(
      evolution.getConstantMaxBackedgeTakenCount(&loop));
  // The stock constructor rejects larger spans. Never truncate a source bound.
  if (!bound || bound->getAPInt().getActiveBits() > 24 ||
      bound->getAPInt().getZExtValue() > (1U << 23)) return nullptr;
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

static bool lower(Function &function, Loop &loop, ScalarEvolution &evolution) {
  if (!loop.getSubLoops().empty()) return false;
  BasicBlock *preheader = loop.getLoopPreheader();
  BasicBlock *latch = loop.getLoopLatch();
  if (!preheader || !latch) return false;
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
  // bpf_iter_num_new rejects spans above BPF_MAX_LOOPS (1 << 23). A larger
  // source bound must not silently become an empty iterator.
  if (!bound) return false;
  uint64_t backedges = bound->getAPInt().getZExtValue();
  if (!backedges) return false;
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

  Module &module = *function.getParent();
  LLVMContext &context = module.getContext();
  IRBuilder<> builder(&*function.getEntryBlock().getFirstInsertionPt());
  auto *state = builder.CreateAlloca(builder.getInt64Ty(), nullptr, "loop.iterator");
  state->setAlignment(Align(8));
  auto create = module.getOrInsertFunction("bpf_iter_num_new",
      FunctionType::get(builder.getInt32Ty(),
          {builder.getPtrTy(), builder.getInt32Ty(), builder.getInt32Ty()}, false));
  auto next = module.getOrInsertFunction("bpf_iter_num_next",
      FunctionType::get(builder.getPtrTy(), {builder.getPtrTy()}, false));
  auto destroy = module.getOrInsertFunction("bpf_iter_num_destroy",
      FunctionType::get(builder.getVoidTy(), {builder.getPtrTy()}, false));
  describe(module, create, next, destroy);
  builder.SetInsertPoint(preheader->getTerminator());
  builder.CreateCall(create, {state, builder.getInt32(0),
                              builder.getInt32(backedges)});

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
    if (edge.first == latch && edge.second == exit) cleanup = block;
  }
  BasicBlock *budget = BasicBlock::Create(context, "loop.iterator.next",
                                         &function, cleanup);
  BasicBlock *resume = BasicBlock::Create(context, "loop.iterator.resume",
                                         &function, cleanup);
  branch->setSuccessor(backedge, budget);
  for (PHINode &phi : loop.getHeader()->phis())
    phi.setIncomingBlock(phi.getBasicBlockIndex(latch), resume);
  builder.SetInsertPoint(budget);
  Value *item = builder.CreateCall(next, {state});
  builder.CreateCondBr(builder.CreateIsNotNull(item), resume, cleanup);
  // SplitEdge can create LCSSA PHIs in the cleanup block. Its new
  // exhaustion edge carries the same last-iteration values as the latch.
  for (PHINode &phi : cleanup->phis())
    phi.addIncoming(phi.getIncomingValueForBlock(latch), budget);
  builder.SetInsertPoint(resume);
  Value *ordinal = builder.CreateAdd(
      builder.CreateLoad(builder.getInt32Ty(), item), builder.getInt32(1));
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
    for (Loop *loop : functions.getResult<LoopAnalysis>(*function))
      headers.push_back(loop->getHeader());
    bool changed = false;
    for (BasicBlock *header : headers) {
      // Lowering changes the CFG and invalidates SCEV/LoopInfo. Keep only
      // source block identities and obtain fresh analyses for each loop.
      auto &loops = functions.getResult<LoopAnalysis>(*function);
      Loop *loop = loops.getLoopFor(header);
      auto &evolution = functions.getResult<ScalarEvolutionAnalysis>(*function);
      if (loop && loop->getHeader() == header &&
          lower(*function, *loop, evolution)) {
        changed = true;
        functions.invalidate(*function, PreservedAnalyses::none());
      }
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace loop_iterators
