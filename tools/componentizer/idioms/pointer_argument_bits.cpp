// SPDX-License-Identifier: GPL-2.0-only
// Move exact address projections to proved scalar expressions at private calls.
#include "llvm/Transforms/Utils/Local.h"
#include "private_tag_facts.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
namespace {
// Plan the complete private caller graph before changing any signature. An
// identity-forwarded pointer parameter carries the same projection only when
// every path to it ultimately has an existing scalar/alignment proof.
struct ProjectionPlan {
  Function *original;
  unsigned parameter;
  bool complete = false;
  Function *replacement = nullptr;
  Argument *projection = nullptr;
  ValueToValueMapTy mapping;
  struct Input {
    CallInst *call;
    std::shared_ptr<ebpfos::TagExpression> fact;
    ProjectionPlan *forwarded = nullptr;
    Value *value = nullptr;
  };
  SmallVector<Input> inputs;
  ProjectionPlan(Function *function, unsigned parameter)
      : original(function), parameter(parameter) {}
};
struct ProjectionGraph {
  const DataLayout &layout;
  APInt mask;
  SmallVector<std::unique_ptr<ProjectionPlan>> plans;
  DenseMap<Function *, ProjectionPlan *> byFunction;
  ProjectionGraph(const DataLayout &layout, const APInt &mask) : layout(layout), mask(mask) {}
  bool require(Function *function, unsigned parameter) {
    if (auto found = byFunction.find(function); found != byFunction.end())
      return found->second->complete && found->second->parameter == parameter;
    if (function->isDeclaration() || !function->hasLocalLinkage() ||
        function->isVarArg() || function->arg_size() >= 5) return false;
    auto *type = function->getArg(parameter)->getType();
    if (!type->isPointerTy() || layout.isNonIntegralPointerType(type) ||
        layout.getPointerTypeSizeInBits(type) != 64 ||
        layout.getIndexTypeSizeInBits(type) != 64) return false;
    auto plan = std::make_unique<ProjectionPlan>(function, parameter);
    auto *current = plan.get();
    plans.push_back(std::move(plan)); byFunction[function] = current;
    for (User *user : function->users()) {
      auto *call = dyn_cast<CallInst>(user);
      if (!call || call->getCalledFunction() != function || call->isMustTailCall() ||
          call->hasOperandBundles() || call->getFunction() == function) return false;
      SmallPtrSet<Value *, 16> path;
      auto fact = ebpfos::tagExpression(call->getArgOperand(parameter), mask, layout, path);
      ProjectionPlan *forwarded = nullptr;
      if (!fact) {
        auto *argument = dyn_cast<Argument>(call->getArgOperand(parameter));
        if (!argument || argument->getParent() != call->getFunction() ||
            !require(argument->getParent(), argument->getArgNo())) return false;
        forwarded = byFunction.lookup(argument->getParent());
      }
      current->inputs.push_back({call, fact, forwarded});
    }
    if (current->inputs.empty()) return false;
    current->complete = true; return true;
  }
  void clone(Module &module) {
    // Materialize established facts in the original callers before cloning,
    // so expressions referring to their local SSA values are remapped too.
    for (auto &plan : plans) for (auto &input : plan->inputs)
      if (input.fact) input.value = ebpfos::emitTagExpression(input.fact, input.call);
    for (auto &plan : plans) {
      auto *function = plan->original;
      SmallVector<Type *> parameters(function->getFunctionType()->params());
      parameters.push_back(Type::getInt64Ty(module.getContext()));
      plan->replacement = Function::Create(FunctionType::get(function->getReturnType(), parameters, false),
                                            function->getLinkage(), "", module);
      plan->replacement->copyAttributesFrom(function);
      for (auto &old : function->args()) {
        auto *copy = plan->replacement->getArg(old.getArgNo());
        copy->setName(old.getName()); plan->mapping[&old] = copy;
      }
      plan->projection = plan->replacement->getArg(function->arg_size());
      plan->projection->setName("address_low_bits");
      SmallVector<ReturnInst *> returns;
      CloneFunctionInto(plan->replacement, function, plan->mapping,
                        CloneFunctionChangeType::LocalChangesOnly, returns);
      ebpfos::appendTagDebugType(*plan->replacement, false);
    }
  }
  void rewriteCalls() {
    for (auto &plan : plans) for (auto &input : plan->inputs) {
      auto *caller = byFunction.lookup(input.call->getFunction());
      auto *call = caller ? cast<CallInst>(caller->mapping[input.call]) : input.call;
      Value *value = input.forwarded ? input.forwarded->projection : input.value;
      if (caller && !input.forwarded) value = MapValue(value, caller->mapping);
      SmallVector<Value *> values(call->args()); values.push_back(value);
      IRBuilder<> builder(call); builder.SetCurrentDebugLocation(call->getDebugLoc());
      auto *updated = builder.CreateCall(plan->replacement, values);
      updated->setCallingConv(call->getCallingConv()); updated->setAttributes(call->getAttributes());
      updated->setTailCallKind(call->getTailCallKind());
      call->replaceAllUsesWith(updated); call->eraseFromParent();
    }
    // Old caller bodies still contain old calls; discard all of those bodies
    // before removing any declaration. Only the new linked graph remains.
    for (auto &plan : plans) plan->original->deleteBody();
    for (auto &plan : plans) {
      plan->replacement->takeName(plan->original);
      errs() << "pointer_argument_bits " << plan->replacement->getName()
             << " mask=" << mask << " callers=" << plan->inputs.size() << '\n';
      plan->original->eraseFromParent();
    }
  }
};
struct PointerArgumentBits : PassInfoMixin<PointerArgumentBits> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const auto &layout = module.getDataLayout();
    SmallVector<std::string> functions;
    for (auto &function : module) if (!function.isDeclaration()) functions.push_back(function.getName().str());
    bool changed = false;
    for (auto &name : functions) {
      auto *function = module.getFunction(name);
      // All callers must be available and rewritten. Keep the ordinary BPF
      // five-register ABI; do not alter externally visible entry signatures.
      if (!function->hasLocalLinkage() || function->isVarArg() || function->arg_size() >= 5) continue;
      SmallVector<CallInst *> calls;
      bool unsupported = false;
      for (User *user : function->users()) {
        auto *call = dyn_cast<CallInst>(user);
        if (!call || call->getCalledFunction() != function || call->isMustTailCall() ||
            call->hasOperandBundles() || call->getFunction() == function) { unsupported = true; break; }
        calls.push_back(call);
      }
      if (unsupported || calls.empty()) continue;
      // One pointer argument per rewrite. Nested proper masks share the
      // largest exact projection. A later pipeline invocation can do another.
      Argument *argument = nullptr;
      APInt mask(64, 0);
      struct Site { Instruction *instruction; APInt mask; };
      SmallVector<Site> sites;
      for (auto &inst : instructions(*function)) {
        auto *binary = dyn_cast<BinaryOperator>(&inst);
        PtrToIntInst *integer = nullptr;
        APInt bits(64, 0);
        if (binary && binary->getOpcode() == Instruction::And && binary->getType()->isIntegerTy(64)) {
          integer = dyn_cast<PtrToIntInst>(binary->getOperand(0));
          auto *constant = dyn_cast<ConstantInt>(binary->getOperand(1));
          if (!integer || !constant) {
            integer = dyn_cast<PtrToIntInst>(binary->getOperand(1));
            constant = dyn_cast<ConstantInt>(binary->getOperand(0));
          }
          if (!integer || !constant) continue;
          bits = constant->getValue();
        } else if (auto *truncation = dyn_cast<TruncInst>(&inst)) {
          integer = dyn_cast<PtrToIntInst>(truncation->getOperand(0));
          unsigned width = truncation->getType()->getIntegerBitWidth();
          if (!integer || !integer->getType()->isIntegerTy(64) || width >= 64) continue;
          bits = APInt::getLowBitsSet(64, width);
        } else {
          continue;
        }
        auto *candidate = dyn_cast<Argument>(integer->getPointerOperand());
        if (!candidate || candidate->getParent() != function ||
            (argument && argument != candidate) || layout.isNonIntegralPointerType(candidate->getType()) ||
            layout.getPointerTypeSizeInBits(candidate->getType()) != 64 ||
            layout.getIndexTypeSizeInBits(candidate->getType()) != 64) continue;
        if (bits.isZero() || bits.isAllOnes() || !bits.isMask()) continue;
        argument = candidate; mask = mask.ugt(bits) ? mask : bits; sites.push_back({&inst, bits});
      }
      if (sites.empty()) continue;
      ProjectionGraph graph(layout, mask);
      if (!graph.require(function, argument->getArgNo())) continue;
      graph.clone(module);
      auto *plan = graph.byFunction.lookup(function);
      auto *projection = plan->projection;
      for (auto site : sites) {
        auto *copy = cast<Instruction>(plan->mapping[site.instruction]);
        IRBuilder<> builder(copy); builder.SetCurrentDebugLocation(copy->getDebugLoc());
        Value *bits = isa<TruncInst>(site.instruction)
            ? builder.CreateTrunc(projection, copy->getType())
            : builder.CreateAnd(projection, ConstantInt::get(module.getContext(), site.mask));
        copy->replaceAllUsesWith(bits); copy->eraseFromParent();
      }
      graph.rewriteCalls(); changed = true;
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "pointer-argument-bits", LLVM_VERSION_STRING, [](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &passes, ArrayRef<PassBuilder::PipelineElement>) {
      if (name != "ebpfos-pointer-argument-bits") return false;
      passes.addPass(PointerArgumentBits()); return true;
    });
  }};
}
