// SPDX-License-Identifier: GPL-2.0-only
#include "pointer_write_paths.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
int main() {
 unsigned tests=0;
 for(StringRef mode:{"write","volatile","atomic","branch","no-write","no-call","noduplicate",
     "convergent","cycle","shared-entry","address-taken","same-source","scalar","address-space"}) {
  std::string pointer=mode=="address-space" ? "ptr addrspace(1)":"ptr";
  std::string text="declare void @observe() "+std::string(mode=="noduplicate" ? "noduplicate":mode=="convergent" ? "convergent":"")+"\n";
  if(mode=="address-taken")text+="@saved=global ptr blockaddress(@test,%join)\n";
  text+="define void @test(ptr %cell,"+pointer+" %object,i1 %flag) {\nentry:\n%loaded=load "+pointer+",ptr %cell\n";
  if(mode=="shared-entry")text+="br i1 %flag,label %gate,label %done\ngate:\n";
  text+="br i1 %flag,label %left,label %right\nleft:\nbr label %join\nright:\nbr label %join\njoin:\n";
  if(mode=="scalar")text+="%number=phi i64 [1,%left],[2,%right]\n";
  else text+="%address=phi "+pointer+" [%object,%left],["+std::string(mode=="same-source" ? "%object":"%loaded")+",%right]\n";
  if(mode!="no-write") {
   std::string value=mode=="scalar" ? "%object":"%address";
   text+="store "+std::string(mode=="volatile" ? "volatile ":mode=="atomic" ? "atomic ":"")+"i64 7,"+pointer+" "+value+std::string(mode=="atomic" ? " seq_cst,align 8":"")+"\n";
  }
  if(mode=="cycle")text+="br label %loop\nloop:\nbr i1 %flag,label %loop,label %done\n";
  else if(mode=="branch")text+="br i1 %flag,label %one,label %two\none:\ncall void @observe()\nret void\ntwo:\ncall void @observe()\nret void\n";
  else text+="br label %done\n";
  if(mode!="branch") {text+="done:\n";if(mode!="no-call")text+="call void @observe()\n";text+="ret void\n";}
  text+="}\n";
  LLVMContext context;SMDiagnostic error;auto module=parseAssemblyString(text,error,context);
  if(!module){error.print(mode.data(),errs());return 2;}assert(!verifyModule(*module,&errs()));
  std::string original;raw_string_ostream before(original);module->print(before,nullptr);
  bool wanted=mode=="write" || mode=="volatile" || mode=="atomic" || mode=="branch" || mode=="shared-entry";
  auto changed=component_link::retainPointerWritePaths(*module);assert(changed==unsigned(wanted));assert(!verifyModule(*module,&errs()));
  if(wanted) {
   unsigned stores=0,calls=0;
   for(Instruction &i:instructions(*module->getFunction("test"))) {
    stores+=isa<StoreInst>(i);
    if(auto *call=dyn_cast<CallBase>(&i)) {++calls;if(mode!="shared-entry" || call->getParent()->getName()!="done")assert(call->hasFnAttr(Attribute::NoMerge));}
    if(auto *phi=dyn_cast<PHINode>(&i))assert(!phi->getType()->isPointerTy());
   }
   assert(stores==2 && calls==(mode=="branch" ? 4:mode=="shared-entry" ? 3:2));
   assert(component_link::retainPointerWritePaths(*module)==0);
  } else {std::string revised;raw_string_ostream after(revised);module->print(after,nullptr);assert(original==revised);}
  outs()<<mode<<','<<wanted<<",1\n";++tests;
 }
 assert(tests==14);
}
