// SPDX-License-Identifier: GPL-2.0-only
// Model the frontend's unfinished retained-node lists, before DIBuilder finalizes.
#include "route_debug.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/raw_ostream.h"

using namespace llvm;

static bool check(bool sourceValue, bool nullable) {
  LLVMContext context;
  Module module("parameter-contract", context);
  module.addModuleFlag(Module::Warning, "Debug Info Version", DEBUG_METADATA_VERSION);
  DIBuilder debug(module);
  auto *file = debug.createFile("contract.c", "/");
  debug.createCompileUnit(dwarf::DW_LANG_C11, file, "contract-test", true, "", 0);
  auto *type = debug.createPointerType(debug.createBasicType("int", 32, dwarf::DW_ATE_signed), 64);
  auto *signature = debug.createSubroutineType(debug.getOrCreateTypeArray({nullptr, type}));
  auto subprogram = [&](StringRef name) {
    return debug.createFunction(file, name, name, file, 1, signature, 1,
        DINode::FlagPrototyped, DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized);
  };
  auto *original = subprogram("source");
  auto *inlined = subprogram("callee");
  auto *target = subprogram("entry");
  auto *function = Function::Create(FunctionType::get(Type::getVoidTy(context),
      {PointerType::getUnqual(context)}, false), Function::ExternalLinkage, "source", module);
  function->setSubprogram(original);
  auto *block = BasicBlock::Create(context, "entry", function);
  auto *ret = ReturnInst::Create(context, block);
  auto *inlineAt = DILocation::get(context, 4, 1, original);
  auto *foreign = debug.createParameterVariable(inlined, "callee__nullable", 1,
      file, 2, type, true);
  debug.insertDbgValueIntrinsic(function->getArg(0), foreign, debug.createExpression(),
      DILocation::get(context, 2, 1, inlined, inlineAt), ret);
  StringRef name = nullable ? "source__nullable" : "source";
  if (sourceValue) {
    auto *parameter = debug.createParameterVariable(original, name, 1, file, 1, type, true);
    debug.insertDbgValueIntrinsic(function->getArg(0), parameter, debug.createExpression(),
        DILocation::get(context, 1, 1, original), ret);
  }
  // This is the supported early-pass path in copyParameterDebug: the variables
  // exist but the frontend has not finalized its retained-node arrays yet.
  if (!original->getRetainedNodes().empty()) return false;
  ebpfos::copyParameterDebug(debug, target, *function);
  debug.finalize();
  if (verifyModule(module, &errs())) return false;
  auto *parameter = dyn_cast<DILocalVariable>(target->getRetainedNodes()[0]);
  auto expected = sourceValue ? name : StringRef("arg0");
  outs() << "source_value=" << sourceValue << " nullable=" << nullable
         << " entry_parameter=" << parameter->getName() << " expected=" << expected << '\n';
  return parameter->getName() == expected;
}

int main() {
  bool passed = check(true, false);
  passed &= check(true, true);
  passed &= check(false, false);
  return passed ? 0 : 1;
}
