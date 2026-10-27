// SPDX-License-Identifier: GPL-2.0-only
// Inspect existing A argument records using the compiler's read-use analysis.
// No contracts, instructions or option records are changed.
#include "../idioms/checked_pointer_reads.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>

using namespace llvm;

int main(int argc, char **argv) {
  if (argc != 2) {
    errs() << "usage: scope-read-uses INPUT.bc\n";
    return 2;
  }
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) {
    error.print(argv[0], errs());
    return 3;
  }
  for (Function &function : *module) {
    if (function.isDeclaration()) continue;
    auto *record = function.getMetadata("ebpfos.verifier.scope");
    bool valid = true, optionA = false;
    if (record) for (const MDOperand &operand : record->operands()) {
      auto *value = dyn_cast_or_null<MDString>(operand.get());
      if (!value || value->getString().size() != 1 ||
          !StringRef("ABCDEF").contains(value->getString())) valid = false;
      else optionA |= value->getString() == "A";
    }
    unsigned selected = 0, closed = 0;
    json::Array arguments;
    if (valid && optionA) for (Argument &argument : function.args()) {
      if (!function.getAttributes().hasParamAttr(argument.getArgNo(),
                                                "ebpfos.scope.inferred.object")) continue;
      SmallVector<LoadInst *, 8> reads;
      bool readGraph = argument.getType()->isPointerTy() &&
          !argument.getType()->getPointerAddressSpace() &&
          ebpfos::chainReads(argument, function, reads, false, true);
      ++selected;
      closed += readGraph;
      arguments.push_back(json::Object{{"argument", argument.getArgNo()},
          {"closed_read_uses", readGraph}, {"own_load_visits", reads.size()}});
    }
    outs() << json::Value(json::Object{{"function", function.getName()},
        {"scope_record_status", !record ? "absent" : valid ? "recorded" : "invalid"},
        {"A_recorded", record && valid ? json::Value(optionA) : json::Value(nullptr)},
        {"A_parameters", selected}, {"closed_read_parameters", closed},
        {"other_parameters", selected - closed}, {"arguments", std::move(arguments)}}) << '\n';
  }
}
