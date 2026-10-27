// SPDX-License-Identifier: GPL-2.0-only
// Report equal-sized source/IR record-name mismatches at writes.
// Explicit source casts can also differ; a mismatch alone proves no error.
// This reader emits no authority, annotations, bitcode or admission decision.
#include "../idioms/source_write_identity.h"
#include <llvm/IR/Operator.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/CommandLine.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/raw_ostream.h>

using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required),
    Report("report", cl::Required);

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext context; SMDiagnostic diagnostic;
  auto module = parseIRFile(Input, diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  std::error_code error;
  raw_fd_ostream report(Report, error); if (error) return 2;
  unsigned functions = 0, affected = 0, writes = 0;
  ebpfos::SourceWriteIdentity nominal(*module);
  for (auto &function : *module) {
    if (function.isDeclaration()) continue;
    ++functions;
    json::Array aliases;
    unsigned index = 0;
    for (auto &block : function) for (auto &instruction : block) {
      ++index;
      Value *address = nullptr;
      if (auto *store = dyn_cast<StoreInst>(&instruction)) address = store->getPointerOperand();
      else if (auto *rmw = dyn_cast<AtomicRMWInst>(&instruction)) address = rmw->getPointerOperand();
      else if (auto *exchange = dyn_cast<AtomicCmpXchgInst>(&instruction)) address = exchange->getPointerOperand();
      else if (auto *memory = dyn_cast<MemIntrinsic>(&instruction)) address = memory->getRawDest();
      if (!address || address->getType()->getPointerAddressSpace()) continue;
      auto *argument = dyn_cast_or_null<Argument>(getUnderlyingObject(address, 0));
      if (!argument) continue;
      SmallPtrSet<Value *, 16> seen;
      for (Value *value = address; seen.insert(value).second;) {
        if (auto *gep = dyn_cast<GEPOperator>(value)) {
          Type *type = gep->getSourceElementType();
          while (auto *array = dyn_cast<ArrayType>(type)) type = array->getElementType();
          auto *record = dyn_cast<StructType>(type);
          if (auto *source = nominal.conflictingRecord(address, record, module->getDataLayout())) {
            auto size = module->getDataLayout().getTypeAllocSizeInBits(record);
            aliases.push_back(json::Object{{"instruction", index},
                {"argument", argument->getArgNo()}, {"source_type", source->getName()},
                {"IR_type", record->getName()}, {"bytes", size.getFixedValue() / 8},
                {"operation", instruction.getOpcodeName()}});
            ++writes; break;
          }
          value = gep->getPointerOperand();
        } else if (auto *cast = dyn_cast<BitCastOperator>(value)) value = cast->getOperand(0);
        else break;
      }
    }
    affected += !aliases.empty();
    report << json::Value(json::Object{{"function", function.getName()},
        {"aliases", std::move(aliases)}}) << '\n';
  }
  outs() << json::Value(json::Object{{"functions", functions}, {"affected_functions", affected},
      {"write_sites", writes}, {"authority_granted", 0}, {"instructions_changed", 0},
      {"scope", "direct argument debug provenance; diagnostic only"}}) << '\n';
}
