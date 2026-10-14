// SPDX-License-Identifier: GPL-2.0-only
#include "prefix_local_storage.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdio>
#include <cstdlib>
using namespace llvm;
static unsigned cases=0;
static void check(StringRef body,bool expected) {
  LLVMContext context;SMDiagnostic error;
  std::string text="declare void @escape(ptr)\n"
      "declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture)\n"
      "declare void @llvm.lifetime.end.p0(i64 immarg, ptr nocapture)\n"
      "define i64 @test(i64 %input) {\nentry:\n"+body.str()+"\n}\n";
  auto module=parseAssemblyString(text,error,context);
  if(!module || verifyModule(*module,&errs())) {error.print("local-test",errs());std::exit(1);}
  auto &function=*module->getFunction("test");
  auto *slot=dyn_cast<AllocaInst>(&function.getEntryBlock().front());
  if(!slot)std::exit(2);
  std::string before,after;raw_string_ostream pre(before),post(after);module->print(pre,nullptr);pre.flush();
  bool actual=ebpfos::returning_steps::stepLocalScalar(*slot);
  module->print(post,nullptr);post.flush();
  if(actual!=expected || before!=after) {
    errs()<<"case "<<cases<<" actual="<<actual<<" expected="<<expected<<"\n"<<text;
    std::exit(3);
  }
  ++cases;
}
int main() {
  check("%slot = alloca i64, align 8\nstore volatile i64 %input, ptr %slot, align 8\nret i64 %input",true);
  check("%slot = alloca i64, align 8\nstore volatile i64 %input, ptr %slot, align 8\n%v = load volatile i64, ptr %slot, align 8\nret i64 %v",true);
  check("%slot = alloca i32, align 4\n%v = trunc i64 %input to i32\nstore i32 %v, ptr %slot, align 4\n%x = load i32, ptr %slot, align 4\n%r = zext i32 %x to i64\nret i64 %r",true);
  check("%slot = alloca i64, align 8\ncall void @llvm.lifetime.start.p0(i64 8, ptr %slot)\nstore i64 %input, ptr %slot, align 8\n%v = load i64, ptr %slot, align 8\ncall void @llvm.lifetime.end.p0(i64 8, ptr %slot)\nret i64 %v",true);
  check("%slot = alloca i64, align 8\n%v = load volatile i64, ptr %slot, align 8\nstore volatile i64 %input, ptr %slot, align 8\nret i64 %v",false);
  check("%slot = alloca i64, align 8\nstore i64 %input, ptr %slot, align 8\nbr label %other\nother:\n%v = load i64, ptr %slot, align 8\nret i64 %v",false);
  check("%slot = alloca i64, align 8\nstore i64 %input, ptr %slot, align 8\ncall void @escape(ptr %slot)\nret i64 %input",false);
  check("%slot = alloca i64, align 8\n%addr = ptrtoint ptr %slot to i64\nstore i64 %input, ptr %slot, align 8\nret i64 %addr",false);
  check("%slot = alloca i64, align 8\n%addr = icmp eq ptr %slot, null\nstore i64 %input, ptr %slot, align 8\n%r = zext i1 %addr to i64\nret i64 %r",false);
  check("%slot = alloca i64, align 8\n%p = getelementptr i64, ptr %slot, i64 0\nstore i64 %input, ptr %p, align 8\nret i64 %input",false);
  check("%slot = alloca i64, i64 %input, align 8\nstore i64 %input, ptr %slot, align 8\nret i64 %input",false);
  check("%slot = alloca i64, i64 2, align 8\nstore i64 %input, ptr %slot, align 8\nret i64 %input",false);
  check("%slot = alloca i64, align 16\nstore i64 %input, ptr %slot, align 8\nret i64 %input",false);
  check("%slot = alloca i64, align 8\nstore atomic i64 %input, ptr %slot seq_cst, align 8\nret i64 %input",false);
  check("%slot = alloca i64, align 8\nstore i64 %input, ptr %slot, align 8\n%v = load atomic i64, ptr %slot seq_cst, align 8\nret i64 %v",false);
  check("%slot = alloca i64, align 8\nstore i32 1, ptr %slot, align 4\nret i64 %input",false);
  check("%slot = alloca ptr, align 8\nstore ptr null, ptr %slot, align 8\nret i64 %input",false);
  check("%slot = alloca [2 x i64], align 8\nstore i64 %input, ptr %slot, align 8\nret i64 %input",false);
  check("%slot = alloca i128, align 8\nstore i128 0, ptr %slot, align 8\nret i64 %input",false);
  check("%slot = alloca i64, align 8\nret i64 %input",false);
  std::printf("STEP_LOCAL_SCALAR cases=%u analysis_does_not_mutate_ir=1\n",cases);
}
