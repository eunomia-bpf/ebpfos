// SPDX-License-Identifier: GPL-2.0-only
// Prototype only: unfold a loop after its source maximum has been established.
// The CLI bound is an experimental premise, never a product loop cap.
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 5) return 2;
  LLVMContext ctx; SMDiagnostic diag;
  auto m = parseIRFile(argv[1], diag, ctx);
  if (!m) { diag.print(argv[0], errs()); return 3; }
  auto *f = m->getFunction(argv[2]); if (!f || f->isDeclaration()) return 4;
  unsigned bound = 0; if (StringRef(argv[3]).getAsInteger(10, bound) || !bound) return 5;
  DominatorTree dt(*f); LoopInfo li(dt);
  if (std::distance(li.begin(), li.end()) != 1) return 6;
  Loop *loop = *li.begin();
  auto *header = loop->getHeader(), *latch = loop->getLoopLatch();
  auto *outside = loop->getLoopPredecessor();
  if (!latch || !outside || !loop->getSubLoops().empty()) return 7;
  auto *branch = dyn_cast<BranchInst>(latch->getTerminator());
  if (!branch || !branch->isConditional()) return 8;
  int back = branch->getSuccessor(0) == header ? 0 : 1;
  if (branch->getSuccessor(back) != header) return 9;
  auto *exit = branch->getSuccessor(1-back);
  SmallVector<BasicBlock *, 16> blocks(loop->blocks());
  std::vector<std::unique_ptr<ValueToValueMapTy>> maps;
  for (unsigned i = 0; i < bound; ++i) {
    maps.push_back(std::make_unique<ValueToValueMapTy>());
    // Exit PHIs may return a parameter or a value computed outside the loop.
    // Those definitions remain in their original function and need identity maps.
    for (auto &arg : f->args()) (*maps.back())[&arg] = &arg;
    for (auto &bb : *f) if (!loop->contains(&bb)) {
      (*maps.back())[&bb] = &bb;
      for (auto &inst : bb) (*maps.back())[&inst] = &inst;
    }
  }
  for (auto *bb : blocks) {
    (*maps[0])[bb] = bb;
    for (auto &inst : *bb) (*maps[0])[&inst] = &inst;
  }
  for (unsigned i = 1; i < bound; ++i) {
    for (auto *bb : blocks) (*maps[i])[bb] = CloneBasicBlock(bb, *maps[i], ".visit"+Twine(i), f);
    for (auto *bb : blocks)
      for (auto &inst : *cast<BasicBlock>((*maps[i])[bb]))
        RemapInstruction(&inst, *maps[i], RF_IgnoreMissingLocals | RF_NoModuleLevelChanges);
  }
  // Preserve every exit's carried result, including exits earlier than the bound.
  for (auto *bb : blocks) for (auto *succ : successors(bb)) if (!loop->contains(succ)) {
    for (auto &phi : succ->phis()) {
      Value *v = phi.getIncomingValueForBlock(bb);
      for (unsigned i = 1; i < bound; ++i)
        phi.addIncoming(MapValue(v, *maps[i], RF_IgnoreMissingLocals), cast<BasicBlock>((*maps[i])[bb]));
    }
  }
  for (auto &phi : header->phis()) {
    Value *carried = phi.getIncomingValueForBlock(latch);
    for (unsigned i = 1; i < bound; ++i) {
      auto *copy = cast<PHINode>((*maps[i])[&phi]);
      copy->removeIncomingValue(outside, false);
      int j = copy->getBasicBlockIndex(cast<BasicBlock>((*maps[i])[latch]));
      copy->setIncomingBlock(j, cast<BasicBlock>((*maps[i-1])[latch]));
      copy->setIncomingValue(j, MapValue(carried, *maps[i-1], RF_IgnoreMissingLocals));
    }
    phi.removeIncomingValue(latch, false);
  }
  for (unsigned i = 0; i < bound; ++i) {
    auto *bb = cast<BasicBlock>((*maps[i])[latch]);
    auto *br = cast<BranchInst>(bb->getTerminator());
    if (i+1 < bound) br->setSuccessor(back, cast<BasicBlock>((*maps[i+1])[header]));
    else { BranchInst::Create(exit, br); br->eraseFromParent(); }
  }
  if (verifyModule(*m, &errs())) return 10;
  DominatorTree after(*f); LoopInfo remaining(after);
  outs() << "function,source_bound,original_blocks,unfolded_blocks,remaining_loops\n"
         << f->getName() << ',' << bound << ',' << blocks.size() << ',' << f->size() << ',' << std::distance(remaining.begin(), remaining.end()) << '\n';
  std::error_code ec; raw_fd_ostream output(argv[4], ec, sys::fs::OF_None);
  if (ec) return 11;
  WriteBitcodeToFile(*m, output);
}
