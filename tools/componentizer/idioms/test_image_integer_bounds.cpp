// SPDX-License-Identifier: GPL-2.0-only
#include "image_integer_bounds.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
#include <iostream>
using namespace llvm;
struct Case { const char *name,*ir; const char *function; int argument; std::optional<uint64_t> maximum; bool complete=true,assembly=false; };
int main() {
  const Case cases[]={
    {"constant","define void @f(i64 %x){ret void} define void @a(){call void @f(i64 3) ret void}","f",0,3},
    {"maximum_of_all","define void @f(i64 %x){ret void} define void @a(){call void @f(i64 3) call void @f(i64 9) ret void}","f",0,9},
    {"one_unknown","define void @f(i64 %x){ret void} define void @a(i64 %y){call void @f(i64 3) call void @f(i64 %y) ret void}","f",0,{}},
    {"source_guard","define void @f(i64 %x){ret void} define void @a(i64 %y){%c=icmp ult i64 %y,4 br i1 %c,label %ok,label %end\nok:call void @f(i64 %y) br label %end\nend:ret void}","f",0,3},
    {"wrong_edge","define void @f(i64 %x){ret void} define void @a(i64 %y){%c=icmp ult i64 %y,4 br i1 %c,label %end,label %ok\nok:call void @f(i64 %y) br label %end\nend:ret void}","f",0,{}},
    {"signed_negative","define void @f(i64 %x){ret void} define void @a(i64 %y){%c=icmp slt i64 %y,4 br i1 %c,label %ok,label %end\nok:call void @f(i64 %y) br label %end\nend:ret void}","f",0,{}},
    {"assume","declare void @llvm.assume(i1) define void @f(i64 %x){ret void} define void @a(i64 %y){%c=icmp ult i64 %y,4 call void @llvm.assume(i1 %c) call void @f(i64 %y) ret void}","f",0,{}},
    {"poison","define void @f(i64 %x){ret void} define void @a(){call void @f(i64 poison) ret void}","f",0,{}},
    {"undef","define void @f(i64 %x){ret void} define void @a(){call void @f(i64 undef) ret void}","f",0,{}},
    {"escape","@p=global ptr @f define void @f(i64 %x){ret void} define void @a(){call void @f(i64 3) ret void}","f",0,{}},
    {"changed_type","define void @f(i64 %x){ret void} define void @a(){call void @f(i32 3) ret void}","f",0,{}},
    {"changed_convention","define fastcc void @f(i64 %x){ret void} define void @a(){call void @f(i64 3) ret void}","f",0,{}},
    {"open_image","define void @f(i64 %x){ret void} define void @a(){call void @f(i64 3) ret void}","f",0,{},false},
    {"local_image","define internal void @f(i64 %x){ret void} define void @a(){call void @f(i64 3) ret void}","f",0,3,false},
    {"physical_callers","define void @f(i64 %x){ret void} define void @a(){call void @f(i64 3) ret void}","f",0,{},true,true},
    {"no_callers","define void @f(i64 %x){ret void}","f",0,{}},
    {"chain","define void @f(i64 %x){ret void} define void @b(i64 %x){call void @f(i64 %x) ret void} define void @a(){call void @b(i64 7) ret void}","f",0,7},
    {"ungrounded_recursion","define void @f(i64 %x){call void @f(i64 %x) ret void}","f",0,{}},
    {"ungrounded_cycle","define void @f(i64 %x){call void @b(i64 %x) ret void} define void @b(i64 %x){call void @f(i64 %x) ret void} define void @a(){call void @b(i64 7) ret void}","f",0,{}},
    {"source_bounded_cycle","define void @f(i64 %x){%v=and i64 %x,3 call void @f(i64 %v) ret void} define void @a(){call void @f(i64 1) ret void}","f",0,3},
    {"local_alias","@alias=internal alias void(i64),ptr @f define void @f(i64 %x){ret void} define void @a(){call void @alias(i64 2) ret void}","f",0,2},
    {"return_constant","define i64 @f(){ret i64 5}","f",-1,5},
    {"return_chain","define i64 @f(){%v=call i64 @b() ret i64 %v} define i64 @b(){ret i64 6}","f",-1,6},
    {"return_argument","define i64 @f(i64 %x){ret i64 %x} define void @a(){%v=call i64 @f(i64 8) ret void}","f",-1,8},
    {"return_escape","@p=global ptr @f define i64 @f(i64 %x){ret i64 %x} define void @a(){%v=call i64 @f(i64 8) ret void}","f",-1,{}},
    {"return_all_edges","define i64 @f(i1 %c,i64 %x){br i1 %c,label %a,label %b\na:ret i64 3\nb:ret i64 %x}","f",-1,{}},
    {"return_poison","define i64 @f(){ret i64 poison}","f",-1,{}},
    {"return_cycle","define i64 @f(){%v=call i64 @f() ret i64 %v}","f",-1,{}},
    {"interposable","define weak i64 @f(){ret i64 5}","f",-1,{}},
    {"assembly_return","define i64 @f(){call void asm sideeffect \"ret\",\"\"() ret i64 5}","f",-1,{}},
  };
  for(const auto &item:cases) {
    LLVMContext context;SMDiagnostic error;auto module=parseAssemblyString(item.ir,error,context);
    if(!module){error.print(item.name,errs());return 1;}
    std::string before;raw_string_ostream original(before);module->print(original,nullptr);original.flush();
    ebpfos::ImageIntegerOptions options;options.completeImage=item.complete;
    options.openCallers=[&](const Function &f){return item.assembly && f.getName()==item.function;};
    auto result=ebpfos::inferImageIntegerBounds(*module,options);
    auto *f=module->getFunction(item.function);std::optional<uint64_t> actual;
    if(item.argument<0){auto value=result.facts.returns.find(f);if(value!=result.facts.returns.end())actual=value->second.maximum;}
    else {auto value=result.facts.arguments.find(f->getArg(item.argument));if(value!=result.facts.arguments.end())actual=value->second.maximum;}
    if(actual!=item.maximum){errs()<<item.name<<" wrong bound\n";return 1;}
    std::string after;raw_string_ostream revised(after);module->print(revised,nullptr);revised.flush();
    assert(before==after); // Includes all incoming optimization attributes.
    std::cout<<item.name<<",pass,"<<result.rounds<<'\n';
  }
  // Rerun from scratch after a new caller: no prior fact/attribute may seed it.
  LLVMContext context;SMDiagnostic error;
  auto module=parseAssemblyString("define void @f(i64 %x){ret void} define void @a(){call void @f(i64 3) ret void} define void @b(i64 %y){ret void}",error,context);
  auto *f=module->getFunction("f");auto first=ebpfos::inferImageIntegerBounds(*module,{true,{}});
  assert(first.facts.arguments.count(f->getArg(0)));
  CallInst::Create(f->getFunctionType(),f,{module->getFunction("b")->getArg(0)},"",module->getFunction("b")->getEntryBlock().getTerminator());
  auto second=ebpfos::inferImageIntegerBounds(*module,{true,{}});
  assert(!second.facts.arguments.count(f->getArg(0)));
  std::cout<<"new_caller_invalidates,pass,"<<second.rounds<<'\n';
}
