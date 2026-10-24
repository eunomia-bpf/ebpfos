// SPDX-License-Identifier: GPL-2.0-only
#include "finite_memory_loop_iterators.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Support/SourceMgr.h"
#include <iostream>
using namespace llvm;
int main() {
 const char *ir=R"IR(
target datalayout="e-p:64:64-i64:64-n32:64"
define i32 @nested(ptr %p,i32 %goal,i32 %step) nosync {
entry: br label %outer
outer:
 %a=phi i8 [0,%entry],[%an,%latch]
 %b=phi i8 [0,%entry],[%bn,%latch]
 %an=add i8 %a,3
 %bn=add i8 %b,%an
 %seed=xor i8 %an,%bn
 br label %inner
inner:
 %c=phi i8 [0,%outer],[%cn,%inner]
 %d=phi i8 [%seed,%outer],[%dn,%inner]
 %cn=add i8 %c,5
 %dn=add i8 %d,%cn
 %wide=zext i8 %dn to i32
 %again=icmp ne i32 %wide,%step
 br i1 %again,label %inner,label %latch,!llvm.loop !0
latch:
 %word=zext i8 %bn to i32
 %more=icmp ne i32 %word,%goal
 br i1 %more,label %outer,label %exit,!llvm.loop !0
exit: ret i32 %wide
}
!0=distinct !{!0,!1}
!1=!{!"llvm.loop.mustprogress"}
)IR";
 for(unsigned variant=0;variant<7;++variant) {
  std::string text=ir;
  if(variant==1)text.replace(text.find("inner,label %latch,!llvm.loop !0"),std::string("inner,label %latch,!llvm.loop !0").size(),"inner,label %latch");
  if(variant==2)text.replace(text.find("outer,label %exit,!llvm.loop !0"),std::string("outer,label %exit,!llvm.loop !0").size(),"outer,label %exit");
  if(variant==3)text.insert(text.find(" %wide=")," %read=load volatile i8,ptr %p\n");
  if(variant==4)text.replace(text.find(" nosync"),7,"");
  if(variant==5)text.insert(text.find(" %again=")," store i32 %wide,ptr %p\n");
  if(variant==6)text.insert(text.find(" %again=")," %cell=getelementptr i32,ptr %p,i32 %wide\n store i32 %wide,ptr %cell\n");
  LLVMContext context;SMDiagnostic error;auto module=parseAssemblyString(text,error,context);
  if(!module || verifyModule(*module,&errs()))return 2;
  auto *fn=module->getFunction("nested");DominatorTree dt(*fn);LoopInfo info(dt);
  auto loops=info.getLoopsInPreorder();if(loops.size()!=2)return 3;
  auto outer=ebpfos::finiteMemoryLoopStateBits(*loops[0]);
  auto inner=ebpfos::finiteMemoryLoopStateBits(*loops[1]);
  bool outerExpected=variant==0 || variant==4 || variant==5,innerExpected=variant==0 || variant==2 || variant==4 || variant==5;
  if(variant==5 && (!outer || !inner || *outer!=48 || *inner!=48))return 4;
  if(bool(outer)!=outerExpected || bool(inner)!=innerExpected)return 4;
  LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;
  ModuleAnalysisManager ma;PassBuilder pb;pb.registerModuleAnalyses(ma);
  pb.registerCGSCCAnalyses(ca);pb.registerFunctionAnalyses(fa);pb.registerLoopAnalyses(la);
  pb.crossRegisterProxies(la,fa,ca,ma);
  ebpfos::FiniteMemoryLoopIterators().run(*module,ma);
  if(verifyModule(*module,&errs()))return 5;
  unsigned allocations=0;
  for(Instruction &i:instructions(*fn))
   if(auto *a=dyn_cast<AllocaInst>(&i);a && a->getName().starts_with("loop.iterators"))++allocations;
  unsigned expected=variant==0 || variant==4 || variant==5 ? 2 : variant==2 ? 1 : 0;
  if(allocations!=expected)return 6;
  std::cout<<"case="<<variant<<" outer="<<bool(outer)<<" inner="<<bool(inner)
           <<" iterator_allocations="<<allocations<<'\n';
 }
 const char *irreducible=R"IR(
target datalayout="e-p:64:64-i64:64-n32:64"
define i32 @cycle(i1 %q,i1 %r,i32 %stop) nosync {
entry: br label %head
head:
 %a=phi i32 [0,%entry],[%next,%latch]
 %next=add i32 %a,1
 br i1 %q,label %left,label %right
left: br i1 %r,label %right,label %latch
right: br i1 %q,label %left,label %latch
latch:
 %again=icmp ne i32 %next,%stop
 br i1 %again,label %head,label %exit,!llvm.loop !0
exit: ret i32 %next
}
!0=distinct !{!0,!1}
!1=!{!"llvm.loop.mustprogress"}
)IR";
 LLVMContext context;SMDiagnostic error;auto module=parseAssemblyString(irreducible,error,context);
 if(!module || verifyModule(*module,&errs()))return 7;
 DominatorTree dt(*module->getFunction("cycle"));LoopInfo info(dt);
 auto loops=info.getLoopsInPreorder();if(loops.size()!=1 || ebpfos::finiteMemoryLoopStateBits(*loops[0]))return 8;
 std::cout<<"irreducible_transition=refused\nCOMPLETED,8,errors,0\n";
}
