// SPDX-License-Identifier: GPL-2.0-only
#include "finite_memory_loop_iterators.h"
#include "read_loads.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Support/SourceMgr.h"
#include <iostream>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc==4) {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
    if(!module){error.print(argv[1],errs());return 2;}
    auto *source=module->getFunction(argv[3]);if(!source || source->isDeclaration())return 2;
    SmallPtrSet<LoadInst *,32> reads;
    for(Instruction &instruction:instructions(*source))
      if(auto *load=dyn_cast<LoadInst>(&instruction);load && load->getType()->isIntegerTy() &&
          !load->isAtomic() && !load->isVolatile())reads.insert(load);
    if(reads.empty() || !ebpfos::outlineReadLoads(*module,reads) || verifyModule(*module,&errs()))return 3;
    std::error_code failure;raw_fd_ostream output(argv[2],failure,sys::fs::OF_None);
    if(failure)return 4;WriteBitcodeToFile(*module,output);return 0;
  }
  const char *source=R"IR(
target datalayout = "e-p:64:64-i64:64-n32:64"
define ptr @scan(ptr %p) nosync memory(readwrite) !dbg !4 {
entry:
 br label %head
head:
 %i=phi i8 [0,%entry],[%next,%head]
 %j=phi i8 [0,%entry],[%nextj,%head]
 %nextj=add i8 %j,%i
 %wide=zext i8 %i to i64
 %address=getelementptr i64,ptr %p,i64 %wide
 %read=load i64,ptr %address,align 8, !dbg !7
 %next=add i8 %i,3
 %again=icmp eq i64 %read,0
 br i1 %again,label %head,label %exit, !llvm.loop !8
exit:
 ret ptr %p
}
!llvm.dbg.cu=!{!0}
!llvm.module.flags=!{!9}
!0=distinct !DICompileUnit(language: DW_LANG_C,file: !1,producer: "control",isOptimized: true,runtimeVersion: 0,emissionKind: FullDebug)
!1=!DIFile(filename: "control",directory: ".")
!2=!DIBasicType(name: "word",size: 64,encoding: DW_ATE_unsigned)
!3=!DISubroutineType(types: !5)
!4=distinct !DISubprogram(name: "scan",scope: !1,file: !1,line: 1,type: !3,spFlags: DISPFlagDefinition,unit: !0)
!5=!{!2,!6}
!6=!DIDerivedType(tag: DW_TAG_pointer_type,baseType: !2,size: 64)
!7=!DILocation(line: 1,column: 1,scope: !4)
!8=distinct !{!8,!10}
!9=!{i32 2,!"Debug Info Version",i32 3}
!10=!{!"llvm.loop.mustprogress"}
)IR";
  for(unsigned test=0;test<12;++test) {
    std::string input=source;
    if(test==10) {
      auto position=input.find("define ptr @scan");input.replace(position,std::string("define ptr @scan").size(),"define ptr addrspace(1) @scan");
      position=input.find(" ret ptr %p");input.replace(position,std::string(" ret ptr %p").size()," %other=addrspacecast ptr %p to ptr addrspace(1)\n ret ptr addrspace(1) %other");
    }
    LLVMContext context;SMDiagnostic error;auto module=parseAssemblyString(input,error,context);
    if(!module){error.print("control",errs());return 2;}
    auto &owner=*module->getFunction("scan");LoadInst *read=nullptr;
    for(Instruction &inst:instructions(owner))if(auto *load=dyn_cast<LoadInst>(&inst))read=load;
    bool outlined=test!=0 && test!=2 && test!=4;
    if(test==2 || test==3)read->setVolatile(true);
    if(test==4)read->setAtomic(AtomicOrdering::Monotonic);
    if(outlined) {
      SmallPtrSet<LoadInst *,32> selected{read};ebpfos::outlineReadLoads(*module,selected);
      auto &helper=*module->getFunction(test==3 ? "__ebpfos_read_64_a8_volatile" : "__ebpfos_read_64_a8");
      if(test==5) {
        IRBuilder<> builder(helper.getEntryBlock().getTerminator());
        builder.CreateStore(builder.getInt64(1),helper.getArg(0));
      }
      if(test==6) {
        IRBuilder<> builder(helper.getEntryBlock().getTerminator());
        builder.CreateCall(Intrinsic::getDeclaration(module.get(),Intrinsic::readcyclecounter));
      }
      if(test==11)helper.deleteBody();
      if(test==9)
        for(Instruction &inst:instructions(owner))
          if(auto *call=dyn_cast<CallInst>(&inst);call && call->getCalledFunction()==&helper)
            call->addFnAttr(Attribute::Convergent);
    }
    DominatorTree dominance(owner);LoopInfo loops(dominance);
    Loop &loop=*loops.getLoopsInPreorder().front();
    if(test==7)loop.setLoopID(nullptr);
    if(test==8)owner.removeFnAttr(Attribute::NoSync);
    if(verifyModule(*module,&errs()))return 3;
    auto bits=ebpfos::finiteMemoryLoopStateBits(loop);bool expected=test<2 || test==8 || test==10;
    if(bool(bits)!=expected || bits && *bits!=16) {
      std::cerr<<"case="<<test<<" unexpected source state\n";return 4;
    }
    bool lowered=false;
    if(bits)lowered=ebpfos::FiniteMemoryLoopIterators::lower(owner,loop,*bits,dominance,loops);
    if(lowered!=(expected && test!=10) || verifyModule(*module,&errs()))return 5;
    std::cout<<"case="<<test<<" state_bits="<<(bits ? std::to_string(*bits) : "refused")
             <<" pointer_return_lowered="<<lowered<<'\n';
  }
  return 0;
}
