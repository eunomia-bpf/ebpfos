// SPDX-License-Identifier: GPL-2.0
// Diagnostic extraction only: no Linux body or BPF instruction is rewritten.
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Transforms/IPO/ExtractGV.h"

#include <cstdlib>
#include <functional>
#include <vector>

using namespace llvm;

namespace {
class UnitPass : public PassInfoMixin<UnitPass> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &analyses) {
    const char *mode = std::getenv("F_COMPONENT_MODE");
    const char *name = std::getenv("F_COMPONENT_FUNCTION");
    if (!mode || !name) return PreservedAnalyses::all();
    bool closure = StringRef(mode) == "closure";
    if (!closure && StringRef(mode) != "function") {
      errs() << "F: unknown mode " << mode << '\n';
      return PreservedAnalyses::all();
    }
    Function *target = module.getFunction(name);
    if (!target || target->isDeclaration()) {
      errs() << "F: missing definition " << name << '\n';
      return PreservedAnalyses::all();
    }

    // Preserve the original body behind one global BPF subprogram. The
    // synthetic tracepoint is only a load trigger; its null arguments are
    // deliberately visible to the stock verifier and reported as such.
    target->setLinkage(GlobalValue::ExternalLinkage);
    target->removeFnAttr(Attribute::AlwaysInline);
    target->addFnAttr(Attribute::NoInline);
    LLVMContext &ctx = module.getContext();
    auto *entryTy = FunctionType::get(Type::getInt32Ty(ctx),
                                      {PointerType::get(ctx, 0)}, false);
    Function *entry = Function::Create(entryTy, GlobalValue::ExternalLinkage,
                                       "f_probe_entry", module);
    const char *entrySection = std::getenv("F_ENTRY_SECTION");
    entry->setSection(entrySection ? entrySection : "socket");
    entry->getArg(0)->setName("ctx");
    if (DISubprogram *original = target->getSubprogram()) {
      auto *integer = DIBasicType::get(ctx, dwarf::DW_TAG_base_type,
                                       "int", 32, 32, dwarf::DW_ATE_signed,
                                       DINode::FlagZero);
      auto *pointer = DIDerivedType::get(
          ctx, dwarf::DW_TAG_pointer_type, "", original->getFile(), 0,
          original->getScope(), nullptr, 64, 64, 0, std::nullopt,
          DINode::FlagZero);
      auto *signature = DISubroutineType::get(
          ctx, DINode::FlagZero, 0, MDTuple::get(ctx, {integer, pointer}));
      entry->setSubprogram(DISubprogram::getDistinct(
          ctx, original->getScope(), "f_probe_entry", "f_probe_entry",
          original->getFile(), original->getLine(), signature,
          original->getScopeLine(), nullptr, 0, 0, original->getFlags(),
          DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized,
          original->getUnit()));
      auto *parameter = DILocalVariable::get(
          ctx, entry->getSubprogram(), "ctx", original->getFile(),
          original->getLine(), pointer, 1, DINode::FlagZero, 0, nullptr);
      entry->getSubprogram()->replaceRetainedNodes(
          MDTuple::get(ctx, {parameter}));
    }
    BasicBlock *body = BasicBlock::Create(ctx, "entry", entry);
    IRBuilder<> builder(body);
    if (entry->getSubprogram())
      builder.SetCurrentDebugLocation(DILocation::get(
          ctx, entry->getSubprogram()->getLine(), 1, entry->getSubprogram()));
    SmallVector<Value *, 8> args;
    for (Argument &arg : target->args()) {
      if (arg.getType()->isPointerTy())
        args.push_back(ConstantPointerNull::get(cast<PointerType>(arg.getType())));
      else
        args.push_back(Constant::getNullValue(arg.getType()));
    }
    builder.CreateCall(target, args);
    builder.CreateRet(ConstantInt::get(Type::getInt32Ty(ctx), 0));

    Constant *licenseBytes = ConstantDataArray::getString(ctx, "GPL");
    auto *license = new GlobalVariable(
        module, licenseBytes->getType(), true, GlobalValue::ExternalLinkage,
        licenseBytes, "f_probe_license");
    license->setSection("license");

    SmallPtrSet<GlobalValue *, 32> seen;
    std::vector<GlobalValue *> keep;
    std::function<void(Value *)> visit = [&](Value *value) {
      value = value->stripPointerCasts();
      if (auto *global = dyn_cast<GlobalValue>(value)) {
        if (!seen.insert(global).second) return;
        if (auto *function = dyn_cast<Function>(global)) {
          if (function->isDeclaration()) return;
          if (function != target && function != entry && !closure) return;
          keep.push_back(function);
          for (Instruction &instruction : instructions(function))
            for (Value *operand : instruction.operands())
              if (isa<GlobalValue>(operand) || isa<Constant>(operand))
                visit(operand);
        } else if (auto *variable = dyn_cast<GlobalVariable>(global)) {
          keep.push_back(variable);
          if (variable->hasInitializer()) visit(variable->getInitializer());
        }
      } else if (auto *constant = dyn_cast<Constant>(value)) {
        for (Value *operand : constant->operands()) visit(operand);
      }
    };
    visit(entry);
    visit(license);
    errs() << "F: " << mode << ' ' << name << " retains " << keep.size()
           << " definitions\n";
    ExtractGVPass extract(keep, false, false);
    return extract.run(module, analyses);
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "f-function-units", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerOptimizerLastEPCallback(
                [](ModulePassManager &passes, OptimizationLevel) {
                  if (std::getenv("F_COMPONENT_MODE")) passes.addPass(UnitPass());
                });
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "f-unit") return false;
                  passes.addPass(UnitPass());
                  return true;
                });
          }};
}
