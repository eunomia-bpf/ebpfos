// SPDX-License-Identifier: GPL-2.0-only
#include "finite_memory_loop_iterators.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <iostream>
#include <string>
#include <vector>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc==5) {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
    if(!module){error.print(argv[1],errs());return 2;}
    auto *function=module->getFunction(argv[3]);unsigned width=0;
    if(!function || function->isDeclaration() || StringRef(argv[4]).getAsInteger(10,width))return 2;
    DominatorTree dominance(*function);LoopInfo loops(dominance);
    if(loops.getLoopsInPreorder().size()!=1)return 3;
    Loop *loop=loops.getLoopsInPreorder().front();auto bits=ebpfos::finiteMemoryLoopStateBits(*loop);
    if(!bits || !ebpfos::FiniteMemoryLoopIterators::lower(*function,*loop,*bits,dominance,loops,width) ||
        verifyModule(*module,&errs()))return 4;
    std::error_code failure;raw_fd_ostream output(argv[2],failure,sys::fs::OF_None);
    if(failure)return 5;WriteBitcodeToFile(*module,output);return 0;
  }
  if(argc==3 || argc==4 && StringRef(argv[3])=="--classify") {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
    if(!module){error.print(argv[1],errs());return 2;}
    auto *function=module->getFunction(argv[2]);if(!function || function->isDeclaration())return 2;
    DominatorTree dominance(*function);LoopInfo loops(dominance);
    for(Loop *loop:loops.getLoopsInPreorder()) {
      auto bits=ebpfos::finiteMemoryLoopStateBits(*loop);
      std::cout<<function->getName().str()<<','<<(bits ? std::to_string(*bits) : "unproved");
      if(argc==4) {
        auto *latch=loop->getLoopLatch();
        auto *edge=latch ? dyn_cast<BranchInst>(latch->getTerminator()) : nullptr;
        std::cout<<','<<loops.getLoopsInPreorder().size()<<','<<hasMustProgress(loop)
                 <<','<<function->hasFnAttribute(Attribute::NoSync)
                 <<','<<loop->getSubLoops().size()<<','<<(edge && edge->isConditional());
      }
      std::cout<<'\n';
    }
    return 0;
  }
  struct Case {const char *name,*body;int bits;const char *helper="";bool progress=true,sync=true;const char *entry="";};
  std::vector<Case> cases={
    {"fixed_effect","%v=load i32,ptr %p\nstore i32 %v,ptr %p\n",40},
    {"overlapping_cells","store i32 7,ptr %p\n%q=getelementptr i8,ptr %p,i64 2\nstore i16 9,ptr %q\n",56},
    {"duplicate_cell","store i32 7,ptr %p\nstore i32 9,ptr %p\n",40},
    {"no_writes","%v=load i32,ptr %p\n",8},
    {"pointer_read_state","%a=phi ptr [%p,%entry],[%q,%head]\n%q=getelementptr i8,ptr %a,i64 1\n%v=load i8,ptr %a\n",64},
    {"paired_pointer_state","%a=phi ptr [%p,%entry],[%q,%head]\n%b=phi ptr [%p,%entry],[%r,%head]\n%q=getelementptr i8,ptr %a,i64 1\n%r=getelementptr i8,ptr %b,i64 2\n%v=load i8,ptr %a\n%w=load i8,ptr %b\n",64},
    {"paired_integer_state","%a=phi i8 [37,%entry],[%q,%head]\n%q=add i8 %a,3\n",8},
    {"aligned_cursor_period","%a=phi ptr [%p,%entry],[%q,%head]\n%q=getelementptr i8,ptr %a,i64 8\n",61},
    {"different_cursor_periods","%a=phi ptr [%p,%entry],[%q,%head]\n%b=phi ptr [%p,%entry],[%r,%head]\n%q=getelementptr i8,ptr %a,i64 8\n%r=getelementptr i8,ptr %b,i64 4\n",62},
    {"variable_cursor_stride","%a=phi ptr [%p,%entry],[%q,%head]\n%q=getelementptr i8,ptr %a,i8 %i\n",72},
    {"cached_read_transient","%a=phi ptr [%p,%entry],[%q,%head]\n%c=phi i8 [%seed,%entry],[%loaded,%head]\n%q=getelementptr i8,ptr %a,i64 1\n%loaded=load i8,ptr %q\n",65,"",true,true,"%seed=load i8,ptr %p\n"},
    {"cached_wrong_initial","%a=phi ptr [%p,%entry],[%q,%head]\n%c=phi i8 [%seed,%entry],[%loaded,%head]\n%q=getelementptr i8,ptr %a,i64 1\n%loaded=load i8,ptr %q\n",80,"",true,true,"%other=getelementptr i8,ptr %p,i64 1\n%seed=load i8,ptr %other\n"},
    {"cached_wrong_backedge","%a=phi ptr [%p,%entry],[%q,%head]\n%c=phi i8 [%seed,%entry],[%loaded,%head]\n%q=getelementptr i8,ptr %a,i64 1\n%loaded=load i8,ptr %a\n",80,"",true,true,"%seed=load i8,ptr %p\n"},
    {"cached_volatile","%a=phi ptr [%p,%entry],[%q,%head]\n%c=phi i8 [%seed,%entry],[%loaded,%head]\n%q=getelementptr i8,ptr %a,i64 1\n%loaded=load volatile i8,ptr %q\n",-1,"",true,true,"%seed=load i8,ptr %p\n"},
    {"read_helper","call void @effect(ptr %p)\n",8,"define internal void @effect(ptr %p) nosync nounwind {\n%v=load i32,ptr %p\nret void\n}\n"},
    {"outside_unknown_call","%v=load i32,ptr %p\n",8,"declare void @outside(ptr)\n",true,false,"call void @outside(ptr %p)\n"},
    {"outside_atomic","%v=load i32,ptr %p\n",8,"",true,false,"%old=atomicrmw add ptr %p,i32 1 seq_cst\n"},
    {"outside_fence","%v=load i32,ptr %p\n",8,"",true,false,"fence seq_cst\n"},
    {"inside_sync_helper","call void @effect(ptr %p)\n",-1,"define internal void @effect(ptr %p) nounwind {\n%old=atomicrmw add ptr %p,i32 1 seq_cst\nret void\n}\n",true,false},
    {"readonly_missing_progress","%v=load i32,ptr %p\n",-1,"",false},
    {"readonly_missing_nosync","%v=load i32,ptr %p\n",8,"",true,false},
    {"helper","call void @effect(ptr %p)\n",40,"define internal void @effect(ptr %p) nosync nounwind {\n%q=getelementptr i8,ptr %p,i64 4\nstore i32 9,ptr %q\nret void\n}\n"},
    {"aliased_actuals","call void @effect(ptr %p,ptr %p)\n",40,"define internal void @effect(ptr noalias %p,ptr noalias %q) nosync nounwind {\nstore i32 9,ptr %p\nstore i32 11,ptr %q\nret void\n}\n"},
    {"integer_intrinsic","%v=call i32 @llvm.smin.i32(i32 7,i32 9)\nstore i32 %v,ptr %p\n",40,"declare i32 @llvm.smin.i32(i32,i32)\n"},
    {"volatile_load","%v=load volatile i32,ptr %p\n",-1},
    {"volatile_store","store volatile i32 7,ptr %p\n",-1},
    {"atomic_load","%v=load atomic i32,ptr %p seq_cst,align 4\n",-1},
    {"atomic_store","store atomic i32 7,ptr %p seq_cst,align 4\n",-1},
    {"fence","fence seq_cst\n",-1},
    {"unknown_call","call void @effect(ptr %p)\n",-1,"declare void @effect(ptr) nosync nounwind\n"},
    {"readnone_call","%v=call i32 @effect()\n",-1,"declare i32 @effect() nosync nounwind memory(none)\n"},
    {"assembly","call void asm sideeffect \"\",\"~{memory}\"()\n",-1},
    {"variable_write","%q=getelementptr i8,ptr %p,i8 %i\nstore i32 7,ptr %q\n",-1},
    {"loaded_write","%q=load ptr,ptr %p\nstore i32 7,ptr %q\n",-1},
    {"pointer_store","store ptr %p,ptr %p\n",72},
    {"pointer_cell_helper","call void @effect(ptr %p)\n",72,"define internal void @effect(ptr %p) nosync nounwind {\nstore ptr %p,ptr %p\nret void\n}\n"},
    {"duplicate_pointer_cell","store ptr %p,ptr %p\nstore ptr null,ptr %p\n",72},
    {"volatile_pointer_store","store volatile ptr %p,ptr %p\n",-1},
    {"atomic_pointer_store","store atomic ptr %p,ptr %p seq_cst,align 8\n",-1},
    {"variable_pointer_cell","%q=getelementptr i8,ptr %p,i8 %i\nstore ptr %p,ptr %q\n",-1},
    {"pointer_poison","store ptr poison,ptr %p\n",-1},
    {"foreign_pointer_space","store ptr addrspace(1) null,ptr %p\n",-1},
    {"address_conversion","%v=ptrtoint ptr %p to i64\n",8},
    {"integer_pointer","%q=inttoptr i8 %i to ptr\n",8},
    {"freeze","%v=freeze i32 7\n",-1},
    {"poison","store i32 poison,ptr %p\n",-1},
    {"undefined","store i32 undef,ptr %p\n",-1},
    {"missing_progress","store i32 7,ptr %p\n",-1,"",false},
    {"missing_nosync","store i32 7,ptr %p\n",40,"",true,false},
    {"recursive_helper","call void @effect(ptr %p)\n",-1,"define internal void @effect(ptr %p) nosync nounwind {\ncall void @effect(ptr %p)\nret void\n}\n"},
    {"helper_stack","call void @effect(ptr %p)\n",-1,"define internal void @effect(ptr %p) nosync nounwind {\n%a=alloca i32\nstore i32 7,ptr %a\nret void\n}\n"},
    {"helper_bundles","call void @effect(ptr %p) [\"deopt\"(i32 7)]\n",-1,"define internal void @effect(ptr %p) nosync nounwind {ret void}\n"},
  };
  unsigned errors=0;
  for(const Case &test:cases) {
    std::string ir="target datalayout=\"e-m:e-p:64:64-i64:64-n8:16:32:64-S128\"\n";
    ir+=test.helper;ir+="define void @owner(ptr %p,i8 %stop) null_pointer_is_valid ";if(test.sync)ir+="nosync ";
    ir+="{\nentry:\n";ir+=test.entry;ir+="br label %head\nhead:\n%i=phi i8 [0,%entry],[%next,%head]\n";ir+=test.body;
    ir+="%next=add i8 %i,1\n%more=icmp ne i8 %next,%stop\nbr i1 %more,label %head,label %exit";
    if(test.progress)ir+=",!llvm.loop !0";
    ir+="\nexit:\nret void\n}\n";if(test.progress)ir+="!0=distinct !{!0,!1}\n!1=!{!\"llvm.loop.mustprogress\"}\n";
    LLVMContext context;SMDiagnostic error;auto module=parseAssemblyString(ir,error,context);
    if(!module || verifyModule(*module,&errs())) {if(!module)error.print(test.name,errs());return 2;}
    auto *function=module->getFunction("owner");DominatorTree dominance(*function);LoopInfo loops(dominance);
    std::string before,after;raw_string_ostream a(before),b(after);module->print(a,nullptr);a.flush();
    auto result=ebpfos::finiteMemoryLoopStateBits(*loops.getLoopsInPreorder().front());
    module->print(b,nullptr);b.flush();int bits=result ? *result : -1;
    bool passed=bits==test.bits && before==after;errors+=!passed;
    std::cout<<test.name<<','<<bits<<','<<passed<<'\n';
  }
  unsigned modelErrors=0;
  for(unsigned a=0;a<256;++a)for(unsigned b=0;b<256;++b) {
    unsigned x=0,y=37,count=0;
    do{x=(x+a)&255;y=(y+b)&255;++count;}while((x!=0 || y!=37) && count<=256);
    modelErrors+=count>256;
  }
  unsigned cursor=0,cached=0,visits=0;
  do {
    ++visits;if(!cursor && cached==1)break;
    cursor=(cursor+1)&255;cached=1;
  }while(visits<=512);
  bool transient=visits==257;errors+=modelErrors+!transient;
  std::cout<<"joint_period_exhaustive,65536,"<<(modelErrors==0)<<'\n';
  std::cout<<"initial_cached_transient,"<<visits<<','<<transient<<'\n';
  unsigned importCases=0;
  for (auto [name,setup,expected]:std::vector<std::tuple<const char *,const char *,const char *>>{
      {"empty_import","","native"},
      {"compatible_import","declare i32 @native(ptr) section \".ksyms\"\n","native"},
      {"source_body","define i32 @native(ptr %p) {ret i32 7}\n"
          "define i32 @caller(ptr %p) {%v=call i32 @native(ptr %p)\nret i32 %v}\n","native___ebpfos_compiler"},
      {"other_declaration","declare void @native()\n","native___ebpfos_compiler"},
      {"data_symbol","@native=global i32 7\n","native___ebpfos_compiler"},
      {"compatible_flavor","define i32 @native(ptr %p) {ret i32 7}\n"
          "declare i32 @native___ebpfos_compiler(ptr) section \".ksyms\"\n","native___ebpfos_compiler"},
      {"occupied_flavor","define i32 @native(ptr %p) {ret i32 7}\n"
          "define i32 @native___ebpfos_compiler(ptr %p) {ret i32 9}\n",nullptr}}) {
    LLVMContext context;SMDiagnostic error;auto module=parseAssemblyString(setup,error,context);
    if(!module){error.print(name,errs());return 2;}
    std::string before,after;raw_string_ostream a(before),b(after);module->print(a,nullptr);a.flush();
    auto *type=FunctionType::get(Type::getInt32Ty(context),{PointerType::getUnqual(context)},false);
    auto selected=ebpfos::nativeImportName(*module,"native",type);
    module->print(b,nullptr);b.flush();
    bool passed=before==after && (expected ? selected && *selected==expected : !selected);
    errors+=!passed;++importCases;std::cout<<name<<','<<(selected ? *selected : "refused")<<','<<passed<<'\n';
  }
  std::cout<<"COMPLETED,"<<cases.size()+importCases+2<<",errors,"<<errors<<'\n';return errors ? 1 : 0;
}
