// SPDX-License-Identifier: GPL-2.0-only
#include "decreasing_source_loops.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <iostream>
using namespace llvm;
static void lower(Module &m) {
 LoopAnalysisManager l;FunctionAnalysisManager f;CGSCCAnalysisManager c;ModuleAnalysisManager a;PassBuilder b;
 b.registerModuleAnalyses(a);b.registerCGSCCAnalyses(c);b.registerFunctionAnalyses(f);b.registerLoopAnalyses(l);b.crossRegisterProxies(l,f,c,a);
 ModulePassManager p;p.addPass(component_link::DecreasingSourceLoopIterators());p.run(m,a);
}
int main(int argc,char **argv) {
 if(argc==3) {
  LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 2;lower(*m);if(verifyModule(*m,&errs()))return 3;
  std::error_code error;raw_fd_ostream out(argv[2],error,sys::fs::OF_None);if(error)return 4;WriteBitcodeToFile(*m,out);return 0;
 }
 struct Case{const char *name;unsigned width;const char *cap;bool expected;bool swapped=false;const char *minimum="umin";const char *predicate="ne";const char *update="sub";};
 Case cases[]={
  {"byte_count",8,"16",true},{"word_count",32,"5552",true},{"wide_count",64,"4096",true},
  {"unit_chunk",8,"1",true},{"maximum_chunk",8,"255",true},{"swapped_min",8,"7",true,true},
  {"dynamic_nonzero_chunk",8,"%odd",true},{"unknown_chunk",8,"%chunk",false},{"zero_chunk",8,"0",false},
  {"signed_minimum",8,"7",false,false,"smin"},{"continue_zero",8,"7",false,false,"umin","eq"},
  {"wrapping_increment",8,"7",false,false,"umin","ne","add"},
 };
 unsigned failed=0;
 for(auto test:cases) {
  std::string ty="i"+std::to_string(test.width);
  std::string ir="target datalayout=\"e-m:e-p:64:64-i64:64-n8:16:32:64-S128\"\ntarget triple=\"bpf\"\n";
  ir+="declare "+ty+" @llvm."+test.minimum+"."+ty+"("+ty+","+ty+")\n";
  ir+="declare void @observe("+ty+")\n";
  ir+="define "+ty+" @owner("+ty+" %initial,"+ty+" %chunk,ptr %out) {\nentry:\n%odd=or "+ty+" %chunk,1\nbr label %head\nhead:\n%n=phi "+ty+" [%initial,%entry],[%next,%head]\n";
  ir+="%amount=call "+ty+" @llvm."+test.minimum+"."+ty+"("+ty+" "+(test.swapped?test.cap:"%n")+","+ty+" "+(test.swapped?"%n":test.cap)+")\n";
  ir+="%next="+std::string(test.update)+" "+ty+" %n,%amount\nstore "+ty+" %next,ptr %out\ncall void @observe("+ty+" %next)\n%more=icmp "+test.predicate+" "+ty+" %next,0\nbr i1 %more,label %head,label %exit\nexit:\nret "+ty+" %next\n}\n";
  LLVMContext context;SMDiagnostic error;auto module=parseAssemblyString(ir,error,context);if(!module){error.print(test.name,errs());return 2;}
  auto *f=module->getFunction("owner");DominatorTree dt(*f);LoopInfo li(dt);auto bits=component_link::decreasingSourceLoopBits(*li.getLoopsInPreorder().front(),dt);
  SmallVector<Instruction *,4> effects;for(Instruction &i:instructions(*f))if(isa<StoreInst>(i)||isa<CallInst>(i))effects.push_back(&i);
  lower(*module);bool represented=module->getFunction("bpf_iter_num_next");bool kept=true;for(Instruction*i:effects)kept&=i->getParent()&&i->getFunction()==f;
  std::string once,twice;raw_string_ostream a(once),b(twice);module->print(a,nullptr);a.flush();lower(*module);module->print(b,nullptr);b.flush();
  bool pass=bool(bits)==test.expected&&represented==test.expected&&kept&&once==twice&&!verifyModule(*module,&errs());failed+=!pass;
  std::cout<<test.name<<','<<pass<<'\n';
 }
 unsigned model=0;
 for(unsigned initial=0;initial<256;++initial)for(unsigned chunk=1;chunk<256;++chunk){
  unsigned n=initial,steps=0;do{n-=std::min(n,chunk);++steps;}while(n&&steps<=256);if(n||steps>256)++failed;++model;
 }
 std::cout<<"unsigned_byte_model,"<<model<<','<<(failed==0)<<'\n';
 std::cout<<"COMPLETED,"<<std::size(cases)<<",errors,"<<failed<<'\n';return failed?1:0;
}
