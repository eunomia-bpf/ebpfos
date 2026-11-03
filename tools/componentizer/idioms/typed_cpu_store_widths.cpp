// SPDX-License-Identifier: GPL-2.0-only
// Standalone candidate measurement; the default compiler does not call the
// additional selector-root helper. Existing scalar-width rules do the rewrite.
#include "../btf_image_types.h"
#include "source_initializer_witnesses.h"
#include "llvm/IR/Operator.h"
namespace ebpfos {
#include "../btf/btf_storage_types.h"
}
#include "typed_scalar_store_widths.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"

using namespace llvm;
static std::pair<unsigned, unsigned> stores(Function &function) {
  unsigned count = 0, retained = 0;
  for (Instruction &instruction : instructions(function))
    if (auto *store = dyn_cast<StoreInst>(&instruction)) {
      ++count; retained += store->isVolatile();
    }
  return {count, retained};
}
int main(int argc, char **argv) {
  if (argc != 6 || (StringRef(argv[5]) != "control" && StringRef(argv[5]) != "selectors"))
    return 2;
  LLVMContext context; SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  ebpfos::ImageTypes types(argv[2], module->getDataLayout());
  auto roots = ebpfos::scalarStoreSymbolRoots(*module, types,
      [&](Type *type, unsigned id) { return ebpfos::matchesStorage(types, type, id); });
  if (StringRef(argv[5]) == "selectors")
    roots = ebpfos::scalarStoreSelectedRoots(*module, types, std::move(roots));
  std::map<std::string, std::pair<unsigned, unsigned>> before;
  for (Function &function : *module)
    if (!function.isDeclaration()) before[function.getName().str()] = stores(function);
  unsigned changed = ebpfos::preserveTypedScalarStoreWidths(*module, types, roots);
  if (verifyModule(*module, &errs())) return 3;
  std::error_code error;
  raw_fd_ostream output(argv[3], error); if (error) return 4;
  WriteBitcodeToFile(*module, output, true);
  raw_fd_ostream report(argv[4], error); if (error) return 4;
  for (Function &function : *module) {
    if (function.isDeclaration()) continue;
    auto old = before.at(function.getName().str()), now = stores(function);
    report << json::Value(json::Object{{"function", function.getName()},
        {"before_stores", old.first}, {"after_stores", now.first},
        {"before_volatile", old.second}, {"after_volatile", now.second},
        {"changed", old != now}}) << '\n';
  }
  outs() << "WIDTHS " << changed << '\n';
}
