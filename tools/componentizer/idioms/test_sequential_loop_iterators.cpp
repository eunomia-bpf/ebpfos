// SPDX-License-Identifier: GPL-2.0-only
#include "finite_memory_loop_iterators.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Support/SourceMgr.h"
#include <iostream>
using namespace llvm;
int main() {
  unsigned errors=0;
  for(unsigned variant=0;variant<6;++variant) {
    std::string ir="target datalayout=\"e-m:e-p:64:64-i64:64-n8:16:32:64-S128\"\n"
        "define i32 @owner(ptr %p,i32 %stop1,i32 %stop2) ";
    if(variant!=1)ir+="nosync ";
    ir+="{\nentry:\nbr label %first\nfirst:\n"
        "%a=phi i32 [0,%entry],[%an,%first]\n"
        "%b=phi i32 [0,%entry],[%bn,%first]\n"
        "%an=add i32 %a,1\n%bn=add i32 %b,%an\n"
        "%key1=xor i32 %an,%bn\n%more1=icmp ne i32 %key1,%stop1\n";
    if(variant==4)for(unsigned cell=0;cell<13;++cell)
      ir+="%cell"+std::to_string(cell)+"=getelementptr i64,ptr %p,i64 "+
          std::to_string(cell)+"\nstore i64 7,ptr %cell"+std::to_string(cell)+"\n";
    ir+="br i1 %more1,label %first,label %between,!llvm.loop !0\n"
        "between:\nbr label %second\nsecond:\n"
        "%c=phi i32 [%bn,%between],[%cn,%second]\n"
        "%d=phi i32 [%an,%between],[%dn,%second]\n"
        "%cn=add i32 %c,1\n%dn=add i32 %d,%cn\n";
    if(variant==3)ir+="%external=load volatile i32,ptr %p\n%key2=xor i32 %cn,%external\n";
    else ir+="%key2=xor i32 %cn,%dn\n";
    ir+="%more2=icmp ne i32 %key2,%stop2\n"
        "br i1 %more2,label %second,label %exit";
    if(variant!=2)ir+=",!llvm.loop !0";
    ir+="\nexit:\nret i32 %dn\n}\n"
        "!0=distinct !{!0,!1}\n!1=!{!\"llvm.loop.mustprogress\"}\n";
    if(variant==5) {
      auto replace=[&](StringRef from,StringRef to) {
        auto position=ir.find(from.str());if(position==std::string::npos)return false;
        ir.replace(position,from.size(),to.str());return true;
      };
      if(!replace("[%an,%first]","[%an,%back]") ||
          !replace("[%bn,%first]","[%bn,%back]") ||
          !replace("br i1 %more1,label %first,label %between,!llvm.loop !0","br label %between") ||
          !replace("br i1 %more2,label %second,label %exit,!llvm.loop !0",
            "br i1 %more2,label %second,label %back,!llvm.loop !0\nback:\n"
            "br i1 %more1,label %first,label %exit,!llvm.loop !0"))return 2;
    }
    LLVMContext context;SMDiagnostic error;
    auto module=parseAssemblyString(ir,error,context);
    if(!module || verifyModule(*module,&errs()))return 2;
    std::string before,after;raw_string_ostream a(before),b(after);module->print(a,nullptr);a.flush();
    LoopAnalysisManager loopAnalyses;FunctionAnalysisManager functions;
    CGSCCAnalysisManager calls;ModuleAnalysisManager modules;PassBuilder builder;
    builder.registerModuleAnalyses(modules);builder.registerCGSCCAnalyses(calls);
    builder.registerFunctionAnalyses(functions);builder.registerLoopAnalyses(loopAnalyses);
    builder.crossRegisterProxies(loopAnalyses,functions,calls,modules);
    auto preserved=ebpfos::FiniteMemoryLoopIterators().run(*module,modules);
    module->print(b,nullptr);b.flush();
    unsigned initializers=0;
    for(Instruction &instruction:instructions(*module->getFunction("owner")))
      if(auto *call=dyn_cast<CallBase>(&instruction);call && call->getCalledFunction() &&
          call->getCalledFunction()->getName()=="bpf_iter_num_new")++initializers;
    // Ordinary loop effects are checked directly; the enclosing function
    // need not promise nosync for unrelated effects outside the loop.
    unsigned expected=variant==0 || variant==1 || variant==5 ? 12 : 6;
    bool passed=!verifyModule(*module,&errs()) && initializers==expected &&
        (expected ? !preserved.areAllPreserved() : preserved.areAllPreserved() && before==after);
    // Independent or nested proved loops retain separate lifetimes. A sibling
    // refusal leaves only that source loop unchanged.
    // Each 64-bit loop has three digits: entry initialization3 plus carry
    // reinitialization0+1+2. Both loops retain their cross-loop SSA values.
    errors+=!passed;
    std::cout<<variant<<','<<initializers<<','<<passed<<'\n';
  }
  std::cout<<"COMPLETED,6,errors,"<<errors<<'\n';return errors ? 1 : 0;
}
