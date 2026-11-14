// SPDX-License-Identifier: GPL-2.0-only
// Keep unsupported memory transfers as visible loops, without a native libcall.
#include "local_suffix_sets.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Analysis/TargetTransformInfo.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/LowerMemIntrinsics.h"
#include "atomic_retry_updates.h"
#include "buffer_suffix_sets.h"
#include "buffer_mov_windows.h"
using namespace llvm;
// A memset over a large range as a loop of eight-byte stores, then a loop of the remaining
// bytes. LLVM's scalar expansion stores one byte per iteration (4096 stores to clear a page),
// and the BPF backend splits any store it cannot see aligned into single bytes, so the
// stores are made at natural alignment. Every byte gets the same value, in another order.
static void expandWideMemSet(MemSetInst *set) {
  LLVMContext &context = set->getContext();
  Function *function = set->getFunction();
  IRBuilder<> builder(set);
  Type *wordType = builder.getInt64Ty();
  Value *length = builder.CreateZExtOrTrunc(set->getLength(), wordType);
  Value *words = builder.CreateLShr(length, 3);
  Value *start = builder.CreateShl(words, 3);
  Value *pattern = builder.CreateMul(builder.CreateZExt(set->getValue(), wordType),
                                     builder.getInt64(0x0101010101010101ULL));
  BasicBlock *head = set->getParent();
  BasicBlock *exit = head->splitBasicBlock(set, "memset.exit");
  head->getTerminator()->eraseFromParent();
  BasicBlock *wide = BasicBlock::Create(context, "memset.wide", function, exit);
  BasicBlock *rest = BasicBlock::Create(context, "memset.rest", function, exit);
  BasicBlock *tail = BasicBlock::Create(context, "memset.tail", function, exit);
  builder.SetInsertPoint(head);
  builder.CreateCondBr(builder.CreateICmpEQ(words, builder.getInt64(0)), rest, wide);
  builder.SetInsertPoint(wide);
  auto *word = builder.CreatePHI(wordType, 2, "memset.word");
  word->addIncoming(builder.getInt64(0), head);
  // A stack object keeps its real alignment (the verifier requires aligned stack accesses);
  // any other pointer is kernel memory, where an eight-byte store is valid at any address.
  Align alignment = isa<AllocaInst>(getUnderlyingObject(set->getDest())) ?
      std::min(set->getDestAlign().valueOrOne(), Align(8)) : Align(8);
  builder.CreateAlignedStore(pattern, builder.CreateGEP(wordType, set->getDest(), word), alignment);
  Value *nextWord = builder.CreateAdd(word, builder.getInt64(1));
  word->addIncoming(nextWord, wide);
  builder.CreateCondBr(builder.CreateICmpNE(nextWord, words), wide, rest);
  builder.SetInsertPoint(rest);
  auto *first = builder.CreatePHI(wordType, 2, "memset.start");
  first->addIncoming(start, head);
  first->addIncoming(start, wide);
  builder.CreateCondBr(builder.CreateICmpEQ(first, length), exit, tail);
  builder.SetInsertPoint(tail);
  auto *byte = builder.CreatePHI(wordType, 2, "memset.byte");
  byte->addIncoming(first, rest);
  builder.CreateStore(set->getValue(), builder.CreateGEP(builder.getInt8Ty(), set->getDest(), byte));
  Value *nextByte = builder.CreateAdd(byte, builder.getInt64(1));
  byte->addIncoming(nextByte, tail);
  builder.CreateCondBr(builder.CreateICmpNE(nextByte, length), tail, exit);
}
struct MemoryLoops : PassInfoMixin<MemoryLoops> {
  static bool needsLoop(Value *length) {
    auto *constant = dyn_cast<ConstantInt>(length);
    // LLVM 18 BPFSelectionDAGInfo allows 128 inline stores, each at most
    // eight bytes. Larger constant transfers cannot use that code path.
    // Leave small constants (including zero) to the target's inline lowering.
    return !constant || constant->getValue().ugt(128 * 8);
  }
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    unsigned suffixSets=ebpfos::lowerBufferMovWindows(module)+ebpfos::lowerBufferSuffixSets(module);
    unsigned atomicUpdates = 0;
    for (Function &function : module) {
      unsigned count = ebpfos::recoverAtomicRetryUpdates(function);
      if (count) errs() << "ATOMIC_RETRY_UPDATES " << function.getName()
                        << " atomic_bitwise=" << count << '\n';
      atomicUpdates += count;
    }
    SmallVector<MemCpyInst *, 8> copies;
    SmallVector<MemMoveInst *, 8> moves;
    SmallVector<MemSetInst *, 8> sets;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function)) {
        if (auto *copy = dyn_cast<MemCpyInst>(&instruction))
          if (needsLoop(copy->getLength()))
            copies.push_back(copy);
        if (auto *set = dyn_cast<MemSetInst>(&instruction))
          if (needsLoop(set->getLength()))
            sets.push_back(set);
        if (auto *move = dyn_cast<MemMoveInst>(&instruction))
          if (needsLoop(move->getLength()) &&
              move->getSourceAddressSpace() == 0 &&
              move->getDestAddressSpace() == 0)
            moves.push_back(move);
      }
    // The baseline TTI chooses scalar byte transfers. Do not use the source
    // x86 TTI, which could introduce vectors unsupported by the BPF target.
    // LLVM's memcpy/memset expansion retains volatile memory accesses.
    TargetTransformInfo tti(module.getDataLayout());
    unsigned constantCopies = 0, constantSets = 0;
    for (MemCpyInst *copy : copies) {
      constantCopies += isa<ConstantInt>(copy->getLength());
      expandMemCpyAsLoop(copy, tti);
      copy->eraseFromParent();
    }
    for (MemSetInst *set : sets) {
      constantSets += isa<ConstantInt>(set->getLength());
      if (!ebpfos::expandLocalSuffixSet(*set)) {
        if (set->isVolatile() || set->getDestAddressSpace()) expandMemSetAsLoop(set);
        else expandWideMemSet(set);
      }
      set->eraseFromParent();
    }
    unsigned expandedMoves = 0, constantMoves = 0;
    for (MemMoveInst *move : moves) {
      // LLVM's overlap-aware expansion chooses a forward or backward copy;
      // using the memcpy expansion here would corrupt overlapping ranges.
      SmallPtrSet<Instruction *, 32> existingMemory;
      if (move->isVolatile())
        for (Instruction &instruction : instructions(*move->getFunction()))
          if (isa<LoadInst, StoreInst>(instruction)) existingMemory.insert(&instruction);
      if (!expandMemMoveAsLoop(move, tti)) continue;
      // LLVM 18's memmove utility omits these flags. Restore them only on
      // the accesses it generated, preserving neighboring source operations.
      if (move->isVolatile())
        for (Instruction &instruction : instructions(*move->getFunction())) {
          if (existingMemory.contains(&instruction)) continue;
          if (auto *load = dyn_cast<LoadInst>(&instruction)) load->setVolatile(true);
          if (auto *store = dyn_cast<StoreInst>(&instruction)) store->setVolatile(true);
        }
      constantMoves += isa<ConstantInt>(move->getLength());
      move->eraseFromParent();
      ++expandedMoves;
    }
    errs() << "MEMORY_LOOPS dynamic_memcpy=" << copies.size() - constantCopies
           << " dynamic_memset=" << sets.size() - constantSets
           << " dynamic_memmove=" << expandedMoves - constantMoves
           << " constant_memcpy=" << constantCopies
           << " constant_memset=" << constantSets
           << " constant_memmove=" << constantMoves << '\n';
    return copies.empty() && sets.empty() && !expandedMoves && !atomicUpdates && !suffixSets
        ? PreservedAnalyses::all() : PreservedAnalyses::none();
  }
};
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "memory-loops", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      // Loop-idiom recognition in O2 can recreate memory intrinsics
      // after the explicit early expansion. Keep the final BPF input as
      // source-equivalent loops, rather than unsupported native libcalls.
      builder.registerOptimizerLastEPCallback(
          [](ModulePassManager &manager, OptimizationLevel) {
            manager.addPass(MemoryLoops());
          });
      builder.registerPipelineParsingCallback([](StringRef name,
          ModulePassManager &manager, ArrayRef<PassBuilder::PipelineElement>) {
        if (name != "ebpfos-memory-loops") return false;
        manager.addPass(MemoryLoops()); return true;
      });
    }};
}
