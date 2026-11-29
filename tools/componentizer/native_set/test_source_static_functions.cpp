#include "llvm/Transforms/Utils/Mem2Reg.h"
#include "source_declaration_debug.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/Passes/PassBuilder.h"
// SPDX-License-Identifier: GPL-2.0-only
// Focused compiler fixture: the production declaration binder, without storage.
#include "source_static_functions.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"

static bool witnessArgumentTest(bool escaped) {
  llvm::LLVMContext context;
  llvm::SMDiagnostic error;
  std::string input = R"IR(
@__ebpfos_source_function_type_test = internal global ptr @bounded
@llvm.compiler.used = appending global [1 x ptr] [ptr @__ebpfos_source_function_type_test], section "llvm.metadata"
declare i1 @llvm.is.constant.i1(i1)
declare void @source_type_error()
define internal i64 @bounded(i64 %count) {
entry:
  %positive = icmp sge i64 %count, 0
  %known = call i1 @llvm.is.constant.i1(i1 %positive)
  %valid = and i1 %known, %positive
  br i1 %valid, label %done, label %bad
bad:
  call void @source_type_error()
  br label %done
done:
  ret i64 %count
}
define i64 @entry(i32 %count) {
  %slot = alloca i64
  %wide = zext i32 %count to i64
  store i64 %wide, ptr %slot
  %loaded = load i64, ptr %slot
  %result = call i64 @bounded(i64 %loaded)
  ret i64 %result
}
)IR";
  if (escaped) input += "@real_escape = global ptr @bounded\n";
  auto module = llvm::parseAssemblyString(input, error, context);
  if (!module) return false;
  llvm::PassBuilder builder;
  llvm::LoopAnalysisManager loops;
  llvm::FunctionAnalysisManager functions;
  llvm::CGSCCAnalysisManager calls;
  llvm::ModuleAnalysisManager modules;
  builder.registerModuleAnalyses(modules);
  builder.registerCGSCCAnalyses(calls);
  builder.registerFunctionAnalyses(functions);
  builder.registerLoopAnalyses(loops);
  builder.crossRegisterProxies(loops, functions, calls, modules);
  llvm::ModulePassManager normalization;
  normalization.addPass(llvm::createModuleToFunctionPassAdaptor(llvm::PromotePass()));
  normalization.run(*module, modules);
  ebpfos::native_set::sourceWitnessArgumentRanges(*module);
  modules.invalidate(*module, llvm::PreservedAnalyses::none());
  auto pipeline = builder.buildPerModuleDefaultPipeline(llvm::OptimizationLevel::Os);
  pipeline.run(*module, modules);
  auto *failure = module->getFunction("source_type_error");
  bool retained = failure && !failure->use_empty();
  return retained == escaped && !llvm::verifyModule(*module, &llvm::errs());
}

int main(int argc,char **argv) {
  if (argc == 4 && llvm::StringRef(argv[1]) == "--range-file") {
    llvm::LLVMContext context;
    llvm::SMDiagnostic error;
    auto module = llvm::parseIRFile(argv[2], error, context);
    if (!module) return 1;
    auto *function = module->getFunction(argv[3]);
    if (!function) return 1;
    llvm::SmallVector<llvm::CallBase *, 8> calls;
    bool candidate = ebpfos::native_set::sourceWitnessCallers(*function, calls);
    llvm::outs() << "SOURCE_WITNESS_CALLERS " << candidate << " " << calls.size() << "\n";
    for (llvm::User *user : function->users())
      llvm::outs() << "SOURCE_USER_ID " << user->getValueID() << "\n";
    ebpfos::native_set::sourceWitnessArgumentRanges(*module);
    unsigned assumptions = 0;
    for (auto &block : *function)
      for (auto &instruction : block)
        if (auto *call = llvm::dyn_cast<llvm::IntrinsicInst>(&instruction))
          assumptions += call->getIntrinsicID() == llvm::Intrinsic::assume;
    llvm::outs() << function->getName() << " " << assumptions << "\n";
    return 0;
  }

  if (argc == 2 && llvm::StringRef(argv[1]) == "--range-unit") {
    if (!witnessArgumentTest(false) || !witnessArgumentTest(true)) return 1;
    llvm::outs() << "SOURCE_WITNESS_ARGUMENTS_PASS 2\n";
    return 0;
  }

  if(argc!=4)return 2;
  llvm::LLVMContext context;llvm::SMDiagnostic diagnostic;
  auto module=llvm::parseIRFile(argv[1],diagnostic,context);
  if(!module){diagnostic.print(argv[0],llvm::errs());return 3;}
  auto changed=ebpfos::native_set::bindSourceStaticFunctions(*module,argv[2]);
  if(llvm::verifyModule(*module,&llvm::errs()))return 4;
  std::error_code error;llvm::raw_fd_ostream out(argv[3],error);
  if(error)return 5;
  llvm::WriteBitcodeToFile(*module,out);
  llvm::outs()<<changed<<'\n';return 0;
}
