// SPDX-License-Identifier: GPL-2.0-only
#include "checked_loop_iterator_state.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <iostream>
using namespace llvm;
int main() {
 const std::string declarations=R"IR(
target datalayout="e-p:64:64-i64:64-n32:64"
declare i32 @bpf_iter_num_new(ptr,i32,i32) section ".ksyms"
declare ptr @bpf_iter_num_next(ptr) section ".ksyms"
declare void @bpf_iter_num_destroy(ptr) section ".ksyms"
declare void @llvm.lifetime.start.p0(i64 immarg,ptr nocapture)
declare void @llvm.lifetime.end.p0(i64 immarg,ptr nocapture)
declare void @escape(ptr)
)IR";
 struct Case {const char *name;std::string blocks;bool known;unsigned releases;};
 const std::string allocate="entry:\n %a=alloca [2 x i64],align 8\n %b=getelementptr i64,ptr %a,i64 1\n";
 const std::string first=" %n=call i32 @bpf_iter_num_new(ptr %a,i32 0,i32 16)\n";
 const std::string second=" %m=call i32 @bpf_iter_num_new(ptr %b,i32 0,i32 16)\n";
 const std::string tail=" br label %latch\nlatch: ret void\n";
 Case cases[]={
  {"one-live",allocate+first+tail,true,1},
  {"two-live",allocate+first+second+tail,true,2},
  {"lifetime-marked",allocate+" call void @llvm.lifetime.start.p0(i64 16,ptr %a)\n"+first+second+" br i1 %q,label %latch,label %done\ndone:\n call void @bpf_iter_num_destroy(ptr %b)\n call void @bpf_iter_num_destroy(ptr %a)\n call void @llvm.lifetime.end.p0(i64 16,ptr %a)\n ret void\nlatch: ret void\n",true,2},
  {"destroyed-inner",allocate+first+second+" call void @bpf_iter_num_destroy(ptr %b)\n"+tail,true,1},
  {"destroyed-all",allocate+first+" call void @bpf_iter_num_destroy(ptr %a)\n"+tail,true,0},
  {"loop-reinitialize",allocate+first+second+" br label %loop\nloop:\n %v=call ptr @bpf_iter_num_next(ptr %a)\n br i1 %q,label %restart,label %latch\nrestart:\n call void @bpf_iter_num_destroy(ptr %a)\n %r=call i32 @bpf_iter_num_new(ptr %a,i32 0,i32 16)\n br label %loop\nlatch: ret void\n",true,2},
  {"joined-same",allocate+" br i1 %q,label %left,label %right\nleft:\n"+first+" br label %latch\nright:\n %r=call i32 @bpf_iter_num_new(ptr %a,i32 0,i32 16)\n br label %latch\nlatch: ret void\n",true,1},
  {"joined-conditional",allocate+" br i1 %q,label %left,label %right\nleft:\n"+first+" br label %latch\nright: br label %latch\nlatch: ret void\n",false,0},
  {"escaped",allocate+first+" call void @escape(ptr %a)\n"+tail,false,0},
  {"dynamic-cell",allocate+" %p=getelementptr i64,ptr %a,i64 %index\n %n=call i32 @bpf_iter_num_new(ptr %p,i32 0,i32 16)\n"+tail,false,0},
  {"unaligned",allocate+" %p=getelementptr i8,ptr %a,i64 1\n %n=call i32 @bpf_iter_num_new(ptr %p,i32 0,i32 16)\n"+tail,false,0},
  {"outside-allocation",allocate+" %p=getelementptr i64,ptr %a,i64 2\n %n=call i32 @bpf_iter_num_new(ptr %p,i32 0,i32 16)\n"+tail,false,0},
  {"formal-is-not-owned","entry:\n %n=call i32 @bpf_iter_num_new(ptr %external,i32 0,i32 16)\n"+tail,false,0},
  {"no-iterator",allocate+tail,true,0},
 };
 unsigned completed=0;
 for(auto &test:cases) {
  LLVMContext context;SMDiagnostic error;
  auto text=declarations+"define void @fixture(i1 %q,i64 %index,ptr %external) {\n"+test.blocks+"}\n";
  auto module=parseAssemblyString(text,error,context);
  if(!module) {error.print(test.name,errs());return 1;}
  if(verifyModule(*module,&errs()))return 2;
  auto &function=*module->getFunction("fixture");BasicBlock *latch=nullptr;
  for(auto &block:function)if(block.getName()=="latch")latch=&block;
  ebpfos::CheckedLoopIteratorState state(function);
  bool known=state.knownAt(latch);
  if(known!=test.known) {errs()<<test.name<<" wrong liveness\n";return 3;}
  if(known) {
   auto *failed=BasicBlock::Create(context,"failed",&function);
   IRBuilder<> builder(failed);state.emitCleanup(builder,latch);builder.CreateRetVoid();
   unsigned count=0;for(auto &instruction:*failed)
    if(auto *call=dyn_cast<CallInst>(&instruction);call && call->getCalledFunction()==module->getFunction("bpf_iter_num_destroy"))++count;
   if(count!=test.releases || verifyModule(*module,&errs()))return 4;
  }
  std::cout<<test.name<<",known="<<known<<",cleanup="<<test.releases<<'\n';++completed;
 }
 std::cout<<"COMPLETED,"<<completed<<",errors,0\n";
}
