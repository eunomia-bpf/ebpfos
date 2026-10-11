// SPDX-License-Identifier: GPL-2.0-only
// Inspect real LLVM parameter identities; create debug-only negative controls.
#include "subprograms.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FormatVariadic.h"
using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required), Reference("reference", cl::init("")),
    Output("out", cl::init("")), Change("change", cl::init("")),
    Parameter("parameter", cl::init("ebpfos_result"));
static cl::opt<bool> Records("records", cl::init(false)), Finalize("finalize", cl::init(false)),
    Project("project", cl::init(false)), PublicWholeValues("public-whole-values", cl::init(false));
int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(Input, error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  unsigned changed = 0;
  if (Change == "public") {
    for (Function &function : *module) {
      auto *scope = function.getSubprogram();
      if (function.hasLocalLinkage() && scope && scope->getType() &&
          scope->getType()->getTypeArray().size() != function.arg_size() + 1) {
        function.setLinkage(GlobalValue::ExternalLinkage); ++changed;
      }
    }
  } else if (!Change.empty()) {
    SmallVector<DbgValueInst *> values;
    for (Function &function : *module)
      for (Instruction &instruction : instructions(function))
        if (auto *value = dyn_cast<DbgValueInst>(&instruction))
          if (value->getVariable()->getName() == Parameter) values.push_back(value);
    for (auto *value : values) {
      if (Change == "missing") value->eraseFromParent();
      else if (Change == "fragment")
        value->setExpression(DIExpression::get(context, {dwarf::DW_OP_LLVM_fragment, 0, 32}));
      else if (Change == "conflict") {
        DIBuilder debug(*module, true);
        auto *old = value->getVariable();
        auto *scope = value->getFunction()->getSubprogram();
        auto *type = debug.createBasicType("contradictory_integer", 64, dwarf::DW_ATE_unsigned);
        auto *variable = debug.createParameterVariable(scope, "contradictory_result", old->getArg() + 1,
            old->getFile(), old->getLine(), type, false);
        debug.insertDbgValueIntrinsic(value->getValue(), variable, debug.createExpression(),
            DILocation::get(context, 0, 0, scope), value);
        debug.finalize();
      } else if (Change == "binding-conflict") {
        auto *function = value->getFunction();
        if (function->arg_size() < 2) return 2;
        DIBuilder debug(*module, true);
        debug.insertDbgValueIntrinsic(function->getArg(1), value->getVariable(),
            debug.createExpression(), value->getDebugLoc(), value);
        debug.finalize();
      } else return 2;
      ++changed;
    }
  }
  if (!Change.empty() && !changed) return 1;
  if (Records) module->convertToNewDbgValues();
  if (Project) {
    component_link::PointerSourceDescriptions pointers(*module);
    for (Function &function : *module)
      component_link::normalizePrivateParameters(function, &pointers, PublicWholeValues);
  }
  if (Finalize) component_link::finalizeSubprograms(*module);
  if (Records) module->convertFromNewDbgValues();
  if (verifyModule(*module, &errs())) return 1;
  json::Array functions;
  for (Function &function : *module) {
    if (function.isDeclaration()) continue;
    auto *scope = function.getSubprogram();
    if (!scope || !scope->getType()) return 1;
    json::Array formals;
    for (DINode *node : scope->getRetainedNodes())
      if (auto *variable = dyn_cast<DILocalVariable>(node))
        if (variable->getArg()) formals.push_back(json::Object{
            {"index", variable->getArg()}, {"name", variable->getName()}});
    functions.push_back(json::Object{{"function", function.getName()},
        {"local", function.hasLocalLinkage()}, {"actual_arguments", function.arg_size()},
        {"debug_arguments", scope->getType()->getTypeArray().size() - 1},
        {"formals", std::move(formals)}});
  }
  if (!Output.empty()) {
    std::error_code ec;
    raw_fd_ostream out(Output, ec);
    if (ec) return 1;
    WriteBitcodeToFile(*module, out);
  }
  if (!Reference.empty()) {
    auto reference = parseIRFile(Reference, error, context);
    if (!reference) return 1;
    StripDebugInfo(*module); StripDebugInfo(*reference);
    module->setModuleIdentifier("fixture"); reference->setModuleIdentifier("fixture");
    std::string left, right;
    raw_string_ostream a(left), b(right);
    module->print(a, nullptr); reference->print(b, nullptr);
    if (left != right) { errs() << "non-debug LLVM changed\n"; return 1; }
  }
  outs() << formatv("{0}\n", json::Value(json::Object{
      {"changed_debug_controls", changed}, {"functions", std::move(functions)}}));
}
