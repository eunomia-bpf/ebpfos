// SPDX-License-Identifier: GPL-2.0-only
// Recover pointer SSA from full-width integral assembly register arithmetic.
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Operator.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
namespace {
// Integer loads/arguments remain scalars. An address projection anywhere in
// an arithmetic offset is excluded: it must first acquire its own scalar proof.
bool scalar(Value *value, SmallPtrSetImpl<Value *> &seen) {
  if (!seen.insert(value).second) return true;
  auto *op = dyn_cast<Operator>(value);
  if (!op) return true;
  if (op->getOpcode() == Instruction::PtrToInt) return false;
  if (isa<CallBase>(value)) return false;
  if (isa<LoadInst>(value)) return true;
  for (Value *operand : op->operands())
    if (operand->getType()->isIntegerTy() && !scalar(operand, seen)) return false;
  return true;
}
bool scalar(Value *value) { SmallPtrSet<Value *, 32> seen; return scalar(value, seen); }

struct PointerGraph {
  const DataLayout &layout;
  unsigned addressSpace, width;
  SmallPtrSet<Value *, 32> seen;
  DenseMap<Value *, Value *> &pointers;
  bool rooted = false;
  // Check the entire cyclic graph before emitting anything. Every PHI edge
  // must be a pointer state; at least one full-width pointer conversion seeds it.
  bool check(Value *value) {
    if (!value->getType()->isIntegerTy(width)) return false;
    if (!seen.insert(value).second) return true;
    if (auto *conversion = dyn_cast<PtrToIntOperator>(value)) {
      auto *type = cast<PointerType>(conversion->getPointerOperand()->getType());
      if (type->getAddressSpace() != addressSpace || layout.isNonIntegralPointerType(type)) return false;
      rooted = true; return true;
    }
    if (auto *phi = dyn_cast<PHINode>(value)) {
      if (!phi->getNumIncomingValues()) return false;
      for (Value *incoming : phi->incoming_values()) if (!check(incoming)) return false;
      return true;
    }
    if (auto *select = dyn_cast<SelectInst>(value))
      return check(select->getTrueValue()) && check(select->getFalseValue());
    auto *binary = dyn_cast<BinaryOperator>(value);
    if (!binary) return false;
    if (binary->getOpcode() == Instruction::Add) {
      if (scalar(binary->getOperand(1))) return check(binary->getOperand(0));
      if (scalar(binary->getOperand(0))) return check(binary->getOperand(1));
    }
    if (binary->getOpcode() == Instruction::Sub && scalar(binary->getOperand(1)))
      return check(binary->getOperand(0));
    return false;
  }
  Value *emit(Value *value) {
    if (auto found = pointers.find(value); found != pointers.end()) return found->second;
    if (auto *cast = dyn_cast<PtrToIntOperator>(value)) return cast->getPointerOperand();
    auto *inst = cast<Instruction>(value);
    IRBuilder<> builder(inst); builder.SetCurrentDebugLocation(inst->getDebugLoc());
    if (auto *phi = dyn_cast<PHINode>(inst)) {
      auto *pointer = builder.CreatePHI(PointerType::get(inst->getContext(), addressSpace),
                                       phi->getNumIncomingValues(), "register.pointer");
      pointers[value] = pointer;
      for (unsigned i = 0; i < phi->getNumIncomingValues(); ++i)
        pointer->addIncoming(emit(phi->getIncomingValue(i)), phi->getIncomingBlock(i));
      return pointer;
    }
    Value *pointer;
    if (auto *select = dyn_cast<SelectInst>(inst)) {
      pointer = builder.CreateSelect(select->getCondition(), emit(select->getTrueValue()),
                                     emit(select->getFalseValue()), "register.pointer");
    } else {
      auto *binary = cast<BinaryOperator>(inst);
      Value *base = binary->getOperand(0), *offset = binary->getOperand(1);
      if (binary->getOpcode() == Instruction::Add && scalar(base)) std::swap(base, offset);
      if (binary->getOpcode() == Instruction::Sub) offset = builder.CreateNeg(offset);
      pointer = builder.CreateGEP(builder.getInt8Ty(), emit(base), offset, "register.pointer");
    }
    pointers[value] = pointer; return pointer;
  }
};
struct PointerRegisterState : PassInfoMixin<PointerRegisterState> {
  PreservedAnalyses run(Function &function, FunctionAnalysisManager &) {
    const auto &layout = function.getParent()->getDataLayout();
    SmallVector<IntToPtrInst *> sites;
    for (auto &inst : instructions(function)) if (auto *cast = dyn_cast<IntToPtrInst>(&inst)) sites.push_back(cast);
    bool changed = false;
    DenseMap<unsigned, DenseMap<Value *, Value *>> pointers;
    for (auto *site : sites) {
      auto *type = cast<PointerType>(site->getType());
      unsigned space = type->getAddressSpace(), width = layout.getPointerSizeInBits(space);
      if (layout.isNonIntegralPointerType(type) || layout.getIndexSizeInBits(space) != width) continue;
      PointerGraph graph{layout, space, width, {}, pointers[space]};
      if (!graph.check(site->getOperand(0)) || !graph.rooted) continue;
      site->replaceAllUsesWith(graph.emit(site->getOperand(0)));
      site->eraseFromParent(); changed = true;
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "pointer-register-state", LLVM_VERSION_STRING, [](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name, FunctionPassManager &passes, ArrayRef<PassBuilder::PipelineElement>) {
      if (name != "ebpfos-pointer-register-state") return false;
      passes.addPass(PointerRegisterState()); return true;
    });
  }};
}
