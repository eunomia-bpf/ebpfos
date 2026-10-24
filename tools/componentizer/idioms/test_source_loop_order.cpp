// SPDX-License-Identifier: GPL-2.0-only
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/SourceMgr.h"
#include <iostream>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 auto plugin=PassPlugin::Load(argv[1]);if(!plugin){errs()<<toString(plugin.takeError());return 3;}
 const char *ir=R"IR(
target datalayout="e-p:64:64-i64:64-n32:64"
define i32 @walk(ptr %head,i32 %limit,i32 %needle) nosync {
entry:
 %bound=and i32 %limit,7
 br label %outer
outer:
 %cursor=phi ptr [%head,%entry],[%next,%latch]
 br label %inner
inner:
 %index=phi i32 [0,%outer],[%increment,%inner]
 %offset=zext i32 %index to i64
 %address=getelementptr i8,ptr %cursor,i64 %offset
 %value=load i8,ptr %address
 %increment=add nuw i32 %index,1
 %again=icmp ult i32 %increment,%bound
 br i1 %again,label %inner,label %latch,!llvm.loop !0
latch:
 %next=load ptr,ptr %cursor
 %more=icmp ne ptr %next,null
 br i1 %more,label %outer,label %exit,!llvm.loop !0
exit:
 %result=zext i8 %value to i32
 ret i32 %result
}
!0=distinct !{!0,!1}
!1=!{!"llvm.loop.mustprogress"}
)IR";
 for(unsigned variant=0;variant<5;++variant) {
  std::string text=ir;
  if(variant==1)text.replace(text.find("outer,label %exit,!llvm.loop !0"),std::string("outer,label %exit,!llvm.loop !0").size(),"outer,label %exit");
  if(variant==2)text.replace(text.find("load i8,ptr %address"),std::string("load i8,ptr %address").size(),"load volatile i8,ptr %address");
  if(variant==3)text.insert(text.find(" %increment=")," call void @opaque()\n");
  if(variant==3)text+="\ndeclare void @opaque()\n";
  if(variant==4) {
    const std::string from="outer:\n %cursor=";
    text.replace(text.find(from),from.size(),"outer:\n %remaining=phi i32 [%limit,%entry],[%rest,%latch]\n %cursor=");
    const std::string test=" %more=icmp ne ptr %next,null";
    text.replace(text.find(test),test.size()," %chunk=call i32 @llvm.umin.i32(i32 %remaining,i32 4)\n %rest=sub i32 %remaining,%chunk\n %more=icmp ne i32 %rest,0");
    text+="\ndeclare i32 @llvm.umin.i32(i32,i32)\n";
  }
  LLVMContext context;SMDiagnostic error;auto module=parseAssemblyString(text,error,context);
  if(!module || verifyModule(*module,&errs()))return 4;
  LoopAnalysisManager loops;FunctionAnalysisManager functions;CGSCCAnalysisManager calls;ModuleAnalysisManager analyses;PassBuilder builder;
  plugin->registerPassBuilderCallbacks(builder);builder.registerModuleAnalyses(analyses);builder.registerCGSCCAnalyses(calls);builder.registerFunctionAnalyses(functions);builder.registerLoopAnalyses(loops);builder.crossRegisterProxies(loops,functions,calls,analyses);
  auto count=[&]{unsigned digits=0;for(Instruction&i:instructions(*module->getFunction("walk")))if(auto*a=dyn_cast<AllocaInst>(&i);a&&a->getName().starts_with("loop.iterators"))digits+=cast<ArrayType>(a->getAllocatedType())->getNumElements();return digits;};
  unsigned expected=variant?1:4;
  for(unsigned repeat=0;repeat<2;++repeat) {
   ModulePassManager passes;
   if(auto failure=builder.parsePassPipeline(passes,"ebpfos-source-loop-iterators,ebpfos-bounded-loop-callbacks,verify")){errs()<<toString(std::move(failure));return 5;}
   passes.run(*module,analyses);
   if(verifyModule(*module,&errs()))return 6;
   unsigned actual=count();
   if(actual!=expected){std::cerr<<"case="<<variant<<" repeat="<<repeat<<" expected_digits="<<expected<<" actual_digits="<<actual<<'\n';return 7;}
   std::cout<<"case="<<variant<<" repeat="<<repeat<<" iterator_digits="<<actual<<'\n';
  }
 }
 std::cout<<"COMPLETED,10,errors,0\n";
}
