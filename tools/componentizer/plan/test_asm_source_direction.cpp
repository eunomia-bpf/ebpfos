// SPDX-License-Identifier: GPL-2.0-only
// Host query of source DF facts; no machine instruction is executed.
#include "asm_file_binding.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
int main(int argc,char **argv) {
  if (argc!=2) return 2;
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if (!module) {error.print(argv[0],errs());return 2;}
  asm_lifter::SourceDirectionFlags flags;
  json::Array sites;
  for (auto &function:*module) for (auto &instruction:instructions(function)) {
    auto *call=dyn_cast<CallBase>(&instruction);
    if (!call || !call->isInlineAsm()) continue;
    sites.push_back(json::Object{{"function",function.getName()},
        {"clear",flags.clearBefore(*call)}});
  }
  outs()<<formatv("{0:2}\n",json::Value(std::move(sites)));
}
