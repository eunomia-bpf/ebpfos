// SPDX-License-Identifier: GPL-2.0-only
// Carry LLVM-proven scalar bounds across private reloads and minimum distances.
#include "llvm/Analysis/CaptureTracking.h"
#include "llvm/Analysis/ConstantFolding.h"
#include "llvm/Analysis/LazyValueInfo.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <map>
#include <optional>
#include <vector>
using namespace llvm;
namespace {
// Unsigned subtraction from its own minimum is nonwrapping and no larger
// than the first operand. O2 may express the same operation as usub.sat.
Value *minimumBase(Value *value) {
  if (auto *call=dyn_cast<IntrinsicInst>(value))
    if (call->getIntrinsicID()==Intrinsic::usub_sat)return call->getArgOperand(0);
  auto *sub=dyn_cast<BinaryOperator>(value);
  if (!sub || sub->getOpcode()!=Instruction::Sub)return nullptr;
  auto *minimum=dyn_cast<IntrinsicInst>(sub->getOperand(1));
  if (!minimum || minimum->getIntrinsicID()!=Intrinsic::umin ||
      (minimum->getArgOperand(0)!=sub->getOperand(0) &&
       minimum->getArgOperand(1)!=sub->getOperand(0)))return nullptr;
  return sub->getOperand(0);
}
cl::opt<std::string> ProofOutput("private-scalar-proof-out", cl::desc("Diagnostic analysis-copy IR output"));
bool privateCallsOnly(Function &function) {
  if (!function.hasLocalLinkage()) return false;
  for (User *user : function.users()) {
    auto *call = dyn_cast<CallInst>(user);
    if (!call || call->getCalledFunction() != &function || call->isMustTailCall() ||
        call->getNumOperandBundles()) return false;
  }
  return !function.use_empty();
}
bool acyclic(Function &function, DenseMap<Function *, unsigned> &colors) {
  unsigned color = colors.lookup(&function);
  if (color) return color == 2;
  colors[&function] = 1;
  for (Instruction &instruction : instructions(function))
    if (auto *call = dyn_cast<CallBase>(&instruction))
      if (Function *callee = call->getCalledFunction())
        if (!callee->isDeclaration() && !acyclic(*callee, colors)) return false;
  colors[&function] = 2;
  return true;
}
bool containsUndefined(Value *value, SmallPtrSetImpl<Value *> &seen) {
  // Vector lane poison is not source data: broadcast idioms build a constant
  // vector from `insertelement <N x T> poison, x, 0` followed by a
  // `shufflevector` that erases the remaining lanes. Such a vector is fully
  // defined, so refuse only scalar undef/poison here.
  if (value->getType()->isVectorTy()) return false;
  if (isa<UndefValue>(value) || isa<PoisonValue>(value)) return true;
  if (!seen.insert(value).second) return false;
  if (auto *instruction = dyn_cast<Instruction>(value)) {
    if (isa<LoadInst>(instruction) ||
        (isa<CallBase>(instruction) && !isa<IntrinsicInst>(instruction))) return false;
    for (Value *operand : instruction->operands())
      if (containsUndefined(operand, seen)) return true;
  }
  return false;
}
// Variable comparisons can establish bounds that LVI's constant comparison
// transfer does not carry through an arithmetic producer and later PHI.
// Use LLVM ConstantRange regions and actual dominating source edges only.
ConstantRange guardedRange(Value *value, Instruction *context, LazyValueInfo &lvi,
                           DominatorTree &tree, SmallPtrSetImpl<Value *> &path) {
  unsigned width = value->getType()->getIntegerBitWidth();
  ConstantRange range = lvi.getConstantRange(value, context, false);
  if (!path.insert(value).second) return range;
  Instruction *point = context;
  if (auto *operation = dyn_cast<BinaryOperator>(value)) {
    if (operation->getOpcode() == Instruction::Add || operation->getOpcode() == Instruction::Sub)
      range = range.intersectWith(guardedRange(operation->getOperand(0), point, lvi, tree, path)
          .binaryOp(operation->getOpcode(), guardedRange(operation->getOperand(1), point, lvi, tree, path)));
  } else if (auto *cast = dyn_cast<CastInst>(value)) {
    if (cast->getOperand(0)->getType()->isIntegerTy())
      range = range.intersectWith(guardedRange(cast->getOperand(0), point, lvi, tree, path)
          .castOp(cast->getOpcode(), width));
  } else if (auto *phi = dyn_cast<PHINode>(value)) {
    ConstantRange inputs(width, false);
    for (unsigned i = 0; i < phi->getNumIncomingValues(); ++i)
      inputs = inputs.unionWith(guardedRange(phi->getIncomingValue(i),
          phi->getIncomingBlock(i)->getTerminator(), lvi, tree, path));
    range = range.intersectWith(inputs);
  }
  std::function<void(Value *, bool)> constrain = [&](Value *condition, bool truth) {
    if (auto *combination = dyn_cast<BinaryOperator>(condition)) {
      if ((combination->getOpcode() == Instruction::And && truth) ||
          (combination->getOpcode() == Instruction::Or && !truth)) {
        constrain(combination->getOperand(0), truth);
        constrain(combination->getOperand(1), truth);
      }
      return;
    }
    auto *comparison = dyn_cast<ICmpInst>(condition);
    if (!comparison || !comparison->getOperand(0)->getType()->isIntegerTy()) return;
    ICmpInst::Predicate predicate = comparison->getPredicate();
    if (!truth) predicate = ICmpInst::getInversePredicate(predicate);
    Value *other;
    if (comparison->getOperand(0) == value) other = comparison->getOperand(1);
    else if (comparison->getOperand(1) == value) {
      other = comparison->getOperand(0); predicate = ICmpInst::getSwappedPredicate(predicate);
    } else return;
    range = range.intersectWith(ConstantRange::makeAllowedICmpRegion(predicate,
        guardedRange(other, context, lvi, tree, path)));
  };
  for (BasicBlock &block : *context->getFunction()) {
    auto *branch = dyn_cast<BranchInst>(block.getTerminator());
    if (!branch || !branch->isConditional()) continue;
    for (unsigned index = 0; index < 2; ++index)
      if (tree.dominates(BasicBlockEdge(&block, branch->getSuccessor(index)), context->getParent()))
        constrain(branch->getCondition(), index == 0);
  }
  path.erase(value);
  return range;
}

// Evaluate an entire small, source-proved scalar domain, retaining repeated
// SSA operands and select conditions. Independent intervals lose correlations
// such as (x == 0 ? 4 : 2) | x for x in {0,1}. This is an exhaustive transfer,
// not input sampling: oversized/unsupported domains simply yield no fact.
struct FiniteFacts { APInt zero; uint64_t maximum; uint64_t combinations; };
std::optional<FiniteFacts> finiteFacts(Value *root, Instruction *context,
    LazyValueInfo &lvi, DominatorTree &tree) {
  SmallVector<Value *, 8> leaves;
  SmallPtrSet<Value *, 32> seen;
  std::function<bool(Value *)> collect = [&](Value *value) {
    if (isa<ConstantInt>(value)) return true;
    if (!value->getType()->isIntegerTy() || value->getType()->getIntegerBitWidth()>64 ||
        isa<UndefValue>(value) || isa<PoisonValue>(value)) return false;
    if (!seen.insert(value).second) return true;
    if (seen.size()>64) return false;
    auto *instruction=dyn_cast<Instruction>(value);
    bool pure=instruction && (isa<BinaryOperator>(instruction) || isa<ICmpInst>(instruction) ||
        isa<SelectInst>(instruction) ||
        (isa<CastInst>(instruction) && instruction->getOperand(0)->getType()->isIntegerTy()));
    if (pure) {
      for (Value *operand:instruction->operands()) if (!collect(operand)) return false;
    } else {
      // A PHI is one independent leaf, never unrolled or assigned a guessed
      // predecessor. Loads/calls retain LLVM's existing range at the observer.
      if (auto *argument=dyn_cast<Argument>(value))
        if (!argument->hasAttribute(Attribute::NoUndef)) return false;
      leaves.push_back(value);
    }
    return true;
  };
  if (!collect(root)) return std::nullopt;
  SmallVector<SmallVector<Constant *, 8>, 8> domains;
  uint64_t combinations=1;
  for (Value *leaf:leaves) {
    SmallPtrSet<Value *,32> path;
    auto range=guardedRange(leaf,context,lvi,tree,path);
    auto low=range.getUnsignedMin(), high=range.getUnsignedMax();
    if (range.isEmptySet() || (high-low).getZExtValue()>=64) return std::nullopt;
    auto known=computeKnownBits(leaf,context->getModule()->getDataLayout(),0,nullptr,context,&tree);
    domains.emplace_back();
    for (uint64_t n=0;n<=(high-low).getZExtValue();++n) {
      auto bits=low+n;
      if (!(bits & known.Zero).isZero() || (bits & known.One)!=known.One) continue;
      domains.back().push_back(ConstantInt::get(leaf->getType(),bits));
    }
    if (domains.back().empty() || combinations>4096/domains.back().size()) return std::nullopt;
    combinations*=domains.back().size();
  }
  DenseMap<Value *,Constant *> assigned;
  FiniteFacts facts{APInt::getAllOnes(root->getType()->getIntegerBitWidth()),0,combinations};
  std::function<Constant *(Value *,DenseMap<Value *,Constant *> &)> evaluate =
      [&](Value *value,DenseMap<Value *,Constant *> &cache)->Constant * {
    if (auto *constant=dyn_cast<ConstantInt>(value)) return constant;
    if (auto found=assigned.find(value);found!=assigned.end()) return found->second;
    if (auto found=cache.find(value);found!=cache.end()) return found->second;
    auto *instruction=cast<Instruction>(value);
    SmallVector<Constant *, 3> operands;
    for (Value *operand:instruction->operands()) {
      auto *folded=evaluate(operand,cache);
      if (!folded) return nullptr;
      operands.push_back(folded);
    }
    auto *folded=ConstantFoldInstOperands(instruction,operands,context->getModule()->getDataLayout());
    if (!isa_and_nonnull<ConstantInt>(folded)) return nullptr;
    cache[value]=folded;
    return folded;
  };
  std::function<bool(unsigned)> visit = [&](unsigned depth) {
    if (depth<leaves.size()) {
      for (Constant *value:domains[depth]) {
        assigned[leaves[depth]]=value;
        if (!visit(depth+1)) return false;
      }
      return true;
    }
    DenseMap<Value *,Constant *> cache;
    auto *folded=dyn_cast_or_null<ConstantInt>(evaluate(root,cache));
    if (!folded) return false;
    facts.zero &= ~folded->getValue();
    facts.maximum=std::max(facts.maximum,folded->getZExtValue());
    return true;
  };
  if (!visit(0)) return std::nullopt;
  return facts;
}

// Recover coupled unsigned bounds such as base + start <= base + size,
// where the source established start <= end <= size and size = N - base.
// Affine expressions describe mathematical integers only when LLVM ranges
// prove that every expanded operation is nonwrapping. Unsupported expressions
// remain independent variables; cancelling them still preserves correlation.
struct Affine {
  int64_t constant = 0;
  std::map<Value *, int64_t> terms;
  bool valid = true;
  bool operator==(const Affine &other) const {
    return valid && other.valid && constant == other.constant && terms == other.terms;
  }
};
Affine combine(Affine left, const Affine &right, int sign = 1) {
  if (!left.valid || !right.valid) return Affine{0, {}, false};
  if (right.constant == INT64_MIN || __builtin_add_overflow(left.constant, sign * right.constant, &left.constant))
    return Affine{0, {}, false};
  for (auto [value, coefficient] : right.terms) {
    if (coefficient == INT64_MIN || __builtin_add_overflow(left.terms[value], sign * coefficient, &left.terms[value]))
      return Affine{0, {}, false};
    if (!left.terms[value]) left.terms.erase(value);
  }
  return left;
}
struct CoupledBounds {
  Instruction *context;
  LazyValueInfo &lvi;
  DominatorTree &tree;
  SmallPtrSet<Value *, 32> active;
  ConstantRange range(Value *value) {
    SmallPtrSet<Value *, 32> path;
    return guardedRange(value, context, lvi, tree, path);
  }
  std::optional<bool> truth(Value *value) {
    if (auto *constant = dyn_cast_or_null<ConstantInt>(lvi.getConstant(value, context)))
      return !constant->isZero();
    std::optional<bool> result;
    std::function<void(Value *, bool)> visit = [&](Value *condition, bool edge) {
      if (condition == value) result = edge;
      if (auto *op = dyn_cast<BinaryOperator>(condition))
        if ((op->getOpcode() == Instruction::And && edge) ||
            (op->getOpcode() == Instruction::Or && !edge)) {
          visit(op->getOperand(0), edge); visit(op->getOperand(1), edge);
        }
    };
    for (BasicBlock &block : *context->getFunction())
      if (auto *branch = dyn_cast<BranchInst>(block.getTerminator()))
        if (branch->isConditional())
          for (unsigned i = 0; i < 2; ++i)
            if (tree.dominates(BasicBlockEdge(&block, branch->getSuccessor(i)), context->getParent()))
              visit(branch->getCondition(), i == 0);
    return result;
  }
  Affine expression(Value *value, uint64_t mask = UINT64_MAX) {
    unsigned width = value->getType()->getIntegerBitWidth();
    auto unknown = [&] { return Affine{0, {{value, 1}}}; };
    if (width > 64 || !active.insert(value).second) return Affine{0, {}, false};
    auto finish = [&](Affine result) { active.erase(value); return result; };
    mask &= APInt::getLowBitsSet(64, width).getZExtValue();
    if (auto *constant = dyn_cast<ConstantInt>(value)) {
      uint64_t bits = constant->getZExtValue() & mask;
      if (bits <= INT64_MAX) return finish(Affine{int64_t(bits), {}});
      return finish(unknown());
    }
    auto bounds = range(value);
    bool identity = (bounds.getUnsignedMax().getZExtValue() & ~mask) == 0;
    // Interval maxima alone don't imply arbitrary interior zero bits. Here
    // a mask is redundant only when it retains the whole low-bit interval.
    identity &= (mask & (mask + 1)) == 0;
    if (auto *cast = dyn_cast<CastInst>(value)) {
      Value *input = cast->getOperand(0);
      if (input->getType()->isIntegerTy() && input->getType()->getIntegerBitWidth() <= 64 &&
          (cast->getOpcode() == Instruction::ZExt ||
           (cast->getOpcode() == Instruction::Trunc &&
            range(input).getUnsignedMax().getActiveBits() <= width)))
        return finish(expression(input, mask));
    }
    if (auto *select = dyn_cast<SelectInst>(value)) {
      if (auto known = truth(select->getCondition()))
        return finish(expression(select->getOperand(*known ? 1 : 2), mask));
      auto left = expression(select->getTrueValue(), mask);
      auto right = expression(select->getFalseValue(), mask);
      if (left == right) return finish(left);
    }
    if (auto *phi = dyn_cast<PHINode>(value)) {
      std::optional<Affine> common;
      for (Value *input : phi->incoming_values()) {
        auto next = expression(input, mask);
        if (common && !(*common == next)) return finish(identity ? unknown() : Affine{0, {}, false});
        common = next;
      }
      if (common) return finish(*common);
    }
    if (auto *op = dyn_cast<BinaryOperator>(value)) {
      if (auto *constant = dyn_cast<ConstantInt>(op->getOperand(1))) {
        if (op->getOpcode() == Instruction::And) {
          auto input = expression(op->getOperand(0), mask & constant->getZExtValue());
          return finish(input.valid ? input : (identity ? unknown() : Affine{0, {}, false}));
        }
        if (op->getOpcode() == Instruction::Or && !(mask & constant->getZExtValue()))
          return finish(expression(op->getOperand(0), mask));
      }
      if (identity && (op->getOpcode() == Instruction::Add || op->getOpcode() == Instruction::Sub)) {
        auto leftRange = range(op->getOperand(0)), rightRange = range(op->getOperand(1));
        APInt leftMax = leftRange.getUnsignedMax().zext(128);
        APInt rightMax = rightRange.getUnsignedMax().zext(128);
        bool nonwrapping = op->getOpcode() == Instruction::Add ?
            (leftMax + rightMax).getActiveBits() <= width :
            leftRange.getUnsignedMin().uge(rightRange.getUnsignedMax());
        if (nonwrapping && leftMax.ule(INT64_MAX / 4) && rightMax.ule(INT64_MAX / 4))
          return finish(combine(expression(op->getOperand(0)), expression(op->getOperand(1)),
                                op->getOpcode() == Instruction::Add ? 1 : -1));
      }
    }
    return finish(identity ? unknown() : Affine{0, {}, false});
  }
  uint64_t maximum(const Affine &expression) {
    if (!expression.valid) return UINT64_MAX;
    APInt sum(128, expression.constant, true);
    for (auto [value, coefficient] : expression.terms) {
      auto bounds = range(value);
      uint64_t extreme = (coefficient < 0 ? bounds.getUnsignedMin() : bounds.getUnsignedMax()).getZExtValue();
      bool overflow = false;
      auto term = APInt(128, extreme).smul_ov(APInt(128, coefficient, true), overflow);
      if (overflow) return UINT64_MAX;
      sum = sum.sadd_ov(term, overflow);
      if (overflow) return UINT64_MAX;
    }
    if (sum.isNegative() || sum.getActiveBits() > 63) return UINT64_MAX;
    return sum.getZExtValue();
  }
  uint64_t sumMaximum(Value *left, Value *right) {
    auto base = expression(left), target = expression(right);
    uint64_t result = maximum(combine(base, target));
    std::vector<Affine> candidates{target};
    // Each comparison used here comes from an actual dominating source edge.
    std::vector<std::pair<Affine, Affine>> relations;
    std::function<void(Value *, bool)> collect = [&](Value *condition, bool truth) {
      if (auto *op = dyn_cast<BinaryOperator>(condition)) {
        if ((op->getOpcode() == Instruction::And && truth) ||
            (op->getOpcode() == Instruction::Or && !truth)) {
          collect(op->getOperand(0), truth); collect(op->getOperand(1), truth);
        }
      } else if (auto *compare = dyn_cast<ICmpInst>(condition)) {
        auto predicate = truth ? compare->getPredicate() : ICmpInst::getInversePredicate(compare->getPredicate());
        Value *a = compare->getOperand(0), *b = compare->getOperand(1);
        if (!a->getType()->isIntegerTy()) return;
        if (predicate == ICmpInst::ICMP_UGE || predicate == ICmpInst::ICMP_UGT) {
          std::swap(a, b); predicate = ICmpInst::getSwappedPredicate(predicate);
        }
        if (predicate == ICmpInst::ICMP_ULE || predicate == ICmpInst::ICMP_ULT ||
            predicate == ICmpInst::ICMP_EQ)
          relations.emplace_back(expression(a), expression(b));
      }
    };
    for (BasicBlock &block : *context->getFunction())
      if (auto *branch = dyn_cast<BranchInst>(block.getTerminator()))
        if (branch->isConditional())
          for (unsigned i = 0; i < 2; ++i)
            if (tree.dominates(BasicBlockEdge(&block, branch->getSuccessor(i)), context->getParent()))
              collect(branch->getCondition(), i == 0);
    for (size_t i = 0; i < candidates.size(); ++i)
      for (const auto &[a, b] : relations)
        if (candidates[i] == a && std::find(candidates.begin(), candidates.end(), b) == candidates.end()) {
          candidates.push_back(b);
          result = std::min(result, maximum(combine(base, b)));
        }
    return result;
  }
};
// Traverse promoted producers at their defining/incoming edge, retaining
// source comparisons before a later PHI merges the adjusted and old values.
uint64_t coupledMaximum(Value *value, Instruction *context, LazyValueInfo &lvi,
                        DominatorTree &tree, SmallPtrSetImpl<Value *> &path) {
  SmallPtrSet<Value *, 32> rangePath;
  uint64_t result = guardedRange(value, context, lvi, tree, rangePath).getUnsignedMax().getZExtValue();
  auto known=computeKnownBits(value,context->getModule()->getDataLayout(),0,nullptr,context,&tree);
  result=std::min(result,(~known.Zero).getZExtValue());
  if (!path.insert(value).second) return result;
  if (auto *minimum=dyn_cast<IntrinsicInst>(value))
    if (minimum->getIntrinsicID()==Intrinsic::umin)
      for (Value *operand:minimum->args())
        result=std::min(result,coupledMaximum(operand,context,lvi,tree,path));
  if (Value *base=minimumBase(value))
    result=std::min(result,coupledMaximum(base,context,lvi,tree,path));
  if (auto *cast = dyn_cast<CastInst>(value)) {
    if (cast->getOpcode() == Instruction::ZExt)
      result = std::min(result, coupledMaximum(cast->getOperand(0), context, lvi, tree, path));
  } else if (auto *phi = dyn_cast<PHINode>(value)) {
    uint64_t maximum = 0;
    for (unsigned i = 0; i < phi->getNumIncomingValues(); ++i)
      maximum = std::max(maximum, coupledMaximum(phi->getIncomingValue(i),
          phi->getIncomingBlock(i)->getTerminator(), lvi, tree, path));
    result = std::min(result, maximum);
  } else if (auto *op = dyn_cast<BinaryOperator>(value)) {
    if (op->getOpcode() == Instruction::Add) {
      CoupledBounds bounds{context, lvi, tree, {}};
      result = std::min(result, std::min(bounds.sumMaximum(op->getOperand(0), op->getOperand(1)),
                                       bounds.sumMaximum(op->getOperand(1), op->getOperand(0))));
    }
  }
  path.erase(value);
  return result;
}
struct PrivateScalarRanges : PassInfoMixin<PrivateScalarRanges> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    DenseMap<Function *, unsigned> colors;
    for (Function &function : module)
      if (!function.isDeclaration() && !acyclic(function, colors)) {
        errs() << "private_scalar_ranges excluded=recursive_call_graph\n";
        return PreservedAnalyses::all();
      }
    // InlineFunction itself can simplify undef-producing arithmetic before a
    // promoted observer sees it. Refuse every affected source caller context
    // before cloning/inlining. Debug-only undef is not executable source data.
    SmallPtrSet<Function *,32> undefinedContexts;
    for (Function &function:module)
      for (Instruction &instruction:instructions(function)) {
        if (isa<DbgInfoIntrinsic>(instruction)) continue;
        SmallPtrSet<Value *,32> seen;
        if (llvm::any_of(instruction.operands(),[&](Value *operand) {
              return containsUndefined(operand,seen);
            }))undefinedContexts.insert(&function);
      }
    bool taintChanged=true;
    while (taintChanged) {
      taintChanged=false;
      for (Function &function:module)
        for (Instruction &instruction:instructions(function))
          if (auto *call=dyn_cast<CallBase>(&instruction))
            if (auto *callee=call->getCalledFunction())
              if (!callee->isDeclaration() &&
                  (undefinedContexts.contains(&function) || undefinedContexts.contains(callee))) {
                taintChanged |= undefinedContexts.insert(&function).second;
                taintChanged |= undefinedContexts.insert(callee).second;
              }
    }
    SmallVector<Instruction *, 32> loads;
    for (Function &function : module) {
      if (!privateCallsOnly(function)) continue;
      if (undefinedContexts.contains(&function)) {
        errs()<<"private_scalar_ranges excluded_undefined_context="<<function.getName()<<'\n';
        continue;
      }
      for (Instruction &instruction : instructions(function))
        if (instruction.getType()->isIntegerTy() && instruction.getType()->getIntegerBitWidth()<=64) {
          auto *load=dyn_cast<LoadInst>(&instruction);
          SmallPtrSet<Value *,32> seen;
          if ((load && load->isSimple()) ||
              (minimumBase(&instruction) && !containsUndefined(&instruction,seen)))loads.push_back(&instruction);
        }
    }
    if (loads.empty()) return PreservedAnalyses::all();
    ValueToValueMapTy mapping;
    auto proof = CloneModule(module, mapping);
    auto *marker = Function::Create(FunctionType::get(Type::getVoidTy(module.getContext()),
        {Type::getInt64Ty(module.getContext()), Type::getInt64Ty(module.getContext())}, false),
        GlobalValue::ExternalLinkage, "__scalar_proof_observe", *proof);
    marker->setMemoryEffects(MemoryEffects::inaccessibleMemOnly(ModRefInfo::ModRef));
    marker->addFnAttr(Attribute::NoUnwind);
    marker->addFnAttr(Attribute::WillReturn);
    for (unsigned id = 0; id < loads.size(); ++id) {
      auto *load = cast<Instruction>(mapping[loads[id]]);
      IRBuilder<> builder(load->getNextNode());
      builder.CreateCall(marker, {builder.getInt64(id),
          builder.CreateZExtOrTrunc(load, builder.getInt64Ty())});
    }
    // Inline in the disposable analysis copy only. No source body, ABI,
    // access width or volatile instruction in the emitted module is changed.
    bool changed = true;
    while (changed) {
      changed = false;
      SmallVector<CallInst *, 32> calls;
      for (Function &function : *proof)
        for (Instruction &instruction : instructions(function))
          if (auto *call = dyn_cast<CallInst>(&instruction))
            if (Function *callee = call->getCalledFunction())
              if (!callee->isDeclaration() && privateCallsOnly(*callee)) calls.push_back(call);
      for (CallInst *call : calls) {
        InlineFunctionInfo info;
        if (InlineFunction(*call, info).isSuccess()) changed = true;
      }
    }
    PassBuilder builder;
    LoopAnalysisManager loops;
    FunctionAnalysisManager functions;
    CGSCCAnalysisManager scc;
    ModuleAnalysisManager modules;
    builder.registerModuleAnalyses(modules);
    builder.registerCGSCCAnalyses(scc);
    builder.registerFunctionAnalyses(functions);
    builder.registerLoopAnalyses(loops);
    builder.crossRegisterProxies(loops, functions, scc, modules);
    auto pipeline = [&](StringRef text) {
      ModulePassManager passes;
      if (auto error = builder.parsePassPipeline(passes, text))
        report_fatal_error(Twine(toString(std::move(error))));
      passes.run(*proof, modules);
    };
    pipeline("function(instcombine),globaldce");
    // A volatile read of unescaped ordinary private RAM cannot change the
    // slot. Relax it only in this analysis copy so LLVM can promote the slot.
    // Public/escaping RAM, stores, atomics and emitted observations stay intact.
    DenseMap<AllocaInst *, SmallVector<LoadInst *, 8>> observations;
    for (Function &function : *proof)
      for (Instruction &instruction : instructions(function))
        if (auto *load = dyn_cast<LoadInst>(&instruction))
          if (load->isVolatile() && !load->isAtomic())
            if (auto *allocation = dyn_cast<AllocaInst>(getUnderlyingObject(load->getPointerOperand())))
              observations[allocation].push_back(load);
    // CaptureTracking conservatively treats a volatile load's address as
    // escaping. Discount these private-RAM observations while checking every
    // other use; restore them if another use can actually expose the address.
    for (auto &group : observations) {
      for (LoadInst *load : group.second) load->setVolatile(false);
      if (PointerMayBeCaptured(group.first, true, true))
        for (LoadInst *load : group.second) load->setVolatile(true);
    }
    modules.invalidate(*proof, PreservedAnalyses::none());
    pipeline("function(sroa)");
    SmallVector<bool, 32> undefined(loads.size(), false);
    for (Function &function : *proof)
      for (Instruction &instruction : instructions(function))
        if (auto *call = dyn_cast<CallInst>(&instruction))
          if (call->getCalledFunction() == marker) {
            unsigned id = cast<ConstantInt>(call->getArgOperand(0))->getZExtValue();
            SmallPtrSet<Value *, 32> seen;
            undefined[id] = undefined[id] || containsUndefined(call->getArgOperand(1), seen);
          }
    pipeline("default<O2>,verify");
    if (!ProofOutput.empty()) {
      std::error_code error;
      raw_fd_ostream output(ProofOutput, error, sys::fs::OF_None);
      if (error) report_fatal_error(Twine(error.message()));
      proof->print(output, nullptr);
    }
    SmallVector<APInt, 32> zeros;
    SmallVector<unsigned, 32> contexts(loads.size(), 0);
    SmallVector<uint64_t, 32> maxima(loads.size(), 0);
    for (Instruction *load : loads) zeros.push_back(APInt::getAllOnes(load->getType()->getIntegerBitWidth()));
    for (Function &function : *proof) {
      if (function.isDeclaration()) continue;
      auto &lvi = functions.getResult<LazyValueAnalysis>(function);
      auto &dt = functions.getResult<DominatorTreeAnalysis>(function);
      auto &assumptions = functions.getResult<AssumptionAnalysis>(function);
      for (Instruction &instruction : instructions(function))
        if (auto *call = dyn_cast<CallInst>(&instruction))
          if (call->getCalledFunction() == marker) {
            unsigned id = cast<ConstantInt>(call->getArgOperand(0))->getZExtValue();
            Value *value = call->getArgOperand(1);
            KnownBits known = computeKnownBits(value, proof->getDataLayout(), 0,
                                                &assumptions, call, &dt);
            SmallPtrSet<Value *, 32> path;
            auto range = guardedRange(value, call, lvi, dt, path);
            known.Zero |= APInt::getHighBitsSet(64, range.getUnsignedMax().countLeadingZeros());
            SmallPtrSet<Value *, 32> coupledPath;
            uint64_t maximum=coupledMaximum(value,call,lvi,dt,coupledPath);
            if (auto finite=finiteFacts(value,call,lvi,dt)) {
              if ((finite->zero & ~known.Zero)!=0 || finite->maximum<maximum)
                errs()<<"private_scalar_finite "<<loads[id]->getFunction()->getName()
                      <<" combinations="<<finite->combinations<<" maximum="<<finite->maximum<<'\n';
              known.Zero |= finite->zero;
              maximum=std::min(maximum,finite->maximum);
            }
            maxima[id] = std::max(maxima[id],maximum);
            if (!isa<LoadInst>(loads[id]))
              known.Zero |= APInt::getHighBitsSet(64,APInt(64,maximum).countLeadingZeros());
            zeros[id] &= known.Zero.trunc(zeros[id].getBitWidth());
            ++contexts[id];
          }
    }
    unsigned recovered = 0;
    for (unsigned id = 0; id < loads.size(); ++id) {
      if (!isa<LoadInst>(loads[id]))
        errs()<<"minimum_distance "<<loads[id]->getFunction()->getName()<<" zero="<<zeros[id]
              <<" maximum="<<maxima[id]<<" undefined="<<undefined[id]<<" contexts="<<contexts[id]<<'\n';
      if (!contexts[id] || undefined[id] || zeros[id].isAllOnes()) continue;
      bool exact = !zeros[id].isZero() && maxima[id] < (~zeros[id]).getZExtValue();
      if (!exact && zeros[id].isZero()) continue;
      Instruction *load = loads[id];
      bool existing = llvm::any_of(load->users(), [&](User *user) {
        auto *operation = dyn_cast<BinaryOperator>(user);
        auto *constant = operation ? dyn_cast<ConstantInt>(operation->getOperand(1)) : nullptr;
        return operation && operation->getOperand(0) == load && constant &&
            ((exact && operation->getOpcode() == Instruction::URem && constant->getZExtValue() == maxima[id] + 1) ||
             (!exact && operation->getOpcode() == Instruction::And && constant->getValue() == ~zeros[id]) ||
             (operation->getOpcode() == Instruction::URem && !constant->isZero() &&
              constant->getValue().ule((~zeros[id]) + 1)));
      });
      if (existing) continue;
      IRBuilder<> emit(load->getNextNode());
      emit.SetCurrentDebugLocation(load->getDebugLoc());
      auto *mask = cast<Instruction>(exact ?
          emit.CreateURem(load, ConstantInt::get(load->getType(), maxima[id] + 1), "private.scalar.range") :
          emit.CreateAnd(load, ConstantInt::get(load->getType(), ~zeros[id]), "private.scalar.bits"));
      load->replaceAllUsesWith(mask);
      mask->setOperand(0, load);
      errs() << "private_scalar_range " << load->getFunction()->getName()
             << " zero=" << zeros[id] << " maximum=" << maxima[id] << " contexts=" << contexts[id] << '\n';
      ++recovered;
    }
    errs() << "private_scalar_ranges recovered=" << recovered << '\n';
    return recovered ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "private-scalar-ranges", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &passes,
          ArrayRef<PassBuilder::PipelineElement>) {
        if (name != "ebpfos-private-scalar-ranges") return false;
        passes.addPass(PrivateScalarRanges()); return true;
      });
    }};
}
