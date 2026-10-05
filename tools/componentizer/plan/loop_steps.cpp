// SPDX-License-Identifier: GPL-2.0-only
// Checkpoint scalar retry loops; the L1 entry owns dispatch and the call lease.
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <cstdlib>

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
// Never serialize a pointer, reload a pre-loop memory read, or repeat an effect.
bool canRecompute(Value *value, BasicBlock *header,
                  SmallPtrSetImpl<Value *> &seen) {
  if (isa<Argument>(value) || isa<Constant>(value)) return true;
  auto *inst = dyn_cast<Instruction>(value);
  if (!inst || inst->getParent() == header) return false;
  if (!seen.insert(value).second) return true;
  if (!isa<CastInst>(inst) && !isa<GetElementPtrInst>(inst) &&
      !isa<BinaryOperator>(inst) && !isa<CmpInst>(inst) &&
      !isa<SelectInst>(inst)) return false;
  for (Value *operand : inst->operands())
    if (!canRecompute(operand, header, seen)) return false;
  return true;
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

bool checkpoint(Function &function, Loop &loop) {
  // Initial support is deliberately narrow: one scalar-state retry loop with
  // a void exit. More general exits need a saved program counter and live-outs.
  if (!function.getReturnType()->isVoidTy() || loop.getNumBlocks() != 1)
    return false;
  BasicBlock *header = loop.getHeader();
  BasicBlock *outside = nullptr;
  for (BasicBlock *pred : predecessors(header))
    if (pred != header) {
      if (outside) return false;
      outside = pred;
    }
  auto *branch = dyn_cast<BranchInst>(header->getTerminator());
  if (!outside || !branch || !branch->isConditional()) return false;
  unsigned back = branch->getSuccessor(0) == header ? 0 : 1;
  if (branch->getSuccessor(back) != header) return false;
  BasicBlock *exit = branch->getSuccessor(1 - back);
  for (Instruction &inst : *exit)
    if (!isa<ReturnInst>(inst) && !isa<DbgInfoIntrinsic>(inst)) return false;

  SmallVector<PHINode *> state;
  SmallVector<Type *> fields;
  struct Field { unsigned state; SmallVector<unsigned> path; };
  SmallVector<Field> saved;
  for (PHINode &phi : header->phis()) {
    if (!scalarState(phi.getType()) ||
        phi.getNumIncomingValues() != 2) return false;
    state.push_back(&phi);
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
  if (state.empty()) return false;

  SmallVector<Value *> invariants;
  SmallPtrSet<Value *, 16> found;
  for (Instruction &inst : *header) {
    if (isa<DbgInfoIntrinsic>(inst)) continue;
    if (auto *call = dyn_cast<CallBase>(&inst))
      if (call->isInlineAsm()) return false; // U/P lifting must run first.
    SmallVector<Value *> operands;
    if (auto *phi = dyn_cast<PHINode>(&inst))
      operands.push_back(phi->getIncomingValueForBlock(header));
    else
      for (Value *operand : inst.operands()) operands.push_back(operand);
    for (Value *operand : operands) {
      auto *external = dyn_cast<Instruction>(operand);
      if (!external || external->getParent() == header) continue;
      SmallPtrSet<Value *, 16> seen;
      if (!canRecompute(operand, header, seen)) return false;
      if (found.insert(operand).second) invariants.push_back(operand);
    }
    for (User *user : inst.users())
      if (auto *use = dyn_cast<Instruction>(user))
        if (use->getParent() != header && !isa<DbgInfoIntrinsic>(use))
          return false;
  }

  Module &module = *function.getParent();
  LLVMContext &context = module.getContext();
  auto *frameType = StructType::get(context, fields);
  uint64_t bytes = module.getDataLayout().getTypeAllocSize(frameType);
  if (bytes > 64) return false;
  auto *pointer = PointerType::getUnqual(context);
  auto *i32 = Type::getInt32Ty(context);
  auto read = module.getOrInsertFunction("bpf_ebpfos_function_step_read",
      FunctionType::get(i32, {pointer, i32, pointer}, false));
  auto save = module.getOrInsertFunction("bpf_ebpfos_function_step_save",
      FunctionType::get(Type::getVoidTy(context), {pointer, i32, pointer}, false));
  describe(read, true);
  describe(save, false);

  BasicBlock *oldEntry = &function.getEntryBlock();
  BasicBlock *entry = BasicBlock::Create(context, "step.entry", &function,
                                         oldEntry);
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
  for (Value *value : invariants)
    recovered.emplace_back(value, recompute(value, builder, map));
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
  // the reconstructed value on resume. Backedges keep that same invariant.
  for (auto [original, value] : recovered) {
    auto *phi = PHINode::Create(original->getType(), 3, "step.typed",
                               &*header->getFirstInsertionPt());
    phi->addIncoming(original, outside);
    phi->addIncoming(value, resume);
    phi->addIncoming(phi, budget);
    for (Instruction &inst : *header) {
      if (&inst == phi) continue;
      if (auto *statePhi = dyn_cast<PHINode>(&inst)) {
        int backedge = statePhi->getBasicBlockIndex(header);
        if (backedge >= 0 && statePhi->getIncomingValue(backedge) == original)
          statePhi->setIncomingValue(backedge, phi);
      } else {
        inst.replaceUsesOfWith(original, phi);
      }
    }
  }
  auto *counter = PHINode::Create(i32, 3, "step.iteration",
                                 &*header->getFirstInsertionPt());
  counter->addIncoming(ConstantInt::get(i32, 0), outside);
  counter->addIncoming(ConstantInt::get(i32, 0), resume);
  branch->setSuccessor(back, budget);
  SmallVector<Value *> next;
  for (PHINode *phi : state) {
    int index = phi->getBasicBlockIndex(header);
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
  builder.CreateCall(save, {frame, builder.getInt32(bytes), aux});
  builder.CreateRetVoid();
  // Checkpoint calls affect memory and may return even for a source that
  // never terminates. Drop source-only progress/effect promises.
  function.removeFnAttr(Attribute::NoReturn);
  function.removeFnAttr(Attribute::WillReturn);
  function.removeFnAttr(Attribute::MustProgress);
  function.removeFnAttr(Attribute::Memory);
  function.addFnAttr("ebpfos.resumable");
  errs() << "P_LOOP_STEP\t" << function.getName() << '\t' << bytes << "\t64\n";
  return true;
}

struct LoopSteps : PassInfoMixin<LoopSteps> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &manager) {
    const char *root = std::getenv("P_LOOP_ROOT");
    if (!root || !*root) return PreservedAnalyses::all();
    auto &functions = manager.getResult<FunctionAnalysisManagerModuleProxy>(
        module).getManager();
    bool changed = false;
    for (Function &function : module) {
      if (function.isDeclaration() || function.getName() != root) continue;
      // A yield returns to the entry, not to an ordinary compiled caller.
      // The entry must publish outputs only; arbitrary call chains need CPS.
      bool direct = function.getNumUses() <= 1;
      for (User *user : function.users()) {
        auto *call = dyn_cast<CallBase>(user);
        direct &= call && call->getCalledFunction() == &function &&
                  call->getFunction()->getSection().starts_with("raw_tracepoint");
        if (call)
          direct &= functions.getResult<LoopAnalysis>(*call->getFunction()).empty();
      }
      if (!direct) continue;
      auto &loops = functions.getResult<LoopAnalysis>(function);
      if (std::distance(loops.begin(), loops.end()) != 1 ||
          !(*loops.begin())->getSubLoops().empty()) continue;
      Loop &loop = **loops.begin();
      auto &evolution = functions.getResult<ScalarEvolutionAnalysis>(function);
      if (!isa<SCEVCouldNotCompute>(evolution.getBackedgeTakenCount(&loop)))
        continue; // Derivable bounds belong to the iterator lowering.
      if (checkpoint(function, loop)) {
        changed = true;
        functions.invalidate(function, PreservedAnalyses::none());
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
      if (name != "p-loop-steps") return false;
      manager.addPass(LoopSteps());
      return true;
    });
  }};
}
