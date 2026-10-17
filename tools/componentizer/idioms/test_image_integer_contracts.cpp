// SPDX-License-Identifier: GPL-2.0-only
#include "image_integer_contracts.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/IPO/GlobalDCE.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <fstream>
#include <set>
using namespace llvm;
static cl::opt<std::string> Input("input",cl::Required),Out("out",cl::Required),Facts("facts");
static cl::list<std::string> Select("select",cl::CommaSeparated);
static cl::opt<bool> Describe("describe"),Infer("infer"),Clear("clear"),Repeat("repeat");
int main(int argc,char **argv) {
  cl::ParseCommandLineOptions(argc,argv);
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(Input,error,context);
  if(!module){error.print(argv[0],errs());return 1;}
  if(Clear)for(Function &function:*module)for(Argument &argument:function.args())
    function.removeParamAttr(argument.getArgNo(),ebpfos::ClosedImageIntegerAttribute);
  if(Infer) {
    auto result=ebpfos::retainClosedImageIntegerArguments(*module);
    if(!Facts.empty()) {
      std::error_code ec;raw_fd_ostream output(Facts,ec);if(ec)return 2;
      result.write(output);
    }
    if(Repeat) {
      std::string before,after;raw_string_ostream a(before),b(after);
      module->print(a,nullptr);ebpfos::retainClosedImageIntegerArguments(*module);module->print(b,nullptr);
      if(before!=after)return 3;
    }
  }
  if(!Select.empty()) {
    // Preserve aliases through inference, then resolve them for extraction;
    // an alias cannot remain attached to an outside declaration-only body.
    SmallVector<GlobalAlias *,16> aliases;
    for(GlobalAlias &alias:module->aliases())aliases.push_back(&alias);
    for(auto *alias:aliases){alias->replaceAllUsesWith(alias->getAliasee());alias->eraseFromParent();}
    std::set<std::string> selected(Select.begin(),Select.end());ValueToValueMapTy map;
    module=CloneModule(*module,map,[&](const GlobalValue *value){
      auto *function=dyn_cast<Function>(value);
      return !function || selected.count(function->getName().str());
    });
    // This is scoped extraction, never a second copy of the complete image.
    for(GlobalVariable &global:module->globals())if(!global.isDeclaration())
      global.setLinkage(GlobalValue::InternalLinkage);
    for(Function &function:*module)if(selected.count(function.getName().str()))
      function.setLinkage(GlobalValue::ExternalLinkage);
    ModuleAnalysisManager analyses;PassBuilder builder;builder.registerModuleAnalyses(analyses);
    GlobalDCEPass().run(*module,analyses);
  }
  if(Describe)outs()<<"SOURCE_INTEGER_CONTRACTS "<<ebpfos::describeClosedImageIntegerArguments(*module)<<'\n';
  if(verifyModule(*module,&errs()))return 4;
  std::error_code ec;raw_fd_ostream output(Out,ec);if(ec)return 5;
  WriteBitcodeToFile(*module,output);return 0;
}
