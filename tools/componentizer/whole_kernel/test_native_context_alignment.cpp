// SPDX-License-Identifier: GPL-2.0-only
#include "native_context_alignment.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
#include <cstdio>
using namespace llvm;
static void test(StringRef section,StringRef address,StringRef type,bool expected,
                 StringRef extra="",unsigned alignment=1) {
 LLVMContext context;SMDiagnostic diagnostic;
 auto text=(Twine("target datalayout = \"e-p:64:64-i64:64-n32:64-S128\"\n")+
   "define i32 @entry(ptr %ctx) section \""+section+"\" {\n"+address+
   "%value=load volatile "+type+",ptr %address,align "+Twine(alignment)+"\nret i32 0\n}\n"+extra).str();
 auto module=parseAssemblyString(text,diagnostic,context);
 assert(module);unsigned before=0;LoadInst *load=nullptr;
 for(auto &instruction:instructions(module->getFunction("entry"))){++before;if(auto *read=dyn_cast<LoadInst>(&instruction))load=read;}
 assert(load && load->isVolatile());
 assert(ebpfos::retainNativeContextSlotAlignment(*module)==unsigned(expected));
 assert(load->getAlign()==Align(expected ? 8 : alignment) && load->isVolatile());
 unsigned after=0;for(auto &instruction:instructions(module->getFunction("entry")))++after;
 assert(before==after && !verifyModule(*module,&errs()));
 assert(!ebpfos::retainNativeContextSlotAlignment(*module));
}
int main() {
 const char *zero="%address=getelementptr i8,ptr %ctx,i64 0\n";
 for(auto section:{"fentry/example","fexit/example","fmod_ret/example","fentry.s/example",
                   "fmod_ret.s/example","fexit.s/example","lsm.s/example","fsession/example","fsession.s/example","tp_btf/example","lsm/example","lsm_cgroup/example","fentry","fsession.s"})test(section,zero,"i64",true);
 // Native C parameters carry their actual alignment, even when the program
 // is loaded through the tracing replacement carrier or can sleep.
 test("component/example",zero,"i64",false);
 test("component.s/example",zero,"i64",false);
 test("component/example",zero,"ptr",false);
 test("fentry/example",zero,"ptr",true);
 test("fentry/example","%address=getelementptr i8,ptr %ctx,i64 8\n","i64",true);
 test("fentry/example",zero,"i64",true,"@llvm.compiler.used=appending global [1 x ptr] [ptr @entry],section \"llvm.metadata\"\n");
 test("socket",zero,"i64",false);test(".text",zero,"i64",false);
 test("freplace/example",zero,"i64",false);
 test("fentry/example",zero,"i32",false);
 test("fentry/example","%address=getelementptr i8,ptr %ctx,i64 1\n","i64",false);
 test("fentry/example","%address=getelementptr i8,ptr %ctx,i64 -8\n","i64",false);
 test("fentry/example",zero,"i64",false,"define i32 @caller(ptr %p) { %r=call i32 @entry(ptr %p)\nret i32 %r }\n");
 test("fentry/example",zero,"i64",false,"@escaped=global ptr @entry\n");
 test("fentry/example",zero,"i64",false,"",8);
 std::puts("NATIVE_CONTEXT_ALIGNMENT instructions_preserved=1 narrow_reads_unchanged=1");
}
