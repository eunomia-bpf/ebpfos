// SPDX-License-Identifier: GPL-2.0-only
// Propose aliases only for identical source bodies already backed by a native
// provider. NativeSet still checks each source/call against actual image BTF.
#include "declarations.h"
#include "../component_link/unit_types.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Transforms/Utils/FunctionComparator.h"
#include <fstream>

using namespace llvm;

static bool directCallsOnly(Function &function) {
  if (function.hasAddressTaken()) return false;
  for (User *user : function.users()) {
    auto *call = dyn_cast<CallBase>(user);
    if (!call || call->getCalledOperand() != &function ||
        call->getCallingConv() != function.getCallingConv() ||
        call->getFunctionType() != function.getFunctionType()) return false;
    if (auto *ordinary = dyn_cast<CallInst>(call); ordinary && ordinary->isMustTailCall())
      return false;
  }
  return true;
}

static bool sameSource(Function &left, Function &right) {
  auto *a = left.getSubprogram(), *b = right.getSubprogram();
  if (!a || !b || !a->getType() || !b->getType() || !a->getFile() || !b->getFile()) return false;
  return component_link::sameUnitSourceTypes(left, right) &&
      a->getName() == b->getName() && a->getLine() == b->getLine() &&
      a->getScopeLine() == b->getScopeLine() && a->getFile()->getChecksum() &&
      a->getFile()->getChecksum() == b->getFile()->getChecksum();
}

int main(int argc, char **argv) {
  if (argc != 5) {
    errs() << "usage: equivalent-aliases SOURCE_IR BASE_DEF FUNCTIONS OUTPUT_DEF\n";
    return 2;
  }
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  if (!module) { diagnostic.print("equivalent-aliases", errs()); return 1; }
  auto list = ebpfos::native_set::read(argv[2]);
  auto base = MemoryBuffer::getFile(argv[2]);
  std::ifstream requests(argv[3]);
  std::ofstream definition(argv[4]);
  if (!base || !requests || !definition) return 1;
  definition << (*base)->getBuffer().str() << "\n/* Identical source-body aliases; image ABI checks remain mandatory. */\n";
  GlobalNumberState globals;
  json::Array rows;
  std::set<std::string> seen;
  std::string name;
  unsigned selected = 0;
  while (std::getline(requests, name)) {
    name = StringRef(name).trim().str();
    if (name.empty() || !seen.insert(name).second) continue;
    json::Object row{{"function", name}};
    auto *source = module->getFunction(name);
    std::set<std::string> providers;
    if (list.sources.count(name)) row["reason"] = "already bound";
    else if (!source || source->isDeclaration()) row["reason"] = "no source body";
    else if (source->isVarArg() || source->isInterposable() || !directCallsOnly(*source))
      row["reason"] = "variadic, interposable, address-taken or incompatible call uses";
    else {
      for (const auto &entry : list.sources) {
        // An existing adapter/alias is not evidence that its native target
        // implements this source body. Compare original named providers only.
        if (entry.first != entry.second) continue;
        auto *provider = module->getFunction(entry.first);
        if (!provider || provider == source || provider->isDeclaration() || provider->isInterposable() ||
            !sameSource(*source, *provider) || source->getFunctionType() != provider->getFunctionType() ||
            source->getCallingConv() != provider->getCallingConv() ||
            source->getAttributes() != provider->getAttributes()) continue;
        // One GlobalNumberState preserves the identity of every callee and
        // data object; equal spelling or equal global contents is insufficient.
        if (FunctionComparator(source, provider, &globals).compare() == 0)
          providers.insert(entry.second);
      }
      if (providers.size() == 1) {
        auto provider = *providers.begin();
        definition << "NATIVE_ALIAS(" << formatv("{0}", json::Value(name)).str()
                   << ", " << provider << ")\n";
        row["native_symbol"] = provider; row["status"] = "selected"; ++selected;
      } else row["reason"] = providers.empty() ? "no identical registered source body" : "ambiguous native providers";
    }
    if (!row.getString("status")) row["status"] = "refused";
    rows.push_back(std::move(row));
  }
  definition.close();
  if (!definition) return 1;
  outs() << formatv("{0:2}\n", json::Value(json::Object{
      {"selected", selected}, {"requested", rows.size()}, {"entries", std::move(rows)}}));
}
