// SPDX-License-Identifier: GPL-2.0-only
// Source effects reader; the shared resolver is also used by differential admission.
#include "../effects/source_effects_core.h"
#include "llvm/Support/Base64.h"
#include "llvm/Bitcode/BitcodeWriter.h"
using namespace llvm;
using namespace ebpfos::effects::source;
static cl::opt<std::string> Input("input", cl::Required);
static cl::opt<std::string> Root("function", cl::init(""));
static cl::opt<std::string> Output("output", cl::Required);
static cl::opt<bool> Differential("differential",cl::desc("Retain source IR for paired dependence slicing"));
static cl::opt<bool> Inventory("inventory",cl::desc("Emit direct whole-image calls and source protocol uses as CSV"));
static cl::opt<bool> CodeData("code-data",cl::desc("Audit executable source bodies and data independently of debug metadata"));
static cl::opt<bool> RecordChoices("record-choices", cl::desc("List source-typed record pointer choices for focused effect queries"));
static cl::opt<bool> LoadedRecords("loaded-records", cl::desc("List source-typed record pointer loads for focused effect queries"));
static cl::opt<std::string> MemoryDiagnostics("memory-diagnostics", cl::desc("Write unresolved source memory accesses as diagnostic JSON"));
static cl::opt<std::string> AssemblyDiagnostics("assembly-diagnostics", cl::desc("Write source inline assembly sites as diagnostic JSON"));
static cl::opt<std::string> AddressDiagnostics("address-diagnostics", cl::desc("Write source pointer/integer conversions as diagnostic JSON"));
static cl::opt<std::string> UnionDiagnostics("union-diagnostics", cl::desc("Write source union and negative-offset accesses as diagnostic JSON"));
static cl::opt<bool> SharedState("shared-state", cl::desc("Compare shared storage effects; allow an entry return change"));
static cl::opt<bool> LinuxPrimitives("linux-primitives", cl::desc("Assume stock Linux spin_lock/unlock, RCU read-side and get_file/fput contracts"));

static Options readerOptions() {
  return {Root.getValue(),SharedState.getValue(),LinuxPrimitives.getValue(),
    MemoryDiagnostics.getValue(),AssemblyDiagnostics.getValue(),AddressDiagnostics.getValue(),UnionDiagnostics.getValue()};
}

#include "../effects/inventory.h"

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = parseIRFile(Input, diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  if (CodeData) {
    json::Object globals,functions,aliases;
    for (auto &alias:module->aliases()) {
      aliases[alias.getName()]=json::Object{{"type",codeType(alias.getValueType())},
          {"linkage",unsigned(alias.getLinkage())},{"target",codeConstant(alias.getAliasee())}};
    }
    for (auto &resolver:module->ifuncs()) {
      aliases[resolver.getName()]=json::Object{{"type",codeType(resolver.getValueType())},
          {"linkage",unsigned(resolver.getLinkage())},{"resolver",codeConstant(resolver.getResolver())}};
    }
    for (auto &global:module->globals()) {
      globals[global.getName()]=json::Object{{"type",codeType(global.getValueType())},
          {"declaration",global.isDeclaration()},{"constant",global.isConstant()},
          {"address_space",global.getAddressSpace()},{"alignment",global.getAlign().valueOrOne().value()},
          {"section",global.getSection()},{"linkage",unsigned(global.getLinkage())},
          {"thread_local",unsigned(global.getThreadLocalMode())},
          {"initializer",global.hasInitializer() ? codeConstant(global.getInitializer()) : ""}};
    }
    for (auto &function:*module) if (!function.isDeclaration()) {
      json::Array parameters;
      for (unsigned index=0;index<function.arg_size();++index) parameters.push_back(codeAttributes(function.getAttributes().getParamAttrs(index)));
      functions[function.getName()]=json::Object{{"type",codeType(function.getFunctionType())},
          {"attributes",codeAttributes(function.getAttributes().getFnAttrs())},
          {"return_attributes",codeAttributes(function.getAttributes().getRetAttrs())},{"parameter_attributes",std::move(parameters)},
          {"calling_convention",unsigned(function.getCallingConv())},
          {"linkage",unsigned(function.getLinkage())}};
    }
    std::error_code error;raw_fd_ostream output(Output,error);
    if (error) { errs()<<error.message()<<'\n';return 2; }
    output<<json::Value(json::Object{{"target",module->getTargetTriple()},
        {"data_layout",module->getDataLayoutStr()},{"module_assembly",module->getModuleInlineAsm()},
        {"globals",std::move(globals)},{"functions",std::move(functions)},{"aliases",std::move(aliases)}})<<'\n';
    return 0;
  }
  if (RecordChoices || LoadedRecords) {
    if (RecordChoices && LoadedRecords) { errs() << "select one source layout query\n";return 2; }
    Reader reader(*module,readerOptions());
    json::Array choices;
    unsigned functions = 0;
    for (auto &function : *module) {
      if (function.isDeclaration()) continue;
      ++functions;
      unsigned site = 0;
      for (auto &instruction : instructions(function)) {
        ++site;
        if (!instruction.getType()->isPointerTy()) continue;
        DIType *type = nullptr;
        if (LoadedRecords) {
          auto *load = dyn_cast<LoadInst>(&instruction);
          if (!load) continue;
          SmallPtrSet<const LoadInst *, 16> active;
          type = reader.loadedRecord(*load, active);
        } else {
          if (!isa<PHINode>(instruction) && !isa<SelectInst>(instruction)) continue;
          SmallPtrSet<const Value *, 32> active;
          DenseMap<const Value *, DIType *> known;
          type = reader.recordChoice(&instruction, active, known);
        }
        if (!type) continue;
        auto *record = cast<DICompositeType>(storageType(type));
        choices.push_back(json::Object{{"function", function.getName()}, {"instruction", site},
            {"operation", instruction.getOpcodeName()}, {"source_record", record->getName()},
            {"source_bits", record->getSizeInBits()}});
      }
    }
    std::error_code error;raw_fd_ostream output(Output, error);
    if (error) { errs() << error.message() << '\n';return 2; }
    output << json::Value(json::Object{{"functions", functions}, {LoadedRecords ? "loads" : "choices", std::move(choices)}}) << '\n';
    return 0;
  }
  if(Inventory) {
    if(!Root.empty() || SharedState || LinuxPrimitives) {
      errs()<<"--inventory is separate from per-export compatibility contracts\n";return 2;
    }
    std::error_code error;raw_fd_ostream output(Output,error);
    if(error){errs()<<error.message()<<'\n';return 2;}
    inventory(*module,output);return 0;
  }
  if(Root.empty()){errs()<<"--function or --inventory is required\n";return 2;}
  auto *function = module->getFunction(Root);
  if(!function)function=ebpfos::native_set::materializeNativeAlias(*module,Root);
  if (!function || function->isDeclaration()) { errs() << "source definition unavailable\n"; return 2; }
  if(Differential) {
    if(!SharedState) {errs()<<"--differential requires --shared-state\n";return 2;}
    SmallVector<char,0> bytes;raw_svector_ostream bitcode(bytes);WriteBitcodeToFile(*module,bitcode);
    std::error_code error;raw_fd_ostream output(Output,error);if(error)return 2;
    output<<json::Value(json::Object{{"format",2},{"comparison","differential-shared-state"},
      {"function",Root.getValue()},{"linux_primitives",LinuxPrimitives.getValue()},{"ir",encodeBase64(bytes)}})<<'\n';return 0;
  }
  Reader reader(*module,readerOptions());
  std::error_code error;
  raw_fd_ostream output(Output, error);
  if (error) { errs() << error.message() << '\n'; return 2; }
  output << json::Value(reader.report(*function)) << '\n';
  if (!MemoryDiagnostics.empty()) {
    raw_fd_ostream diagnostics(MemoryDiagnostics, error);
    if (error) { errs() << error.message() << '\n';return 2; }
    diagnostics << json::Value(std::move(reader.missingMemory)) << '\n';
  }
  if (!AssemblyDiagnostics.empty()) {
    raw_fd_ostream diagnostics(AssemblyDiagnostics, error);
    if (error) { errs() << error.message() << '\n';return 2; }
    diagnostics << json::Value(std::move(reader.assemblySites)) << '\n';
  }
  if (!AddressDiagnostics.empty()) {
    raw_fd_ostream diagnostics(AddressDiagnostics, error);
    if (error) { errs() << error.message() << '\n';return 2; }
    diagnostics << json::Value(std::move(reader.addressSites)) << '\n';
  }
  if (!UnionDiagnostics.empty()) {
    raw_fd_ostream diagnostics(UnionDiagnostics, error);
    if (error) { errs() << error.message() << '\n';return 2; }
    diagnostics << json::Value(std::move(reader.unionSites)) << '\n';
  }
  return 0;
}
