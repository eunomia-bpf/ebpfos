// SPDX-License-Identifier: GPL-2.0-only
// Link a BTF-generated conversion into an ordinary BPF epoch callback.
#include "group_migration.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/LegacyPassManager.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Transforms/IPO/AlwaysInliner.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc==5&&StringRef(argv[1])=="--group")return groupMigration(argv[2],argv[3],argv[4]);
 if(argc!=6){errs()<<"link-migration CALLBACK.bc CONVERSION.bc SYMBOL OUTPUT.bc REPORT.json\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;
 auto callback=parseIRFile(argv[1],diagnostic,context),conversion=parseIRFile(argv[2],diagnostic,context);
 if(!callback||!conversion){diagnostic.print(argv[0],errs());return 1;}
 if(!StringRef(callback->getTargetTriple()).starts_with("bpf") ||
    !callback->getDataLayout().isLittleEndian() || !conversion->getDataLayout().isLittleEndian() ||
    callback->getDataLayout().getPointerSize()!=8 || conversion->getDataLayout().getPointerSize()!=8) {
  errs()<<"matching little-endian 64-bit migration ABI required\n";return 1;
 }
 auto *body=conversion->getFunction(argv[3]),*import=callback->getFunction(argv[3]);
 if(!body||body->isDeclaration()||!import||!import->isDeclaration()||import->use_empty()||
    body->getFunctionType()!=import->getFunctionType()||body->getCallingConv()!=import->getCallingConv()) {
  errs()<<"callback needs the generated conversion's exact declaration\n";return 1;
 }
 // The emitter's memory operations have explicit offsets, widths and alignment.
 // Retarget those operations, then let LLVM and the upstream BPF backend lower
 // them. No native converter or per-object conversion import remains.
 conversion->setTargetTriple(callback->getTargetTriple());
 conversion->setDataLayout(callback->getDataLayout());
 body->removeFnAttr(Attribute::NoInline);body->addFnAttr(Attribute::AlwaysInline);
 body->removeFnAttr("target-cpu");body->removeFnAttr("target-features");
 if(Linker::linkModules(*callback,std::move(conversion)))return 1;
 legacy::PassManager inlineConversion;inlineConversion.add(createAlwaysInlinerLegacyPass());
 inlineConversion.run(*callback);
 body=callback->getFunction(argv[3]);
 if(body&&!body->use_empty()){errs()<<"generated conversion did not inline completely\n";return 1;}
 if(body)body->eraseFromParent();
 LoopAnalysisManager loops;FunctionAnalysisManager functions;CGSCCAnalysisManager calls;ModuleAnalysisManager modules;
 PassBuilder builder;builder.registerModuleAnalyses(modules);builder.registerCGSCCAnalyses(calls);
 builder.registerFunctionAnalyses(functions);builder.registerLoopAnalyses(loops);builder.crossRegisterProxies(loops,functions,calls,modules);
 auto pipeline=builder.buildPerModuleDefaultPipeline(OptimizationLevel::O2);pipeline.run(*callback,modules);
 if(verifyModule(*callback,&errs()))return 1;
 std::error_code error;raw_fd_ostream output(argv[4],error);if(error)return 1;
 WriteBitcodeToFile(*callback,output);output.flush();
 raw_fd_ostream report(argv[5],error);if(error)return 1;
 report<<json::Value(json::Object{{"conversion",argv[3]},
  {"native_conversion_import",false},{"scope","inlined BTF conversion; population and publication contracts remain caller obligations"}})<<'\n';
 return 0;
}
