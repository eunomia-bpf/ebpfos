// SPDX-License-Identifier: GPL-2.0-only
#include "typed_kernel_globals.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <iostream>
using namespace llvm;
int main() {
 struct Case {const char *name,*storage,*debug;bool accepted;};
 Case cases[]={
  {"nonempty","private unnamed_addr constant [2 x i8] c\"x\\00\"","",true},
  {"empty","private unnamed_addr constant [1 x i8] zeroinitializer","",true},
  {"several-zero-bytes","private unnamed_addr constant [4 x i8] zeroinitializer","",true},
  {"empty-with-anonymous-debug","private unnamed_addr constant [1 x i8] zeroinitializer",", !dbg !4",true},
  {"retained-named-zero","private unnamed_addr constant [1 x i8] zeroinitializer",", !ebpfos.source.global.debug !9",false},
  {"anonymous-expression","private unnamed_addr constant [1 x i8] zeroinitializer",", !dbg !4",false},
  {"named-empty","private unnamed_addr constant [1 x i8] zeroinitializer",", !dbg !4",false},
  {"named-nonempty","private unnamed_addr constant [2 x i8] c\"x\\00\"",", !dbg !4",false},
  {"mutable","private unnamed_addr global [1 x i8] zeroinitializer","",false},
  {"address-identity","private constant [1 x i8] zeroinitializer","",false},
  {"integer-object","private unnamed_addr constant [1 x i64] zeroinitializer","",false},
  {"pointer-object","private unnamed_addr constant [1 x ptr] zeroinitializer","",false},
  {"undefined","private unnamed_addr constant [1 x i8] undef","",false},
  {"externally-initialized","private unnamed_addr externally_initialized constant [1 x i8] zeroinitializer","",false},
  {"externally-initialized-nonempty","private unnamed_addr externally_initialized constant [2 x i8] c\"x\\00\"","",false},
 };
 unsigned count=0;
 for(auto &test:cases) {
  LLVMContext context;SMDiagnostic error;
  std::string text="target datalayout=\"e-p:64:64-i64:64-n32:64\"\n@g = ";
  text+=test.storage;text+=test.debug;text+="\ndefine ptr @observe() { ret ptr @g }\n";
  if(*test.debug) {
   text+=R"IR(
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!3}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "fixture", isOptimized: false, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "fixture.c", directory: "/")
!2 = !DIBasicType(name: "char", size: 8, encoding: DW_ATE_signed_char)
!3 = !{i32 2, !"Debug Info Version", i32 3}
!4 = !DIGlobalVariableExpression(var: !5, expr: !DIExpression())
)IR";
   text+="!9 = !{!4}\n";
   if(StringRef(test.name)=="anonymous-expression") {
    auto at=text.find("expr: !DIExpression()");
    text.replace(at,std::string("expr: !DIExpression()").size(),"expr: !DIExpression(DW_OP_plus_uconst, 0)");
   }
   text+="!5 = distinct !DIGlobalVariable(";
   if(StringRef(test.name).contains("named"))text+="name: \"source_object\", ";
   text+="scope: null, file: !1, line: 1, type: !2, isLocal: true, isDefinition: true)\n";
  }
  auto module=parseAssemblyString(text,error,context);
  if(!module) {error.print(test.name,errs());return 1;}
  if(verifyModule(*module,&errs()))return 2;
  bool accepted=ebpfos::native_set::anonymousKernelConstant(*module->getGlobalVariable("g",true));
  if(accepted!=test.accepted) {errs()<<test.name<<" unexpected constant storage role\n";return 3;}
  std::cout<<test.name<<",accepted="<<accepted<<'\n';++count;
 }
 std::cout<<"COMPLETED,"<<count<<",errors,0\n";
}
