// Standalone test reader; never part of the compiler or image pipeline.
#include "llvm/IR/Constants.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "../tools/componentizer/component_link/unit_types.h"

static llvm::DICompositeType *record(llvm::Module &module, llvm::StringRef name) {
  llvm::DebugInfoFinder finder;
  finder.processModule(module);
  for (auto *type : finder.types())
    if (auto *composite = llvm::dyn_cast<llvm::DICompositeType>(type);
        composite && !composite->isForwardDecl() && composite->getName() == name)
      return composite;
  return nullptr;
}

int main(int argc, char **argv) {
  if (argc != 4) {
    llvm::errs() << "usage: enum-types CALLER.bc ORIGINAL.bc RECORD\n";
    return 2;
  }
  llvm::LLVMContext contexts[2];
  llvm::SMDiagnostic diagnostic;
  auto caller = llvm::parseIRFile(argv[1], diagnostic, contexts[0]);
  auto original = llvm::parseIRFile(argv[2], diagnostic, contexts[1]);
  if (!caller || !original) {
    diagnostic.print(argv[0], llvm::errs());
    return 2;
  }
  auto *a = record(*caller, argv[3]), *b = record(*original, argv[3]);
  if (!a || !b) {
    llvm::errs() << "missing complete source record\n";
    return 2;
  }
  std::set<std::pair<llvm::DIType *, llvm::DIType *>> seen;
  if (!component_link::sameSourceType(a, b, seen)) {
    llvm::errs() << "incompatible logical source prototype\n";
    return 1;
  }
  return 0;
}
