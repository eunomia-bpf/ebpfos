// SPDX-License-Identifier: GPL-2.0-only
#include "native_pointer_transport.h"
#include <llvm/AsmParser/Parser.h>
#include <llvm/Support/SourceMgr.h>
#include <cassert>
#include <iostream>
using namespace llvm;
int main() {
 const std::pair<const char *,bool> cases[]={
  {"store ptr %value, ptr %output\n ret void",true},
  {"store atomic ptr %value, ptr %output release, align 8\n ret void",true},
  {"%same = icmp eq ptr %value, null\n store ptr %value, ptr %output\n ret void",true},
  {"%copy = freeze ptr %value\n store ptr %copy, ptr %output\n ret void",true},
  {"%copy = select i1 %flag, ptr %value, ptr null\n store ptr %copy, ptr %output\n ret void",true},
  {"br i1 %flag, label %left, label %right\nleft: br label %merge\nright: br label %merge\nmerge: %copy = phi ptr [ %value, %left ], [ null, %right ]\n store ptr %copy, ptr %output\n ret void",true},
  {"%loaded = load i64, ptr %value\n store i64 %loaded, ptr %output\n ret void",false},
  {"store ptr %output, ptr %value\n ret void",false},
  {"store ptr %value, ptr %value\n ret void",false},
  {"%next = getelementptr i8, ptr %value, i64 1\n store ptr %next, ptr %output\n ret void",false},
  {"call void @consume(ptr %value)\n ret void",false},
  {"ret ptr %value",false},
  {"%other = addrspacecast ptr %value to ptr addrspace(1)\n ret void",false},
  {"%bits = ptrtoint ptr %value to i64\n store i64 %bits, ptr %output\n ret void",true},
  {"%bits = ptrtoint ptr %value to i32\n store i32 %bits, ptr %output\n ret void",false},
  {"%bits = ptrtoint ptr %value to i64\n %changed = add i64 %bits, 1\n store i64 %changed, ptr %output\n ret void",false},
  {"%bits = ptrtoint ptr %value to i64\n %copy = inttoptr i64 %bits to ptr\n store ptr %copy, ptr %output\n ret void",true},
  {"%bits = ptrtoint ptr %value to i64\n %copy = inttoptr i64 %bits to ptr\n %read = load i64, ptr %copy\n store i64 %read, ptr %output\n ret void",false},
  {"%bits = ptrtoint ptr %value to i64\n %copy = freeze i64 %bits\n store i64 %copy, ptr %output\n ret void",true},
  {"%bits = ptrtoint ptr %value to i64\n %copy = select i1 %flag, i64 %bits, i64 0\n store i64 %copy, ptr %output\n ret void",true},
  {"%bits = ptrtoint ptr %value to i64\n store atomic i64 %bits, ptr %output release, align 8\n ret void",true},
  {"%ordered = icmp ult ptr %value, %output\n ret void",false},
  {"%copy = select i1 %flag, ptr %value, ptr null\n %loaded = load i64, ptr %copy\n store i64 %loaded, ptr %output\n ret void",false},
  {"br label %loop\nloop: %copy = phi ptr [ %value, %entry ], [ %copy, %loop ]\n store ptr %copy, ptr %output\n br i1 %flag, label %loop, label %end\nend: ret void",true},
 };
 unsigned checks=0;
 for(auto [body,expected]:cases) {
  LLVMContext context;SMDiagnostic error;
  std::string source="declare void @consume(ptr)\ndefine ";
  source+=StringRef(body).contains("ret ptr")?"ptr":"void";
  source+=" @root(ptr %output, ptr %value, i1 %flag) {\nentry:\n";
  source+=body;source+="\n}\n";
  auto module=parseAssemblyString(source,error,context);
  if(!module){error.print("pointer transport",errs());return 1;}
  std::string before;raw_string_ostream a(before);module->print(a,nullptr);a.flush();
  assert(ebpfos::component_link::pointerTransportOnly(*module->getFunction("root")->getArg(1))==expected);
  std::string after;raw_string_ostream b(after);module->print(b,nullptr);b.flush();assert(before==after);
  ++checks;
 }
 for(bool allow:{false,true}) {
  LLVMContext context;SMDiagnostic error;
  auto module=parseAssemblyString("define void @root(ptr %output,i64 %value) {store i64 %value,ptr %output\n ret void}",error,context);
  assert(module && ebpfos::component_link::pointerTransportOnly(
      *module->getFunction("root")->getArg(1),{},allow)==allow);
  ++checks;
 }
 std::cout<<"pointer transport: "<<checks<<" read-only use-graph controls pass\n";
}
