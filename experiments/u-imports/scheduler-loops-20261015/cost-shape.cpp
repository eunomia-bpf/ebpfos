// SPDX-License-Identifier: GPL-2.0-only
// Deliberately force the stock branch on this bounded diagnostic loop to
// isolate its incremental cost. The product pass preserves proven bounds.
#include "checked_loop_backedges.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/IR/Verifier.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=3)return 2;LLVMContext context;SMDiagnostic error;
 auto module=parseIRFile(argv[1],error,context);if(!module)return 3;
 for(auto &function:*module)if(function.getName()=="after") {
  DominatorTree tree(function);LoopInfo loops(tree);
  SmallVector<std::pair<BasicBlock *,BasicBlock *>,4> edges;
  for(auto *loop:loops.getLoopsInPreorder()) {
   SmallVector<BasicBlock *,4> latches;loop->getLoopLatches(latches);
   for(auto *latch:latches)edges.push_back({latch,loop->getHeader()});
  }
  if(edges.size()!=1)return 4;
  auto *failed=BasicBlock::Create(context,"exhausted",&function);
  IRBuilder<> builder(failed);builder.CreateStore(builder.getInt32(1),builder.CreateConstInBoundsGEP2_32(module->getGlobalVariable("state")->getValueType(),module->getGlobalVariable("state"),0,1));builder.CreateRet(builder.getInt64(0));
  for(auto [latch,header]:edges) {
   auto *gate=SplitEdge(latch,header);
   auto *normal=BasicBlock::Create(context,"continue",&function,header);
   builder.SetInsertPoint(normal);builder.CreateBr(header);header->replacePhiUsesWith(gate,normal);
   auto *old=gate->getTerminator();builder.SetInsertPoint(old);
   auto *type=FunctionType::get(builder.getVoidTy(),false);
   builder.CreateCallBr(type,InlineAsm::get(type,ebpfos::CheckedLoopBackedges::assembly,"!i",true),normal,{failed});old->eraseFromParent();
  }
  function.removeFnAttr(Attribute::Memory);
 }
 if(verifyModule(*module,&errs()))return 5;
 std::error_code code;raw_fd_ostream output(argv[2],code);if(code)return 6;WriteBitcodeToFile(*module,output);return 0;
}
