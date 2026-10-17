// SPDX-License-Identifier: GPL-2.0-only
#include "pointer_write_paths.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
 unsigned tests=0;
 for(StringRef mode:{"walk","volatile","atomic","shared-tail","conditional-entry","no-store",
     "loaded-seed","no-step-load","convergent","noduplicate","marked-scope","address-taken","address-space"}) {
  std::string address=mode=="address-space" ? "ptr addrspace(1)":"ptr";
  std::string text="declare i1 @visit("+address+") "+std::string(mode=="convergent" ? "convergent":mode=="noduplicate" ? "noduplicate":"")+"\n";
  text+="declare void @commit("+address+")\n";
  if(mode=="address-taken")text+="@saved=global ptr blockaddress(@walk,%loop)\n";
  text+="define void @walk("+address+" %head,ptr %out,i1 %skip) {\nentry:\n";
  if(mode=="loaded-seed")text+="%seed=load "+address+","+address+" %head\n";
  text+="br "+std::string(mode=="shared-tail" ? "i1 %skip,label %loop,label %done":mode=="conditional-entry" ? "i1 %skip,label %loop,label %early":"label %loop")+"\nloop:\n";
  text+="%cursor=phi "+address+" ["+std::string(mode=="loaded-seed" ? "%seed":"%head")+",%entry],[%next,%latch]\n";
  if(mode=="no-step-load")text+="%next=getelementptr i8,"+address+" %cursor,i64 8\n";
  else text+="%next=load "+address+","+address+" %cursor\n";
  text+="%end=icmp eq "+address+" %next,%head\nbr i1 %end,label %write,label %latch\nlatch:\n%stop=call i1 @visit("+address+" %next)"+std::string(mode=="marked-scope" ? ", !ebpfos.compiler.rcu !0":"")+"\nbr i1 %stop,label %write,label %loop\nwrite:\n";
  text+="%chosen=phi "+address+" [%head,%loop],[%next,%latch]\n";
  if(mode!="no-store")text+="store "+std::string(mode=="volatile" ? "volatile ":mode=="atomic" ? "atomic ":"")+address+" %cursor,ptr %out"+std::string(mode=="atomic" ? " seq_cst,align 8":"")+"\n";
  text+="call void @commit("+address+" %chosen)\nbr label %done\ndone:\ncall void @commit("+address+" %head)\nret void\n";
  if(mode=="conditional-entry")text+="early:\nret void\n";
  text+="}\n!0=!{}\n";
  LLVMContext context;SMDiagnostic error;auto module=parseAssemblyString(text,error,context);
  if(!module){error.print(mode.data(),errs());return 2;}assert(!verifyModule(*module,&errs()));
  bool wanted=mode=="walk" || mode=="volatile" || mode=="atomic" || mode=="shared-tail" || mode=="conditional-entry";
  if(mode=="walk" && argc==2) {
   std::error_code ec;raw_fd_ostream out(std::string(argv[1])+"/before.bc",ec);assert(!ec);WriteBitcodeToFile(*module,out);
  }
  auto paths=component_link::retainPointerWritePaths(*module);
  auto loops=component_link::retainLoopPointerWritePaths(*module);
  auto exits=component_link::retainPointerWritePaths(*module);
  assert(bool(loops)==wanted);assert(!verifyModule(*module,&errs()));
  if(wanted) {
   assert(exits>0);assert(component_link::retainLoopPointerWritePaths(*module)==0);
   assert(component_link::retainPointerWritePaths(*module)==0);
   unsigned stores=0,volatileStores=0,atomicStores=0;
   for(Instruction &instruction:instructions(*module->getFunction("walk")))if(auto *store=dyn_cast<StoreInst>(&instruction)) {
    ++stores;volatileStores+=store->isVolatile();atomicStores+=store->isAtomic();
   }
   assert(stores>=2);assert(volatileStores==(mode=="volatile" ? stores:0));assert(atomicStores==(mode=="atomic" ? stores:0));
  }
  if(mode=="walk" && argc==2) {
   std::error_code ec;raw_fd_ostream out(std::string(argv[1])+"/after.bc",ec);assert(!ec);WriteBitcodeToFile(*module,out);
  }
  outs()<<mode<<','<<wanted<<','<<paths<<','<<exits<<",1\n";++tests;
 }
 assert(tests==13);
}
