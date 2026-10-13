// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Operator.h"

namespace ebpfos::returning_steps {
// Rebuilding these operations adds no read, call or other source effect.
// An existing inttoptr remains an existing cast; it grants no BPF pointer
// authority to the integer value consumed by it.
inline bool relativeAddress(llvm::Value *value,
    const llvm::SmallPtrSetImpl<llvm::Value *> *integerOrigins = nullptr,
    bool discoverIntegerOrigins = false) {
  using namespace llvm;
  if (isa<Argument>(value) || isa<Constant>(value)) return true;
  auto *instruction = dyn_cast<Instruction>(value);
  if (!instruction || (!isa<GetElementPtrInst>(instruction) &&
      !isa<BitCastInst>(instruction) && !isa<AddrSpaceCastInst>(instruction) &&
      !isa<IntToPtrInst>(instruction))) return false;
  if (isa<IntToPtrInst>(instruction))
    return discoverIntegerOrigins || (integerOrigins && integerOrigins->contains(value));
  for (Value *operand : instruction->operands())
    if (operand->getType()->isPointerTy() &&
        !relativeAddress(operand, integerOrigins, discoverIntegerOrigins)) return false;
  return true;
}

// Preserve the exact source cursor as base + a byte offset. The sole initial
// edge establishes the base; each source backedge adds its constant GEP
// displacement. No absolute pointer is converted to an integer or stored in
// a scalar slot, and no new bounds or termination promise is introduced.
inline unsigned normalizeRelativeCursors(llvm::Function &function,
    llvm::ArrayRef<llvm::Loop *> loops,
    llvm::SmallPtrSetImpl<llvm::Value *> &integerOrigins) {
  using namespace llvm;
  const DataLayout &layout = function.getParent()->getDataLayout();
  unsigned changed = 0;
  for (Loop *loop : loops) {
    BasicBlock *header = loop->getHeader();
    SmallVector<PHINode *, 8> candidates;
    for (PHINode &phi : header->phis())
      if (phi.getType()->isPointerTy()) candidates.push_back(&phi);
    for (PHINode *phi : candidates) {
      unsigned bits = layout.getIndexTypeSizeInBits(phi->getType());
      if (!bits || bits > 64) continue;
      Value *base = nullptr; BasicBlock *outside = nullptr;
      struct Edge { BasicBlock *block; GetElementPtrInst *gep; APInt stride; };
      SmallVector<Edge, 4> edges;
      bool valid = true;
      for (unsigned i = 0; i < phi->getNumIncomingValues(); ++i) {
        BasicBlock *block = phi->getIncomingBlock(i);
        Value *incoming = phi->getIncomingValue(i);
        if (!loop->contains(block)) {
          if (base || !relativeAddress(incoming, nullptr, true)) { valid = false; break; }
          base = incoming; outside = block; continue;
        }
        if (incoming == phi) {
          edges.push_back({block, nullptr, APInt(bits, 0)}); continue;
        }
        auto *gep = dyn_cast<GetElementPtrInst>(incoming);
        APInt stride(bits, 0);
        if (!gep || gep->getPointerOperand() != phi ||
            gep->getParent() != block || !gep->accumulateConstantOffset(layout, stride)) {
          valid = false; break;
        }
        edges.push_back({block, gep, stride});
      }
      if (!valid || !base || edges.empty()) continue;
      // Permit rematerializing existing integer casts only where this proved
      // cursor needs them. Unrelated loops retain their previous lowering.
      SmallVector<Value *, 8> bases{base};
      SmallPtrSet<Value *, 8> seen;
      while (!bases.empty()) {
        Value *value = bases.pop_back_val();
        if (!seen.insert(value).second) continue;
        if (isa<IntToPtrInst>(value)) integerOrigins.insert(value);
        if (auto *instruction = dyn_cast<Instruction>(value))
          for (Value *operand : instruction->operands())
            if (operand->getType()->isPointerTy()) bases.push_back(operand);
      }
      auto *word = IntegerType::get(function.getContext(), bits);
      auto *offset = PHINode::Create(word, phi->getNumIncomingValues(),
          "cursor.offset", phi);
      offset->addIncoming(ConstantInt::get(word, 0), outside);
      DenseMap<BasicBlock *, Value *> nextValues;
      for (auto &edge : edges) {
        Value *next = nextValues.lookup(edge.block);
        if (!next) {
          IRBuilder<> builder(edge.gep ? static_cast<Instruction *>(edge.gep) : edge.block->getTerminator());
          next = builder.CreateAdd(offset, ConstantInt::get(word, edge.stride), "cursor.next");
          nextValues[edge.block] = next;
        }
        offset->addIncoming(next, edge.block);
      }
      IRBuilder<> builder(&*header->getFirstInsertionPt());
      Value *cursor = builder.CreateGEP(builder.getInt8Ty(), base, offset, "cursor.address");
      if (auto *address = dyn_cast<Instruction>(cursor)) address->copyMetadata(*phi);
      phi->replaceAllUsesWith(cursor);
      phi->eraseFromParent();
      ++changed;
    }
  }
  return changed;
}
}
