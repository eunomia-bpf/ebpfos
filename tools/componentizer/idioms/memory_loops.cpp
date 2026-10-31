// SPDX-License-Identifier: GPL-2.0-only
// Keep unsupported memory transfers as visible loops, without a native libcall.
#include "local_suffix_sets.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Analysis/TargetTransformInfo.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/LowerMemIntrinsics.h"
#include "atomic_retry_updates.h"
#include "buffer_suffix_sets.h"
#include "buffer_mov_windows.h"
using namespace llvm;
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
      if (!ebpfos::expandLocalSuffixSet(*set)) expandMemSetAsLoop(set);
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
