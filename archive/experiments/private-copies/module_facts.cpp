// SPDX-License-Identifier: GPL-2.0-only
// Function facts of bitcode modules, one TSV row per function, for the
// private-copy census (archive/experiments/private-copies/causes.py).
//   module_facts units LIST    one line per unit dir; prints, per unit, each
//                              non-intrinsic function of lowered.bc, the
//                              definitions of the packaged load.bc and the
//                              non-C declarations of source.bc: unit file
//                              name def cc register-abi section
//   module_facts native IR PREOPT
//                              per function of the Native linked IR: name
//                              linkage cc same-type-as-preopt source-signature
#include "../../tools/componentizer/native_set/native_entry_convention.h"
#include "llvm/Bitcode/BitcodeReader.h"
#include "llvm/IR/LLVMContext.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <fstream>
#include <map>
#include <string>
using namespace llvm;

static std::unique_ptr<Module> lazy(StringRef path, LLVMContext &context) {
  SMDiagnostic error;
  return getLazyIRFileModule(path, error, context, true);
}

static std::string typeText(Type *type) {
  std::string text;
  raw_string_ostream stream(text);
  type->print(stream);
  return stream.str();
}

int main(int argc, char **argv) {
  if (argc == 3 && StringRef(argv[1]) == "units") {
    std::ifstream list(argv[2]);
    std::string unit;
    while (std::getline(list, unit)) {
      for (const char *file : {"lowered.bc", "load.bc", "source.bc"}) {
        std::string path = unit + "/" + file;
        if (StringRef(file) == "load.bc") {
          auto slash = unit.rfind("/units/");
          if (slash == std::string::npos) continue;
          path = unit.substr(0, slash) + "/inputs/prepared/" + unit.substr(slash + 7) + "/load.bc";
        }
        LLVMContext context;
        auto module = lazy(path, context);
        if (!module) continue;
        for (Function &function : *module) {
          if (function.isIntrinsic()) continue;
          // load.bc: its definitions; source.bc: declarations with another convention.
          if (StringRef(file) == "load.bc" && function.isDeclaration()) continue;
          if (StringRef(file) == "source.bc" &&
              (!function.isDeclaration() || function.getCallingConv() == CallingConv::C)) continue;
          outs() << unit.substr(unit.rfind('/') + 1) << '\t' << file << '\t' << function.getName()
                 << '\t' << !function.isDeclaration() << '\t' << function.getCallingConv() << '\t'
                 << function.hasFnAttribute("ebpfos.asm.register-abi") << '\t'
                 << function.getSection() << '\n';
        }
      }
    }
    return 0;
  }
  if (argc == 4 && StringRef(argv[1]) == "native") {
    LLVMContext preContext, context;
    auto preopt = lazy(argv[3], preContext);
    auto module = lazy(argv[2], context);
    if (!preopt || !module) return 2;
    if (auto error = module->materializeAll()) { consumeError(std::move(error)); return 3; }
    std::map<std::string, std::string> before;
    for (Function &function : *preopt)
      if (!function.isDeclaration()) before[function.getName().str()] = typeText(function.getFunctionType());
    for (Function &function : *module) {
      if (function.isDeclaration() || function.isIntrinsic()) continue;
      auto found = before.find(function.getName().str());
      const char *same = found == before.end() ? "absent" :
          found->second == typeText(function.getFunctionType()) ? "same" : "changed";
      outs() << function.getName() << '\t' << function.getLinkage() << '\t'
             << function.getCallingConv() << '\t' << same << '\t'
             << ebpfos::native_set::NativeEntryConvention::sourceSignature(function) << '\n';
    }
    return 0;
  }
  errs() << "usage: module_facts units LIST | module_facts native IR PREOPT\n";
  return 2;
}
