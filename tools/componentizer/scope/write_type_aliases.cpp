// SPDX-License-Identifier: GPL-2.0-only
// Report equal-sized source/IR record-name mismatches at writes.
// Explicit source casts can also differ; a mismatch alone proves no error.
// This reader emits no authority, annotations, bitcode or admission decision.
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/BinaryFormat/Dwarf.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Module.h>
#include <llvm/IR/Operator.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/CommandLine.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/raw_ostream.h>
#include <map>
#include <set>

using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required),
    Report("report", cl::Required);

static DIType *unqualified(DIType *type) {
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    auto tag = derived->getTag();
    if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
        tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type)
      break;
    type = derived->getBaseType();
  }
  return type;
}

static DICompositeType *recordPointer(DIType *type) {
  auto *pointer = dyn_cast_or_null<DIDerivedType>(unqualified(type));
  if (!pointer || pointer->getTag() != dwarf::DW_TAG_pointer_type) return nullptr;
  auto *record = dyn_cast_or_null<DICompositeType>(unqualified(pointer->getBaseType()));
  return record && record->getTag() == dwarf::DW_TAG_structure_type &&
      !record->isForwardDecl() && !record->getName().empty() ? record : nullptr;
}

static StringRef recordName(StringRef name) {
  if (!name.consume_front("struct.")) return {};
  // LLVM may add a numeric suffix without sharing a different source record.
  while (true) {
    auto parts = name.rsplit('.');
    if (parts.first.empty() || parts.second.empty() ||
        !all_of(parts.second, [](char ch) { return ch >= '0' && ch <= '9'; }))
      return name;
    name = parts.first;
  }
}

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext context; SMDiagnostic diagnostic;
  auto module = parseIRFile(Input, diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  std::error_code error;
  raw_fd_ostream report(Report, error); if (error) return 2;
  unsigned functions = 0, affected = 0, writes = 0;
  for (auto &function : *module) {
    if (function.isDeclaration()) continue;
    ++functions;
    std::map<const Argument *, std::set<DICompositeType *>> arguments;
    for (auto &block : function) for (auto &instruction : block)
      if (auto *debug = dyn_cast<DbgValueInst>(&instruction)) {
        auto *variable = debug->getVariable();
        if (!variable->isParameter() || debug->getNumVariableLocationOps() != 1 ||
            debug->getExpression()->getNumElements() ||
            variable->getScope()->getSubprogram() != function.getSubprogram()) continue;
        auto *argument = dyn_cast_or_null<Argument>(debug->getValue());
        auto *record = recordPointer(variable->getType());
        if (argument && argument->getParent() == &function && record)
          arguments[argument].insert(record);
      }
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
      auto found = arguments.find(argument);
      if (found == arguments.end() || found->second.size() != 1) continue;
      auto *source = *found->second.begin();
      SmallPtrSet<Value *, 16> seen;
      for (Value *value = address; seen.insert(value).second;) {
        if (auto *gep = dyn_cast<GEPOperator>(value)) {
          Type *type = gep->getSourceElementType();
          while (auto *array = dyn_cast<ArrayType>(type)) type = array->getElementType();
          auto *record = dyn_cast<StructType>(type);
          if (record && !record->isOpaque() && record->hasName() &&
              !recordName(record->getName()).empty() &&
              recordName(record->getName()) != source->getName()) {
            auto size = module->getDataLayout().getTypeAllocSizeInBits(record);
            if (!size.isScalable() && size.getFixedValue() == source->getSizeInBits()) {
              aliases.push_back(json::Object{{"instruction", index},
                  {"argument", argument->getArgNo()}, {"source_type", source->getName()},
                  {"IR_type", record->getName()}, {"bytes", size.getFixedValue() / 8},
                  {"operation", instruction.getOpcodeName()}});
              ++writes; break;
            }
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
