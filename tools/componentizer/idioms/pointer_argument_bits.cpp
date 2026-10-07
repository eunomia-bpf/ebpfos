// SPDX-License-Identifier: GPL-2.0-only
// Move exact address projections to proved scalar expressions at private calls.
#include "llvm/Transforms/Utils/Local.h"
#include "private_tag_facts.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
namespace {
struct PointerArgumentBits : PassInfoMixin<PointerArgumentBits> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const auto &layout = module.getDataLayout();
    SmallVector<Function *> functions;
    for (auto &function : module) if (!function.isDeclaration()) functions.push_back(&function);
    bool changed = false;
    for (auto *function : functions) {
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
      SmallVector<std::shared_ptr<ebpfos::TagExpression>> facts;
      for (auto *call : calls) {
        SmallPtrSet<Value *, 16> path;
        auto fact = ebpfos::tagExpression(call->getArgOperand(argument->getArgNo()), mask, layout, path);
        if (!fact) { unsupported = true; break; }
        facts.push_back(fact);
      }
      if (unsupported) continue;
      SmallVector<Type *> parameters(function->getFunctionType()->params());
      parameters.push_back(Type::getInt64Ty(module.getContext()));
      auto *replacement = Function::Create(FunctionType::get(function->getReturnType(), parameters, false),
                                           function->getLinkage(), "", module);
      replacement->copyAttributesFrom(function);
      ValueToValueMapTy mapping;
      for (auto &old : function->args()) {
        auto *copy = replacement->getArg(old.getArgNo()); copy->setName(old.getName()); mapping[&old] = copy;
      }
      auto *projection = replacement->getArg(function->arg_size()); projection->setName("address_low_bits");
      SmallVector<ReturnInst *> returns;
      CloneFunctionInto(replacement, function, mapping, CloneFunctionChangeType::LocalChangesOnly, returns);
      ebpfos::appendTagDebugType(*replacement, false);
      for (auto site : sites) {
        auto *copy = cast<Instruction>(mapping[site.instruction]);
        IRBuilder<> builder(copy); builder.SetCurrentDebugLocation(copy->getDebugLoc());
        Value *bits = isa<TruncInst>(site.instruction)
            ? builder.CreateTrunc(projection, copy->getType())
            : builder.CreateAnd(projection, ConstantInt::get(module.getContext(), site.mask));
        copy->replaceAllUsesWith(bits); copy->eraseFromParent();
      }
      for (unsigned i = 0; i < calls.size(); ++i) {
        auto *call = calls[i];
        SmallVector<Value *> values(call->args());
        values.push_back(ebpfos::emitTagExpression(facts[i], call));
        IRBuilder<> builder(call); builder.SetCurrentDebugLocation(call->getDebugLoc());
        auto *updated = builder.CreateCall(replacement, values);
        updated->setCallingConv(call->getCallingConv()); updated->setAttributes(call->getAttributes());
        updated->setTailCallKind(call->getTailCallKind());
        call->replaceAllUsesWith(updated); call->eraseFromParent();
      }
      replacement->takeName(function); function->eraseFromParent(); changed = true;
      errs() << "pointer_argument_bits " << replacement->getName() << " mask=" << mask
             << " callers=" << calls.size() << '\n';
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
