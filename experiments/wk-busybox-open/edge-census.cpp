// SPDX-License-Identifier: GPL-2.0-only
// Read-only call census: data references do not establish an indirect call.
#include "../../tools/componentizer/static_calls/binding.h"
#include "../../tools/componentizer/native_set/declarations.h"
#include "../../tools/componentizer/idioms/percpu_selection.h"
#include "../../tools/componentizer/idioms/stock_helper_reads.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
#include <set>
#include <tuple>
using namespace llvm;
int main(int argc, char **argv) {
  if (argc == 3 && StringRef(argv[1]) == "--definition") {
    auto list = ebpfos::native_set::read(argv[2]);
    json::Array entries, contracts, sources;
    auto encode=[](const ebpfos::native_set::Row &row) {
      json::Array args; for (auto &arg:row.arguments) args.push_back(arg);
      return json::Object{{"macro",row.macro},{"arguments",std::move(args)}};
    };
    for (auto &entry:list.entries) entries.push_back(encode(entry.second));
    for (auto &row:list.contracts) contracts.push_back(encode(row));
    for (auto &source:list.sources)
      sources.push_back(json::Object{{"source",source.first},{"native",source.second}});
    outs()<<json::Value(json::Object{{"entries",std::move(entries)},
      {"contracts",std::move(contracts)},{"sources",std::move(sources)}})<<'\n';
    return 0;
  }
  std::set<std::string> selected;
  std::string input="-";
  if (argc == 5 && StringRef(argv[1])=="--input" && StringRef(argv[3])=="--select") {
    input=argv[2];SmallVector<StringRef> names;StringRef(argv[4]).split(names,',');
    for (auto name:names) selected.insert(name.str());
  } else if (argc != 1) return 2;
  LLVMContext context; SMDiagnostic diagnostic;
  auto module=selected.empty() ? parseIRFile(input,diagnostic,context) :
      getLazyIRFileModule(input,diagnostic,context);
  if (!module) {diagnostic.print(argv[0],errs());return 1;}
  std::set<std::tuple<std::string,std::string,std::string>> edges;
  for (Function &function:*module) {
    if (!selected.empty() && !selected.count(function.getName().str())) continue;
    if (auto error=function.materialize()) {logAllUnhandledErrors(std::move(error),errs());return 1;}
    if (function.isDeclaration() || function.isIntrinsic()) continue;
    auto caller=function.getName().str();
    edges.emplace(caller,"","body");
    for (auto &instruction:instructions(function)) {
      auto *call=dyn_cast<CallBase>(&instruction);if (!call) continue;
      if (call->isInlineAsm()) {edges.emplace(caller,"","inline assembly");continue;}
      if (ebpfos::cpuSelectionSource(*call) || ebpfos::stockScalarHelperRead(*call)) {
        edges.emplace(caller,"","stock helper");continue;
      }
      auto *target=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
      if (target && target->isIntrinsic()) continue;
      if (target) edges.emplace(caller,target->getName().str(),
        target->isDeclaration() && target->getSection()==".ksyms" && call->getMetadata("ebpfos.native.entry") ? "native call" : "direct call");
      auto *binding=call->getMetadata("ebpfos.binding");
      if (!binding && target) binding=ebpfos::binding(*target);
      if (binding && ebpfos::bindingComplete(*binding)) {
        for (auto *candidate:ebpfos::bindingTargets(*binding))
          edges.emplace(caller,candidate->getName().str(),"closed indirect target");
      } else if (!target || binding) edges.emplace(caller,"","unresolved indirect call");
    }
  }
  outs()<<"caller\tcallee\tkind\n";
  for (auto &[caller,callee,kind]:edges) outs()<<caller<<'\t'<<callee<<'\t'<<kind<<'\n';
}
