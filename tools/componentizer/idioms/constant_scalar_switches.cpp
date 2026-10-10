// SPDX-License-Identifier: GPL-2.0-only
// Keep large immutable scalar muxes from making every constant live at once.
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/Local.h"
#include <memory>
using namespace llvm;
namespace {
struct BitMux {
  ConstantInt *constant = nullptr;
  unsigned bit = 0;
  std::unique_ptr<BitMux> zero, one;
};
// Match A ^ ((A ^ B) & -(index >> bit & 1)), including the constant-folded
// A^B at leaf pairs. This is an exact integer mux, not a range assumption.
std::unique_ptr<BitMux> bitMux(Value *value, Value *&index, unsigned &nodes) {
  if (++nodes > 127) return nullptr;
  auto result = std::make_unique<BitMux>();
  if (auto *constant = dyn_cast<ConstantInt>(value)) {
    result->constant = constant; return result;
  }
  auto *outer = dyn_cast<BinaryOperator>(value);
  if (!outer || outer->getOpcode() != Instruction::Xor) return nullptr;
  for (unsigned swap = 0; swap != 2; ++swap) {
    Value *a = outer->getOperand(swap);
    auto *masked = dyn_cast<BinaryOperator>(outer->getOperand(1-swap));
    if (!masked || masked->getOpcode() != Instruction::And) continue;
    for (unsigned maskSwap = 0; maskSwap != 2; ++maskSwap) {
      auto *negated = dyn_cast<BinaryOperator>(masked->getOperand(maskSwap));
      if (!negated || negated->getOpcode() != Instruction::Sub ||
          !isa<ConstantInt>(negated->getOperand(0)) ||
          !cast<ConstantInt>(negated->getOperand(0))->isZero()) continue;
      auto *lowBit = dyn_cast<BinaryOperator>(negated->getOperand(1));
      if (!lowBit || lowBit->getOpcode() != Instruction::And) continue;
      auto *one = dyn_cast<ConstantInt>(lowBit->getOperand(1));
      Value *shifted = lowBit->getOperand(0);
      if (!one || !one->isOne()) {
        one = dyn_cast<ConstantInt>(lowBit->getOperand(0)); shifted = lowBit->getOperand(1);
      }
      if (!one || !one->isOne()) continue;
      Value *tested = shifted;
      unsigned bit = 0;
      if (auto *shift = dyn_cast<BinaryOperator>(shifted);
          shift && shift->getOpcode() == Instruction::LShr) {
        auto *amount = dyn_cast<ConstantInt>(shift->getOperand(1));
        if (!amount || amount->getValue().uge(value->getType()->getIntegerBitWidth())) continue;
        bit = amount->getZExtValue(); tested = shift->getOperand(0);
      }
      if (index && index != tested) continue;
      Value *delta = masked->getOperand(1-maskSwap), *b = nullptr;
      if (auto *xored = dyn_cast<BinaryOperator>(delta);
          xored && xored->getOpcode() == Instruction::Xor) {
        if (xored->getOperand(0) == a) b = xored->getOperand(1);
        else if (xored->getOperand(1) == a) b = xored->getOperand(0);
      } else if (auto *left = dyn_cast<ConstantInt>(a)) {
        if (auto *difference = dyn_cast<ConstantInt>(delta))
          b = ConstantInt::get(value->getContext(), left->getValue() ^ difference->getValue());
      }
      if (!b) continue;
      Value *candidateIndex = tested;
      unsigned candidateNodes = nodes;
      auto zero = bitMux(a, candidateIndex, candidateNodes);
      auto high = zero ? bitMux(b, candidateIndex, candidateNodes) : nullptr;
      if (!zero || !high) continue;
      result->bit = bit; result->zero = std::move(zero); result->one = std::move(high);
      index = candidateIndex; nodes = candidateNodes; return result;
    }
  }
  return nullptr;
}
void emitBitMux(const BitMux &node, Value *index, BasicBlock *at,
                BasicBlock *after, PHINode *result) {
  IRBuilder<> builder(at); builder.SetCurrentDebugLocation(result->getDebugLoc());
  if (node.constant) {
    builder.CreateBr(after); result->addIncoming(node.constant, at); return;
  }
  auto *zero = BasicBlock::Create(at->getContext(), "scalar.mux.zero", at->getParent(), after);
  auto *one = BasicBlock::Create(at->getContext(), "scalar.mux.one", at->getParent(), after);
  Value *bit = builder.CreateAnd(builder.CreateLShr(index, node.bit),
      ConstantInt::get(index->getType(), 1));
  builder.CreateCondBr(builder.CreateICmpNE(bit, ConstantInt::get(index->getType(), 0)), one, zero);
  emitBitMux(*node.zero, index, zero, after, result);
  emitBitMux(*node.one, index, one, after, result);
}
struct ConstantScalarSwitches : PassInfoMixin<ConstantScalarSwitches> {
  PreservedAnalyses run(Function &function, FunctionAnalysisManager &) {
    SmallVector<WeakTrackingVH> candidates;
    for (Instruction &instruction : instructions(function))
      if (isa<SelectInst>(instruction) || instruction.getOpcode() == Instruction::Xor)
        candidates.push_back(&instruction);
    unsigned changed = 0;
    // Visit outer selects first. Inner nodes disappear with their only user.
    for (auto candidate : reverse(candidates)) {
      auto *instruction = dyn_cast_or_null<Instruction>(candidate);
      if (!instruction || !instruction->getType()->isIntegerTy() ||
          instruction->getType()->getIntegerBitWidth() > 64) continue;
      if (instruction->getOpcode() == Instruction::Xor) {
        Value *index = nullptr; unsigned nodes = 0;
        auto tree = bitMux(instruction, index, nodes);
        if (!tree || nodes < 15 || !index) continue;
        BasicBlock *before = instruction->getParent();
        BasicBlock *after = before->splitBasicBlock(instruction, "scalar.mux.result");
        before->getTerminator()->eraseFromParent();
        auto *result = PHINode::Create(instruction->getType(), (nodes+1)/2,
                                      "scalar.mux", &*after->begin());
        result->setDebugLoc(instruction->getDebugLoc());
        IRBuilder<> builder(before);
        Value *frozen = builder.CreateFreeze(index, "scalar.mux.index");
        emitBitMux(*tree, frozen, before, after, result);
        instruction->replaceAllUsesWith(result);
        RecursivelyDeleteTriviallyDeadInstructions(instruction);
        ++changed; continue;
      }
      auto *head = dyn_cast_or_null<SelectInst>(candidate);
      if (!head || !head->getType()->isIntegerTy() ||
          head->getType()->getIntegerBitWidth() > 64) continue;
      SmallVector<std::pair<ConstantInt *, ConstantInt *>> cases;
      Value *index = nullptr, *tail = head;
      while (auto *select = dyn_cast<SelectInst>(tail)) {
        if (select->getParent() != head->getParent() ||
            (select != head && !select->hasOneUse())) break;
        auto *compare = dyn_cast<ICmpInst>(select->getCondition());
        auto *value = dyn_cast<ConstantInt>(select->getTrueValue());
        if (!compare || compare->getPredicate() != ICmpInst::ICMP_EQ || !value) break;
        auto *key = dyn_cast<ConstantInt>(compare->getOperand(1));
        Value *tested = compare->getOperand(0);
        if (!key) {
          key = dyn_cast<ConstantInt>(compare->getOperand(0));
          tested = compare->getOperand(1);
        }
        if (!key || isa<Constant>(tested) ||
            tested->getType()->getIntegerBitWidth() > 64 ||
            (index && index != tested)) break;
        index = tested;
        cases.emplace_back(key, value);
        tail = select->getFalseValue();
      }
      auto *fallback = dyn_cast<ConstantInt>(tail);
      if (cases.size() < 8 || !fallback) continue;
      BasicBlock *before = head->getParent();
      BasicBlock *after = before->splitBasicBlock(head, "scalar.mux.result");
      before->getTerminator()->eraseFromParent();
      auto *otherwise = BasicBlock::Create(function.getContext(), "scalar.mux.default", &function, after);
      IRBuilder<> builder(before);
      builder.SetCurrentDebugLocation(head->getDebugLoc());
      // A poison select condition produces a poison value, whereas branching
      // on poison is immediate UB. Freeze keeps the replacement from adding
      // that UB; every defined index is unchanged.
      auto *dispatch = builder.CreateSwitch(builder.CreateFreeze(index, "scalar.mux.index"),
                                            otherwise, cases.size());
      auto *result = PHINode::Create(head->getType(), cases.size() + 1,
                                    "scalar.mux", &*after->begin());
      result->setDebugLoc(head->getDebugLoc());
      SmallVector<ConstantInt *> seen;
      // The first (outermost) occurrence wins, exactly as in the select chain.
      for (auto [key, value] : cases) {
        if (is_contained(seen, key)) continue;
        seen.push_back(key);
        auto *element = BasicBlock::Create(function.getContext(), "scalar.mux.case", &function, after);
        builder.SetInsertPoint(element); builder.CreateBr(after);
        dispatch->addCase(key, element);
        result->addIncoming(value, element);
      }
      builder.SetInsertPoint(otherwise); builder.CreateBr(after);
      result->addIncoming(fallback, otherwise);
      head->replaceAllUsesWith(result);
      RecursivelyDeleteTriviallyDeadInstructions(head);
      ++changed;
    }
    if (changed) errs() << "constant_scalar_switches " << function.getName()
                        << " muxes=" << changed << '\n';
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "constant-scalar-switches", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](StringRef name, FunctionPassManager &passes,
          ArrayRef<PassBuilder::PipelineElement>) {
        if (name != "ebpfos-constant-scalar-switches") return false;
        passes.addPass(ConstantScalarSwitches()); return true;
      });
    }};
}
