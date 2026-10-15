// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic inverse only: compare the original instructions after removing
// the newly introduced single-call global boundary. Never feeds code generation.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=3)return 1;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 2;
 SmallVector<Function *,4> forwards;
 for(Function &f:*m)if(auto *scope=f.getSubprogram())
  if(scope->getUnit() && scope->getUnit()->getProducer()=="CPU storage calls")forwards.push_back(&f);
 for(Function *f:forwards) {
  if(f->size()!=1 || f->getEntryBlock().size()!=2)return 3;
  auto *native=dyn_cast<CallInst>(&f->getEntryBlock().front());if(!native || !native->getCalledFunction() || !native->getMetadata("ebpfos.native.entry"))return 4;
  for(unsigned i=0;i<f->arg_size();++i)if(native->getArgOperand(i)!=f->getArg(i))return 5;
  while(!f->use_empty()) {
   auto *call=dyn_cast<CallInst>(*f->user_begin());if(!call || call->getCalledFunction()!=f)return 6;
   call->setCalledFunction(native->getCalledFunction());call->setMetadata("ebpfos.native.entry",native->getMetadata("ebpfos.native.entry"));
  }
  f->eraseFromParent();
 }
 std::error_code ec;raw_fd_ostream out(argv[2],ec);if(ec)return 7;WriteBitcodeToFile(*m,out);outs()<<forwards.size()<<'\n';
}
