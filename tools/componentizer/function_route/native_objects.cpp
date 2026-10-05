// SPDX-License-Identifier: GPL-2.0-only
// Bind externally linked native aggregate objects through typed L1 entries.
#include "llvm/IR/IRBuilder.h"
#include "llvm/ADT/StringExtras.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/ReplaceConstant.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/raw_ostream.h"

using namespace llvm;

static bool identifier(StringRef name) {
  if (name.empty() || !(isAlpha(name.front()) || name.front() == '_')) return false;
  return llvm::all_of(name, [](char c) { return isAlnum(c) || c == '_'; });
}

struct NativeObjects : PassInfoMixin<NativeObjects> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    json::Array bindings;
    SmallVector<GlobalVariable *> bound;
    bool changed = false;
    for (GlobalVariable &global : module.globals()) {
      auto *type = dyn_cast<StructType>(global.getValueType());
      if (global.hasLocalLinkage() || !type || type->isOpaque() ||
          !type->hasName() || !identifier(global.getName())) continue;
      StringRef name = type->getName();
      StringRef kind;
      if (name.consume_front("struct.")) kind = "struct";
      else if (name.consume_front("union.")) kind = "union";
      else continue;
      if (!identifier(name) || global.use_empty()) continue;
      changed |= convertUsersOfConstantsToInstructions({&global});
      // An initializer containing this address needs a separate relocation;
      // never replace it with a component-local snapshot.
      if (llvm::any_of(global.users(), [](User *user) {
            return !isa<Instruction>(user);
          })) {
        report_fatal_error(Twine("native object initializer relocation unsupported: ") +
                           global.getName());
      }
      std::string helper = "bpf_ebpfos_function_global_" + global.getName().str();
      // A C wrapper supplies the helper's typed extern BTF and .ksyms
      // declaration when linked; an opaque IR declaration cannot supply it.
      auto accessor = module.getOrInsertFunction(
          "ebpfos_native_ref_" + global.getName().str(),
          FunctionType::get(global.getType(), false));
      DenseMap<Function *, Value *> addresses;
      SmallVector<Use *> uses;
      for (Use &use : global.uses()) uses.push_back(&use);
      for (Use *use : uses) {
        auto *instruction = cast<Instruction>(use->getUser());
        Function *function = instruction->getFunction();
        Value *&address = addresses[function];
        if (!address) {
          IRBuilder<> builder(&*function->getEntryBlock().getFirstInsertionPt());
          address = builder.CreateCall(accessor, {}, global.getName() + ".native");
        }
        use->set(address);
      }
      bindings.push_back(json::Object{
          {"symbol", global.getName().str()}, {"kind", kind.str()}, {"type", name.str()},
          {"size", int64_t(module.getDataLayout().getTypeAllocSize(type))},
          {"helper", helper}});
      bound.push_back(&global);
    }
    for (auto *global : bound) global->eraseFromParent();
    outs() << json::Value(std::move(bindings)) << '\n';
    return bound.empty() && !changed ? PreservedAnalyses::all() : PreservedAnalyses::none();
  }
};

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-route-native-objects", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback(
        [](StringRef name, ModulePassManager &passes, ArrayRef<PassBuilder::PipelineElement>) {
          if (name != "ebpfos-route-native-objects") return false;
          passes.addPass(NativeObjects());
          return true;
        });
    }};
}
