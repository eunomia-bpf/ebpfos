// SPDX-License-Identifier: GPL-2.0-only
// Read-only MC dependency inventory, not an assembly lifter or code generator.
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "assembly_dependencies.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/TargetSelect.h"
#include "llvm/TargetParser/Triple.h"
#include <map>
#include <memory>
#include <set>
using namespace llvm;
namespace {
json::Object decode(assembly_dependencies::Decoder &decoder, StringRef text,
                    unsigned dialect, bool inlineTemplate) {
  auto decoded = decoder.decode(text, dialect);
  json::Array calls, branches, storage;
  for (const auto &name : decoded.runtimeStorage) storage.push_back(name);
  for (const auto &transfer : decoded.transfers) {
    json::Object item{{"kind", transfer.kind}, {"opcode", transfer.opcode},
        {"symbol", transfer.target}, {"expression", transfer.expression},
        {"local_label", transfer.local}, {"temporary_symbol", transfer.temporary}};
    (transfer.kind == "call" ? calls : branches).push_back(std::move(item));
  }
  // Template markers and parse failures are observations, not certificates
  // that all machine control transfers have been decoded.
  return json::Object{{"mc_parse_failed", decoded.failed},
      {"diagnostics", decoded.diagnostics},
      {"unexpanded_template", inlineTemplate && text.contains('$')},
      {"instruction_count", decoded.instructions}, {"data_emissions", decoded.dataEmissions},
      {"runtime_storage", std::move(storage)},
      {"calls", std::move(calls)}, {"branches", std::move(branches)}};
}
} // namespace

int main(int argc,char **argv) {
  if (argc!=3) {errs()<<"usage: assembly-calls ORIGINAL.bc OUTPUT.json\n";return 2;}
  LLVMContext context; SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if (!module) {error.print(argv[0],errs());return 1;}
  if (Triple(module->getTargetTriple()).getArch()!=Triple::x86_64) {
    errs()<<"assembly-call census currently requires x86_64 IR\n";return 1;
  }
  assembly_dependencies::Decoder decoder;
  std::map<std::pair<std::string,unsigned>,json::Object> cache;
  json::Array sites;
  for (Function &function:*module) {
    unsigned ordinal=0;
    for (Instruction &instruction:instructions(function)) {
      ++ordinal;
      auto *call=dyn_cast<CallBase>(&instruction);
      if (!call || !call->isInlineAsm()) continue;
      auto *assembly=cast<InlineAsm>(call->getCalledOperand());
      auto key=std::make_pair(assembly->getAsmString(),unsigned(assembly->getDialect()));
      auto found=cache.find(key);
      if (found==cache.end()) found=cache.emplace(key,decode(decoder,key.first,key.second,true)).first;
      json::Object site=found->second;
      site["function"]=function.getName().str();site["instruction"]=ordinal;
      site["assembly"]=assembly->getAsmString();site["constraints"]=assembly->getConstraintString();
      sites.push_back(std::move(site));
    }
  }
  json::Object result{{"schema",1},{"measurement_only",true},{"inline_sites",std::move(sites)},
    {"module_assembly",decode(decoder,module->getModuleInlineAsm(),0,false)}};
  std::error_code io;raw_fd_ostream output(argv[2],io);
  if (io) {errs()<<io.message();return 1;}
  output<<formatv("{0:2}\n",json::Value(std::move(result)));
  return 0;
}
