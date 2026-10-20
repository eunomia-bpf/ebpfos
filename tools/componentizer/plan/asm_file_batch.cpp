// SPDX-License-Identifier: GPL-2.0-only
// Standalone batch and a module-pass entry point for WK's preparation stage.
#include "asm_file_batch.h"
#include "asm_file_closure.h"
#include "../idioms/image_nonnull_assembly.h"
#include "../idioms/image_global_pointer_cells.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include <cstdlib>
using namespace llvm;
using namespace asm_lifter;
namespace {
Expected<json::Value> readCatalog(StringRef path) {
  auto buffer=MemoryBuffer::getFile(path);
  if (!buffer) return errorCodeToError(buffer.getError());
  return json::parse((*buffer)->getBuffer());
}
Expected<AssemblyBatchResult> run(Module &module,StringRef catalogPath,StringRef featuresPath,StringRef imagePath,bool inputsOnly=false) {
  auto catalog=readCatalog(catalogPath);if (!catalog) return catalog.takeError();
  auto *root=catalog->getAsObject();auto *rows=root?root->getArray("functions"):nullptr;
  if (!rows) return createStringError(inconvertibleErrorCode(),"catalog needs a functions array");
  auto features=readMachineFeatures(featuresPath);if (!features) return features.takeError();
  std::unique_ptr<MemoryBuffer> bytes;
  std::unique_ptr<object::ObjectFile> image;
  if (!imagePath.empty() && imagePath!="none") {
    auto input=imagePath=="-"?MemoryBuffer::getSTDIN():MemoryBuffer::getFile(imagePath);
    if (!input) return errorCodeToError(input.getError());
    bytes=std::move(*input);
    auto parsed=object::ObjectFile::createObjectFile(bytes->getMemBufferRef());
    if (!parsed) return parsed.takeError();image=std::move(*parsed);
  }
  std::map<std::string,ObjectSymbol> symbols;
  if (auto path=root->getString("linker_map")) symbols=readLinkerSymbols(*path);
  if (inputsOnly) {
    AssemblyBatchResult result;
    if (image && !symbols.empty()) {
      std::set<std::string> selection;
      for (auto &value:*rows)
        if (auto *row=value.getAsObject())
          if (auto name=row->getString("function")) selection.insert(name->str());
      AssemblyCallIndex index(module,selection,*features);
      NativeCallerRegisters facts(*image,symbols,&*features);
      result.nativeInlineRegisterOwners.clear();
      result.nativeInlineRegisterSites=bindNativeInlineRegisters(index,facts,symbols,result.nativeInlineRegisterOwners);
    }
    return result;
  }
  return liftAssemblyBatch(module,*rows,*features,image.get(),symbols.empty()?nullptr:&symbols);
}
Error writeReport(AssemblyBatchResult &result,StringRef path) {
  json::Array definitions,auxiliaries,callers;json::Object failures;
  for (auto *function:result.definitions) definitions.push_back(function->getName());
  for (auto *function:result.auxiliaries) auxiliaries.push_back(function->getName());
  for (auto &name:result.reboundCallers) callers.push_back(name);
  unsigned aliases=0,unavailable=0,existing=0,lifted=0,variants=0;
  for (auto &value:result.functions) {
    auto &row=*value.getAsObject();
    lifted+=row.getBoolean("lifted").value_or(false);
    if (auto *contexts=row.getArray("caller_variants")) variants+=contexts->size();
    if (row.getString("status")=="assembly alias") ++aliases;
    if (row.getString("status")=="existing IR body") ++existing;
    if (row.getString("status")!="unavailable") continue;
    ++unavailable;
    StringRef failure=row.getString("failure").value_or("unknown");
    failures[failure]=failures.getInteger(failure).value_or(0)+1;
  }
  std::error_code ec;raw_fd_ostream output(path,ec);if (ec) return errorCodeToError(ec);
  output<<formatv("{0:2}\n",json::Value(json::Object{{"schema",1},
      {"selected",int64_t(result.functions.size())},{"lifted",lifted},{"caller_variants",variants},
      {"assembly_aliases",aliases},{"unavailable",unavailable},
      {"existing_ir_bodies",existing},{"native_inline_register_sites",result.nativeInlineRegisterSites},
      {"native_inline_register_owners",std::move(result.nativeInlineRegisterOwners)},
      {"admission_measured",false},{"definitions",std::move(definitions)},
      {"auxiliary_definitions",std::move(auxiliaries)},
      {"rebound_callers",std::move(callers)},{"failure_clusters",std::move(failures)},
      {"functions",std::move(result.functions)}}));
  return Error::success();
}
Error writeOverlay(Module &source,AssemblyBatchResult &result,StringRef path) {
  auto overlay=assemblyOverlay(source,result.definitions);
  if (verifyModule(*overlay,&errs())) return createStringError(inconvertibleErrorCode(),"invalid assembly overlay");
  std::error_code ec;raw_fd_ostream output(path,ec);if (ec) return errorCodeToError(ec);
  WriteBitcodeToFile(*overlay,output);return Error::success();
}
#ifdef EBPFOS_ASM_BATCH_PLUGIN
StringRef env(const char *name) {const char *value=std::getenv(name);return value?value:"";}
// WK invokes this on its complete source module before MC register variants
// are created. Consume U's source analysis, not optimizer pointer attributes.
// Unit preparation still recomputes these revocable facts after bindings.
struct ImageNonnullSource : PassInfoMixin<ImageNonnullSource> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    ebpfos::ImageNonnullOptions options;options.completeImage=true;
    auto assembly=ebpfos::collectImageNonnullAssembly(module);
    options.openCallers=[&](const Function &function){return assembly.opens(function);};
    ebpfos::ImageGlobalCellOptions cellOptions;cellOptions.completeImage=true;
    auto cells=ebpfos::collectImageGlobalPointerCells(module,cellOptions);
    options.nonnullGlobalLoad=[&](const LoadInst &load){return ebpfos::globalCellNonnullAt(load,cells);};
    auto facts=ebpfos::inferImageNonnullArguments(module,options);
    errs()<<"IMAGE_NONNULL_SOURCE arguments="<<facts.inferred<<" rounds="<<facts.rounds
          <<" assembly_open_exports="<<assembly.openExportedScope
          <<" closed_global_cell_loads="<<cells.nonnullLoads.size()<<'\n';
    return PreservedAnalyses::none();
  }
};
struct AssemblyFileBatch : PassInfoMixin<AssemblyFileBatch> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    StringRef catalog=env("EBPFOS_ASM_FILES_CATALOG");
    if (catalog.empty()) report_fatal_error("assembly batch needs EBPFOS_ASM_FILES_CATALOG");
    auto result=::run(module,catalog,env("EBPFOS_ASM_FILES_FEATURES"),env("EBPFOS_ASM_FILES_IMAGE"));
    if (!result) report_fatal_error(Twine(toString(result.takeError())));
    if (verifyModule(module,&errs())) report_fatal_error("invalid module after assembly batch");
    if (auto path=env("EBPFOS_ASM_FILES_OVERLAY");!path.empty())
      if (auto error=writeOverlay(module,*result,path)) report_fatal_error(Twine(toString(std::move(error))));
    if (auto path=env("EBPFOS_ASM_FILES_REPORT");!path.empty())
      if (auto error=writeReport(*result,path)) report_fatal_error(Twine(toString(std::move(error))));
    return PreservedAnalyses::none();
  }
};
#endif
}
#ifdef EBPFOS_ASM_BATCH_PLUGIN
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"assembly-file-batch",LLVM_VERSION_STRING,[](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &passes,
                                               ArrayRef<PassBuilder::PipelineElement>) {
      if (name=="ebpfos-image-nonnull-source") {
        passes.addPass(ImageNonnullSource());return true;
      }
      if (name!="ebpfos-asm-file-batch") return false;
      passes.addPass(AssemblyFileBatch());return true;
    });
  }};
}
#else
Error bindImageOperations(Module &module,StringRef pluginPath) {
  // Use the same image-BTF binding pass as WK, including its authoritative
  // missing-descriptor entries. The standalone entry must not guess IDs.
  auto plugin=PassPlugin::Load(pluginPath.str());
  if (!plugin) return plugin.takeError();
  PassBuilder builder;
  plugin->registerPassBuilderCallbacks(builder);
  LoopAnalysisManager loops;FunctionAnalysisManager functions;
  CGSCCAnalysisManager callGraph;ModuleAnalysisManager modules;
  builder.registerLoopAnalyses(loops);builder.registerFunctionAnalyses(functions);
  builder.registerCGSCCAnalyses(callGraph);builder.registerModuleAnalyses(modules);
  builder.crossRegisterProxies(loops,functions,callGraph,modules);
  ModulePassManager passes;
  if (auto error=builder.parsePassPipeline(passes,"ebpfos-koperation-bindings,verify"))
    return error;
  passes.run(module,modules);
  return Error::success();
}
int main(int argc,char **argv) {
  bool inputsOnly=false;StringRef bindingsPlugin,closurePath;
  bool valid=argc>=7;
  for (int i=7;valid && i<argc;++i) {
    StringRef option=argv[i];
    if (option=="--native-inline-registers-only") inputsOnly=true;
    else if (option=="--kop-bindings-plugin" && i+1<argc && bindingsPlugin.empty()) bindingsPlugin=argv[++i];
    else if (option=="--closure-report" && i+1<argc && closurePath.empty()) closurePath=argv[++i];
    else valid=false;
  }
  if (!valid) {
    errs()<<"usage: asm-file-batch INPUT.bc CATALOG.json FEATURES.tsv IMAGE.elf|-|none ASSEMBLY.bc REPORT.json [--kop-bindings-plugin PLUGIN.so] [--closure-report REPORT.json] [--native-inline-registers-only]\n";
    return 2;
  }
  LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
  if (!module) {diagnostic.print(argv[0],errs());return 1;}
  if (!bindingsPlugin.empty())
    if (auto error=bindImageOperations(*module,bindingsPlugin)) {
      errs()<<toString(std::move(error))<<'\n';return 1;
    }
  AssemblyClosureSnapshot::Names image;
  std::optional<AssemblyClosureSnapshot> before;
  if (!closurePath.empty()) {
    auto catalog=readCatalog(argv[2]);if (!catalog) {errs()<<toString(catalog.takeError());return 1;}
    auto *root=catalog->getAsObject();auto *rows=root?root->getArray("functions"):nullptr;
    if (!rows) {errs()<<"catalog needs a functions array\n";return 1;}
    std::map<std::string,ObjectSymbol> symbols;
    if (auto path=root->getString("linker_map")) symbols=readLinkerSymbols(*path);
    for (auto &function:*module)
      if (!function.isDeclaration() && !function.isIntrinsic() &&
          (symbols.empty() || symbols.count(function.getName().str()))) image.insert(function.getName().str());
    for (const auto &value:*rows) if (auto *row=value.getAsObject())
      if (auto name=row->getString("function")) image.insert(name->str());
    before=AssemblyClosureSnapshot::measure(*module,image);
  }
  auto result=run(*module,argv[2],argv[3],argv[4],inputsOnly);
  if (!result) {errs()<<toString(result.takeError())<<'\n';return 1;}
  if (verifyModule(*module,&errs())) return 1;
  if (inputsOnly) {
    std::error_code ec;raw_fd_ostream output(argv[5],ec);
    if (ec) {errs()<<ec.message();return 1;}
    WriteBitcodeToFile(*module,output);
  } else if (auto error=writeOverlay(*module,*result,argv[5])) {errs()<<toString(std::move(error));return 1;}
  if (auto error=writeReport(*result,argv[6])) {errs()<<toString(std::move(error));return 1;}
  if (before) {
    auto after=AssemblyClosureSnapshot::measure(*module,image);
    std::error_code ec;raw_fd_ostream output(closurePath,ec);
    if (ec) {errs()<<ec.message();return 1;}
    output<<formatv("{0:2}\n",json::Value(before->compare(after)));
  }
  // Body failures belong in the batch, rather than aborting the whole image.
  return 0;
}
#endif
