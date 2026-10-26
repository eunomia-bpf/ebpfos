// SPDX-License-Identifier: GPL-2.0-only
// Diagnose function annotations blocking ordinary address-result analysis.
// The annotation-free view exists only in this process; emit no IR or object.
#include "../idioms/address_value_arguments.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/CommandLine.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>

using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required), Report("report", cl::Required);

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext context; SMDiagnostic error;
  auto module = parseIRFile(Input, error, context);
  if (!module) { error.print(argv[0], errs()); return 2; }
  std::error_code ec; raw_fd_ostream output(Report, ec); if (ec) return 2;
  for (Function &function : *module) {
    if (function.isDeclaration()) continue;
    bool before = ebpfos::addressRepresentationResult(function), protocol = false;
    auto *scope = function.getSubprogram(); json::Array tags;
    if (scope && !scope->getAnnotations().empty()) for (Metadata *entry : scope->getAnnotations()->operands()) {
      auto *tuple = dyn_cast_or_null<MDNode>(entry);
      if (!tuple || tuple->getNumOperands() != 2) continue;
      auto *kind = dyn_cast_or_null<MDString>(tuple->getOperand(0));
      auto *value = dyn_cast_or_null<MDString>(tuple->getOperand(1));
      if (!kind || !value || kind->getString() != "btf_decl_tag") continue;
      tags.push_back(value->getString()); protocol |= value->getString() == "loop:kernel_protocol";
    }
    bool without = before;
    if (scope && !scope->getAnnotations().empty()) {
      // Change only the function scope in a disposable diagnostic view. The
      // called predicate reads its signature and annotations, not local scopes.
      auto *view = DISubprogram::getDistinct(context, scope->getScope(), scope->getName(),
          scope->getLinkageName(), scope->getFile(), scope->getLine(), scope->getType(),
          scope->getScopeLine(), scope->getContainingType(), scope->getVirtualIndex(),
          scope->getThisAdjustment(), scope->getFlags(), scope->getSPFlags(), scope->getUnit(),
          scope->getTemplateParams(), scope->getDeclaration(), scope->getRetainedNodes(),
          scope->getThrownTypes(), nullptr, scope->getTargetFuncName());
      function.setSubprogram(view); without = ebpfos::addressRepresentationResult(function);
      function.setSubprogram(scope);
    }
    output << json::Value(json::Object{{"function", function.getName()},
        {"pointer_result", function.getReturnType()->isPointerTy()},
        {"protocol_tag", protocol}, {"function_tags", std::move(tags)},
        {"address_result", before}, {"diagnostic_without_function_tags", without}}) << '\n';
  }
}
