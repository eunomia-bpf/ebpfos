// SPDX-License-Identifier: GPL-2.0
/* Replace selected foreign scalar field reads with typed handle effects.
 * The table names each field and its effect; it grants no arbitrary memory
 * access to the component. The caller owns the native object for the call.
 */
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include <cstdlib>
#include <fstream>
#include <map>
#include <sstream>
#include <vector>

using namespace llvm;

namespace {
class ForeignObjectFields : public PassInfoMixin<ForeignObjectFields> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_FOREIGN_FIELD_MAP");
    const char *entries = std::getenv("EBPFOS_FOREIGN_ENTRIES");
    const char *root = std::getenv("EBPFOS_FOREIGN_ROOT_ARG");
    if (!path || !entries || !root)
      report_fatal_error("foreign field map, entries and root arg required");
    std::ifstream input(path);
    if (!input) report_fatal_error("cannot open foreign field map");
    std::map<std::pair<std::string, unsigned>, std::string> fields;
    std::map<std::string, std::string> calls;
    std::string line;
    while (std::getline(input, line)) {
      if (line.empty() || line[0] == '#') continue;
      std::istringstream row(line);
      std::string kind, record, effect;
      unsigned index;
      if (!(row >> kind)) continue;
      if (kind == "field") {
        if (!(row >> record >> index >> effect) ||
            (row >> std::ws, !row.eof()))
          report_fatal_error(Twine("invalid foreign field row: ") + line);
        fields[{record, index}] = effect;
      } else if (kind == "call") {
        if (!(row >> record >> effect) || (row >> std::ws, !row.eof()))
          report_fatal_error(Twine("invalid foreign call row: ") + line);
        calls[record] = effect;
      } else {
        report_fatal_error(Twine("invalid foreign map kind: ") + line);
      }
    }
    unsigned rootArg = std::strtoul(root, nullptr, 10);
    SmallVector<StringRef, 8> selected;
    StringRef(entries).split(selected, ',');
    LLVMContext &context = module.getContext();
    Type *i64 = Type::getInt64Ty(context);
    for (StringRef name : selected) {
      Function *entry = module.getFunction(name);
      if (!entry || entry->isDeclaration() || rootArg >= entry->arg_size())
        report_fatal_error("foreign entry or root argument missing");
      std::vector<Instruction *> erase;
      for (Instruction &instruction : instructions(*entry)) {
        if (auto *call = dyn_cast<CallInst>(&instruction)) {
          Function *target = call->getCalledFunction();
          if (!target) continue;
          auto found = calls.find(target->getName().str());
          if (found == calls.end()) continue;
          if (!call->arg_size() || !call->getArgOperand(0)->getType()->isPointerTy())
            report_fatal_error("foreign call must start with object pointer");
          IRBuilder<> builder(call);
          SmallVector<Type *, 4> argTypes = {i64};
          SmallVector<Value *, 4> args = {
              builder.CreatePtrToInt(entry->getArg(rootArg), i64)};
          for (unsigned i = 1; i < call->arg_size(); i++) {
            Value *arg = call->getArgOperand(i);
            if (!arg->getType()->isIntegerTy())
              report_fatal_error("foreign call tail must be scalar");
            argTypes.push_back(arg->getType());
            args.push_back(arg);
          }
          FunctionCallee effect = module.getOrInsertFunction(
              found->second, FunctionType::get(i64, argTypes, false));
          cast<Function>(effect.getCallee())->setSection(".ksyms");
          Value *result = builder.CreateCall(effect, args);
          if (!call->getType()->isVoidTy()) {
            if (call->getType()->isPointerTy())
              result = builder.CreateIntToPtr(result, call->getType());
            else if (call->getType()->isIntegerTy())
              result = builder.CreateIntCast(result, call->getType(), false);
            else
              report_fatal_error("foreign call result must be scalar or pointer");
            call->replaceAllUsesWith(result);
          }
          erase.push_back(call);
          continue;
        }
        auto *load = dyn_cast<LoadInst>(&instruction);
        if (!load) continue;
        auto *gep = dyn_cast<GetElementPtrInst>(load->getPointerOperand());
        if (!gep || gep->getNumIndices() != 2 ||
            !isa<ConstantInt>(gep->getOperand(2)))
          continue;
        auto *record = dyn_cast<StructType>(gep->getSourceElementType());
        if (!record || !record->hasName()) continue;
        unsigned index = cast<ConstantInt>(gep->getOperand(2))->getZExtValue();
        auto found = fields.find({record->getName().str(), index});
        if (found == fields.end()) continue;
        if (!load->getType()->isIntegerTy())
          report_fatal_error("foreign field effect requires integer load");
        IRBuilder<> builder(load);
        FunctionCallee effect = module.getOrInsertFunction(found->second, i64,
                                                           i64);
        cast<Function>(effect.getCallee())->setSection(".ksyms");
        Value *handle = builder.CreatePtrToInt(entry->getArg(rootArg), i64);
        Value *result = builder.CreateCall(effect, {handle});
        load->replaceAllUsesWith(builder.CreateIntCast(
            result, load->getType(), false));
        erase.push_back(load);
      }
      for (Instruction *instruction : erase) instruction->eraseFromParent();
    }
    return PreservedAnalyses::none();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-foreign-object-fields",
          LLVM_VERSION_STRING, [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-foreign-object-fields") return false;
                  passes.addPass(ForeignObjectFields());
                  return true;
                });
          }};
}
