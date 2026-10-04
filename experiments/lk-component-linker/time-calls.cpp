// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic instrumentation around existing calls; never replay a Linux body.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <fstream>
#include <map>
using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required);
static cl::opt<std::string> Target("target", cl::Required);
static cl::opt<std::string> Collectors("collectors", cl::Required);
static cl::opt<std::string> Output("out", cl::Required);

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(Input, error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  std::ifstream table(Collectors);
  std::string owner, collector;
  std::map<std::string, std::string> names;
  while (table >> owner >> collector) names.emplace(owner, collector);
  unsigned total = 0;
  for (const auto &[name, sink] : names) {
    Function *function = module->getFunction(name);
    Function *sample = module->getFunction(sink);
    if (!function || function->isDeclaration() || !sample || sample->isDeclaration() ||
        sample->arg_size() != 2 || !sample->getReturnType()->isVoidTy()) {
      errs() << "missing owner or collector: " << name << '\n'; return 1;
    }
    SmallVector<CallInst *, 8> calls;
    for (Instruction &instruction : instructions(function))
      if (auto *call = dyn_cast<CallInst>(&instruction))
        if (call->getCalledFunction() && call->getCalledFunction()->getName() == Target)
          calls.push_back(call);
    for (CallInst *call : calls) {
      IRBuilder<> before(call), after(call->getNextNode());
      before.SetCurrentDebugLocation(call->getDebugLoc());
      after.SetCurrentDebugLocation(call->getDebugLoc());
      auto *clockType = FunctionType::get(before.getInt64Ty(), false);
      Constant *clock = ConstantExpr::getIntToPtr(before.getInt64(5), before.getPtrTy());
      Value *begin = before.CreateCall(clockType, clock);
      call->setTailCallKind(CallInst::TCK_None);
      Value *end = after.CreateCall(clockType, clock);
      Value *controlBegin = after.CreateCall(clockType, clock);
      Value *controlEnd = after.CreateCall(clockType, clock);
      auto *record = after.CreateCall(sample, {after.CreateSub(end, begin),
          after.CreateSub(controlEnd, controlBegin)});
      record->setCallingConv(sample->getCallingConv());
      ++total;
    }
    if (!calls.empty())
      for (auto kind : {Attribute::Memory, Attribute::NoSync,
                        Attribute::NoFree, Attribute::Speculatable})
        function->removeFnAttr(kind);
    outs() << "LK_TIME_CALL owner=" << name << " target=" << Target
           << " sites=" << calls.size() << '\n';
  }
  if (!total) { errs() << "no matching source call sites\n"; return 1; }
  if (verifyModule(*module, &errs())) return 1;
  std::error_code ec;
  raw_fd_ostream output(Output, ec);
  if (ec) { errs() << ec.message() << '\n'; return 1; }
  WriteBitcodeToFile(*module, output);
}
