// SPDX-License-Identifier: GPL-2.0-only
#include "image_nonnull_arguments.h"
#include "image_nonnull_assembly.h"
#include "image_global_pointer_cells.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/ModuleSlotTracker.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
static cl::opt<std::string> Input(cl::Positional, cl::Required, cl::desc("linked source IR"));
static cl::opt<bool> Complete("complete-image",cl::desc("close noninterposable definitions within this complete image"));
static cl::list<std::string> Explain("explain",cl::desc("emit source caller facts for this definition to stderr"));
static cl::opt<std::string> CellTable("global-pointer-cells",cl::desc("write closed global pointer cell facts to this TSV"));
static std::string operandText(Value *value, ModuleSlotTracker &slots) {
  std::string text; raw_string_ostream output(text);
  value->printAsOperand(output,true,slots); output.flush();
  if (text.size() > 240) text.resize(240);
  for (char &character : text) if (character == '\t' || character == '\n' || character == '\r') character = ' ';
  return text;
}
static StringRef failureClass(Value *value) {
  if (isa<ConstantPointerNull>(value)) return "literal-null";
  if (isa<UndefValue>(value) || isa<PoisonValue>(value)) return "undef-or-poison";
  auto *operation = dyn_cast<Operator>(value);
  if (operation && operation->getOpcode() == Instruction::IntToPtr) return "integer-address";
  if (isa<LoadInst>(value)) return "unproved-load-producer";
  if (isa<CallBase>(value)) return "unproved-call-producer";
  if (isa<Argument>(value)) return "unproved-caller-formal";
  if (isa<GEPOperator>(value)) return "unproved-pointer-offset";
  if (isa<PHINode>(value) || isa<SelectInst>(value)) return "unproved-value-join";
  return "unproved-pointer-source";
}
int main(int argc,char **argv) {
  cl::ParseCommandLineOptions(argc,argv,"image-wide source argument nullability report\n");
  LLVMContext context; SMDiagnostic diagnostic;
  auto module = parseIRFile(Input,diagnostic,context);
  if (!module) {diagnostic.print(argv[0],errs());return 1;}
  ebpfos::ImageNonnullOptions options; options.completeImage = Complete;
  auto assembly = ebpfos::collectImageNonnullAssembly(*module);
  options.openCallers = [&](const Function &function) {return assembly.opens(function);};
  ebpfos::ImageGlobalCellOptions cellOptions; cellOptions.completeImage = Complete;
  auto cells = ebpfos::collectImageGlobalPointerCells(*module,cellOptions);
  options.nonnullGlobalLoad = [&](const LoadInst &load) {return ebpfos::globalCellNonnullAt(load,cells);};
  if (!CellTable.empty()) {
    std::error_code failure; raw_fd_ostream output(CellTable,failure);
    if (failure) {errs() << failure.message() << '\n';return 2;}
    output << "cell\tloads\tstores\tinitializer_nonnull\tstores_nonnull\tclosed\tinferred_nonnull\ttargets\treason\n";
    for (const auto &cell : cells.cells)
      output << cell.cell->getName() << '\t' << cell.loads.size() << '\t' << cell.stores.size()
             << '\t' << unsigned(cell.initializerNonnull) << '\t' << unsigned(cell.storesNonnull)
             << '\t' << unsigned(cell.closed) << '\t' << unsigned(cell.inferred) << '\t'
             << cell.targets.size() << '\t' << cell.reason << '\n';
  }
  errs() << "GLOBAL_POINTER_CELLS\tcells=" << cells.cells.size()
         << "\tclosed_nonnull_loads=" << cells.nonnullLoads.size() << '\n';
  auto result = ebpfos::inferImageNonnullArguments(*module,options);
  outs() << "function\targument\tcallers\tinferred_nonnull\treason\n";
  SmallPtrSet<const Argument *,32> facts;
  for (const auto &record : result.arguments) {
    outs() << record.function->getName() << '\t' << record.argument << '\t'
           << record.callers << '\t' << unsigned(record.inferred) << '\t' << record.reason << '\n';
    if (record.inferred) facts.insert(record.function->getArg(record.argument));
  }
  errs() << "ASSEMBLY\ttemplates=" << assembly.templates << "\tfailed_templates=" << assembly.failedTemplates
         << "\tunresolved_transfers=" << assembly.unresolvedTransfers << "\treferences=" << assembly.references
         << "\traw_code_templates=" << assembly.rawCodeTemplates << "\tmodule_code_bytes=" << unsigned(assembly.moduleCodeBytes)
         << "\tmodule_failed=" << unsigned(assembly.moduleFailed) << "\tmodule_diagnostics=" << assembly.moduleDiagnostics
         << "\topen_exported_scope=" << unsigned(assembly.openExportedScope) << '\n';
  for (const auto &source : assembly.unresolvedSources) errs() << "OPEN_ASSEMBLY_SOURCE\t" << source << '\n';
  errs() << "SUMMARY\tfunctions=" << module->size() << "\tpointer_arguments="
         << result.arguments.size() << "\tinferred=" << result.inferred
         << "\trounds=" << result.rounds << "\tcomplete_image=" << unsigned(Complete) << '\n';
  SmallPtrSet<Function *,8> targets;
  for (const std::string &name : Explain) {
    Function *function = module->getFunction(name);
    if (!function) {errs() << "MISSING\t" << name << '\n';continue;}
    targets.insert(function);
  }
  DenseMap<Function *,std::unique_ptr<DominatorTree>> dominators;
  errs() << "CALLER\tcallee\targument\tcaller\tnonnull_source\tfact\tline\toperand\n";
  ModuleSlotTracker slots(module.get(),false);
  for (Function &function : *module) for (Instruction &instruction : instructions(function)) {
    auto *call = dyn_cast<CallBase>(&instruction);
    if (!call) continue;
    auto *callee = dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
    if (!targets.count(callee)) continue;
    slots.incorporateFunction(function);
    auto &dominance = dominators[&function];
    if (!dominance) dominance = std::make_unique<DominatorTree>(function);
    for (Argument &argument : callee->args()) {
      if (!argument.getType()->isPointerTy() || argument.getArgNo() >= call->arg_size()) continue;
      Value *source = call->getArgOperand(argument.getArgNo());
      bool nonnull = ebpfos::sourceNonnullAt(source,*call,*dominance,facts,options);
      errs() << "CALLER\t" << callee->getName() << '\t' << argument.getArgNo()
             << '\t' << function.getName() << '\t' << unsigned(nonnull) << '\t'
             << (nonnull ? StringRef("source-nonnull-evidence") : failureClass(source))
             << '\t' << (call->getDebugLoc() ? call->getDebugLoc().getLine() : 0)
             << '\t' << operandText(source,slots) << '\n';
    }
  }
}
