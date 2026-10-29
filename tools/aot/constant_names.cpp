// SPDX-License-Identifier: GPL-2.0-only
// Identify constants whose source explicitly permits private copies.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
int main(int argc, char **argv) {
  bool details = argc == 3 && llvm::StringRef(argv[1]) == "--details";
  if (!details && argc != 2) return 2;
  llvm::LLVMContext context;
  llvm::SMDiagnostic error;
  auto module = llvm::parseIRFile(argv[details ? 2 : 1], error, context);
  if (!module) { error.print(argv[0], llvm::errs()); return 1; }
  llvm::json::Array names;
  bool anonymous = true;
  for (auto &global : module->globals())
    if (global.hasInitializer() && global.isConstant()) {
      if (global.hasGlobalUnnamedAddr()) names.push_back(global.getName().str());
      else if (global.getSection() != "license") anonymous = false;
    }
  if (details)
    llvm::outs() << llvm::json::Value(llvm::json::Object{
      {"names", std::move(names)}, {"anonymous", anonymous}}) << '\n';
  else llvm::outs() << llvm::json::Value(std::move(names)) << '\n';
}
