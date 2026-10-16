// SPDX-License-Identifier: GPL-2.0-only
#include "undefined_operand.h"
#include <llvm/AsmParser/Parser.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/Module.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/raw_ostream.h>
#include <map>
int main(){
 llvm::LLVMContext context;llvm::SMDiagnostic error;
 auto module=llvm::parseAssemblyString(R"(
 declare void @required(i64 noundef)
 declare void @optional(i64)
 define void @poison_branch(){ br i1 poison, label %a, label %b
 a: ret void
 b: ret void }
 define void @undef_switch(){ switch i32 undef, label %a [i32 0, label %b]
 a: ret void
 b: ret void }
 define void @poison_argument(){ call void @required(i64 poison)
 ret void }
 define void @undef_callsite(){ call void @optional(i64 noundef undef)
 ret void }
 define void @defined(i1 %c){ br i1 %c, label %a, label %b
 a: call void @required(i64 0)
 ret void
 b: ret void }
 define void @unused_argument(){ call void @optional(i64 poison)
 ret void }
 define {i64,i64} @aggregate(){ %a=insertvalue {i64,i64} poison, i64 1, 0
 %b=insertvalue {i64,i64} %a, i64 2, 1
 ret {i64,i64} %b }
 )",error,context);
 if(!module){error.print("control",llvm::errs());return 1;}
 std::map<std::string,std::string> expected={{"poison_branch","poison_control"},{"undef_switch","undef_control"},{"poison_argument","poison_noundef_argument_0"},{"undef_callsite","undef_noundef_argument_0"},{"defined",""},{"unused_argument",""},{"aggregate",""}};
 for(auto &function:*module)if(!function.isDeclaration()){
  std::string found;
  for(auto &instruction:llvm::instructions(function)){
   auto result=component_link::undefinedOperand(instruction);if(!result.empty())found=result;
  }
  if(found!=expected.at(function.getName().str()))return 2;
  llvm::outs()<<function.getName()<<','<<(found.empty()?"compatible":found)<<'\n';
 }return 0;
}
