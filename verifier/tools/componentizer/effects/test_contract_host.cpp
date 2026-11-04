// SPDX-License-Identifier: GPL-2.0-only
// Exercise the actual host link preflight without publishing kernel code.
#include "../../../verifier/runtime/link/host/source_compatibility.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/raw_ostream.h"
int main() {
  auto buffer=llvm::MemoryBuffer::getSTDIN();if(!buffer)return 2;
  auto parsed=llvm::json::parse((*buffer)->getBuffer());
  if(!parsed){llvm::consumeError(parsed.takeError());return 2;}
  auto *input=parsed->getAsObject();if(!input || !input->get("old") || !input->get("new"))return 2;
  RtSourceCompatibility checker;
  checker.baseline({"entry",*input->get("old")});
  if(auto *resident=input->getArray("resident"))
    for(auto &version:*resident)checker.published({{"entry",version}});
  auto *extension=input->get("extensions");
  std::string reason;unsigned compared=0;
  int error=checker.check({{"entry",*input->get("new"),extension ? *extension : llvm::json::Value(nullptr)}},reason,compared,
    input->getBoolean("closed_syscall").value_or(false)?RtSourceCompatibility::Domain::ClosedSyscall:RtSourceCompatibility::Domain::Function);
  llvm::outs()<<llvm::json::Value(llvm::json::Object{{"allowed",!error},{"errno",error},{"reason",reason},{"compared",compared}})<<'\n';
}
