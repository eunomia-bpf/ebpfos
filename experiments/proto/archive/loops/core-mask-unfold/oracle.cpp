// SPDX-License-Identifier: GPL-2.0-only
// Standard C ABI wrapper around the original canonical native LLVM body.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char**argv) {
  if(argc!=3)return 2;
  LLVMContext ctx;SMDiagnostic diag;auto m=parseIRFile(argv[1],diag,ctx);
  if(!m){diag.print(argv[0],errs());return 3;}
  auto*f=m->getFunction("hrtimer_bases_first");if(!f)return 4;
  f->setName("native_source_body");
  auto*w=Function::Create(f->getFunctionType(),GlobalValue::ExternalLinkage,"native_timer",*m);
  IRBuilder<> b(BasicBlock::Create(ctx,"entry",w));SmallVector<Value*,4> args;
  for(auto&a:w->args())args.push_back(&a);
  auto*c=b.CreateCall(f,args);c->setCallingConv(f->getCallingConv());b.CreateRetVoid();
  const auto&dl=m->getDataLayout();auto*cpu=StructType::getTypeByName(ctx,"struct.hrtimer_cpu_base");
  auto*clock=StructType::getTypeByName(ctx,"struct.hrtimer_clock_base");
  auto*head=StructType::getTypeByName(ctx,"struct.rb_root_cached");
  auto*cl=dl.getStructLayout(clock);
  outs()<<"field,offset_or_size\ncpu_bytes,"<<dl.getTypeAllocSize(cpu)<<"\nclock_start,"<<dl.getStructLayout(cpu)->getElementOffset(15)
   <<"\nclock_stride,"<<dl.getTypeAllocSize(clock)<<"\nexpires_next,"<<cl->getElementOffset(4)
   <<"\noffset,"<<cl->getElementOffset(7)<<"\nnext_timer,"<<cl->getElementOffset(6)+dl.getStructLayout(head)->getElementOffset(1)<<'\n';
  if(verifyModule(*m,&errs()))return 5;
  std::error_code ec;raw_fd_ostream output(argv[2],ec,sys::fs::OF_None);if(ec)return 6;WriteBitcodeToFile(*m,output);
}
