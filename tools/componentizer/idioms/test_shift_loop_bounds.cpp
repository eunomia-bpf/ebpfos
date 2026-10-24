// SPDX-License-Identifier: GPL-2.0-only
#include "finite_memory_loop_iterators.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Support/SourceMgr.h"
#include <iostream>
using namespace llvm;
int main() {
 const std::string source=R"IR(
target datalayout="e-p:64:64-i64:64-n32:64"
define i64 @walk(i64 %a,i64 %b,i1 %flag,ptr %p) {
entry: br label %loop
loop:
 %x=phi i64 [%a,%entry],[%xn,%loop]
 %y=phi i64 [%b,%entry],[%yn,%loop]
 %sum=phi i64 [0,%entry],[%total,%loop]
 %word=xor i64 %x,%y
 %total=add i64 %sum,%word
 %xn=lshr i64 %x,1
 %yn=lshr i64 %y,1
 %cx=icmp ne i64 %xn,0
 %cy=icmp ne i64 %yn,0
 %more=select i1 %cx,i1 true,i1 %cy
 br i1 %more,label %loop,label %exit
exit: ret i64 %total
}
)IR";
 for(unsigned variant=0;variant<14;++variant) {
  std::string text=source;
  auto replace=[&](StringRef from,StringRef to){size_t pos=0;while((pos=text.find(from.str(),pos))!=std::string::npos){text.replace(pos,from.size(),to.str());pos+=to.size();}};
  if(variant==1)replace(",1\n",",0\n");
  if(variant==2)replace("lshr","ashr");
  if(variant==3)replace("lshr","shl");
  if(variant==4){replace("[%xn,%loop]","[%reset,%loop]");replace(" %cx="," %reset=select i1 %flag,i64 %a,i64 %xn\n %cx=");}
  if(variant==5)replace("%yn=lshr i64 %y,1","%yn=add i64 %y,0");
  if(variant==6){replace(" br i1 %more"," %either=or i1 %more,%flag\n br i1 %either");}
  if(variant==7)replace("label %loop,label %exit","label %exit,label %loop");
  if(variant==8){replace("i64","i8");replace("i8:64","i64:64");replace(",1\n",",3\n");}
  if(variant==9){replace("i64","i32");replace("i32:64","i64:64");replace(",1\n",",8\n");}
  if(variant==10)replace(" %xn="," %external=load volatile i64,ptr %p\n %xn=");
  if(variant==11){replace(" %xn="," call void @touch()\n %xn=");text+="\ndeclare void @touch()\n";}
  if(variant==12)text=R"IR(
target datalayout="e-p:64:64-i64:64-n32:64"
define i64 @walk(i64 %a) {
entry: br label %loop
loop:
 %x=phi i64 [%a,%entry],[%xn,%body]
 %more=icmp ne i64 %x,0
 br i1 %more,label %body,label %exit
body:
 %xn=lshr i64 %x,1
 br label %loop
exit: ret i64 %x
}
)IR";
  if(variant==13){replace(" %xn="," %represented=call ptr @bpf_iter_num_next(ptr %p)\n %xn=");text+="\ndeclare ptr @bpf_iter_num_next(ptr) section \".ksyms\"\n";}
  LLVMContext context;SMDiagnostic error;auto module=parseAssemblyString(text,error,context);
  if(!module){error.print("control",errs());return 1;}if(verifyModule(*module,&errs()))return 1;
  auto *function=module->getFunction("walk");DominatorTree dt(*function);LoopInfo info(dt);
  auto proof=ebpfos::shiftSourceLoopBits(**info.begin(),dt);
  bool expected=variant==0||variant==8||variant==9||variant==10||variant==11||variant==12;
  unsigned expectedBits=variant==8?2:variant==9?3:7;
  if(bool(proof)!=expected || (proof&&*proof!=expectedBits)){errs()<<"proof case "<<variant<<'\n';return 2;}
  if(expected) {
   LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;PassBuilder pb;
   pb.registerModuleAnalyses(ma);pb.registerCGSCCAnalyses(ca);pb.registerFunctionAnalyses(fa);pb.registerLoopAnalyses(la);pb.crossRegisterProxies(la,fa,ca,ma);
   for(unsigned repeat=0;repeat<2;++repeat) {
    ModulePassManager passes;passes.addPass(ebpfos::FiniteMemoryLoopIterators());passes.addPass(ebpfos::SourceLoopIterators());passes.run(*module,ma);
    if(verifyModule(*module,&errs()))return 3;
    unsigned digits=0;for(Instruction&i:instructions(*function))if(auto*a=dyn_cast<AllocaInst>(&i);a&&a->getName().starts_with("loop.iterators"))digits+=cast<ArrayType>(a->getAllocatedType())->getNumElements();
    if(digits!=1){errs()<<"digits case "<<variant<<" repeat "<<repeat<<" count "<<digits<<"\n";return 4;}
   }
  }
  std::cout<<"case="<<variant<<" proof="<<bool(proof)<<" bits="<<(proof?*proof:0)<<'\n';
 }
 std::cout<<"COMPLETED,14,errors,0\n";
}
