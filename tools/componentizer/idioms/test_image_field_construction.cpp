// SPDX-License-Identifier: GPL-2.0-only
#include "image_field_construction.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Support/SourceMgr.h"
#include <string>
#include <vector>
using namespace llvm;
struct Case {const char *name,*body,*actual;int expected;unsigned returns=1;bool storage=true;bool wrongCallingConv=false;};
int main() {
  std::vector<Case> cases={
    {"stack_disjoint","store ptr %v,ptr %s\nstore ptr null,ptr %other\nret void","ptr %a,ptr %v,ptr %b",1},
    {"static_disjoint","store ptr %v,ptr %s\nstore ptr null,ptr %other\nret void","ptr @a,ptr %v,ptr @b",1},
    {"stack_same","store ptr %v,ptr %s\nstore ptr null,ptr %other\nret void","ptr %a,ptr %v,ptr %a",2},
    {"static_same","store ptr %v,ptr %s\nstore ptr null,ptr %other\nret void","ptr @a,ptr %v,ptr @a",2},
    {"same_other_field","store ptr %v,ptr %s\nstore ptr null,ptr %other\nret void","ptr %a,ptr %v,ptr %a8",1},
    {"partial","store ptr %v,ptr %s\nstore i32 0,ptr %s\nret void","ptr %a,ptr %v,ptr %b",0},
    {"integer","store ptr %v,ptr %s\nstore i64 0,ptr %s\nret void","ptr %a,ptr %v,ptr %b",0},
    {"conditional","br i1 %c,label %yes,label %exit\nyes:\nstore ptr %v,ptr %s\nbr label %exit\nexit:\nret void","ptr %a,ptr %v,ptr %b",0},
    {"same_returns","store ptr %v,ptr %s\nbr i1 %c,label %yes,label %no\nyes:\nret void\nno:\nret void","ptr %a,ptr %v,ptr %b",1,2},
    {"different_returns","store ptr %v,ptr %s\nbr i1 %c,label %yes,label %no\nyes:\nret void\nno:\nstore ptr null,ptr %s\nret void","ptr %a,ptr %v,ptr %b",0,2},
    {"dynamic_disjoint","store ptr %v,ptr %s\n%p=getelementptr i8,ptr %other,i64 %n\nstore ptr null,ptr %p\nret void","ptr %a,ptr %v,ptr %b",0},
    {"dynamic_same","store ptr %v,ptr %s\n%p=getelementptr i8,ptr %other,i64 %n\nstore ptr null,ptr %p\nret void","ptr %a,ptr %v,ptr %a",0},
    {"memset_disjoint","store ptr %v,ptr %s\ncall void @llvm.memset.p0.i64(ptr %other,i8 0,i64 %n,i1 false)\nret void","ptr %a,ptr %v,ptr %b",0},
    {"memset_alias","store ptr %v,ptr %s\ncall void @llvm.memset.p0.i64(ptr %other,i8 0,i64 %n,i1 false)\nret void","ptr %a,ptr %v,ptr %a",0},
    {"opaque_call","store ptr %v,ptr %s\ncall void @mutate(ptr %other)\nret void","ptr %a,ptr %v,ptr %b",0},
    {"readonly_call","store ptr %v,ptr %s\ncall void @observe(ptr %s)\nret void","ptr %a,ptr %v,ptr %b",0},
    {"opaque_asm","store ptr %v,ptr %s\ncall void asm sideeffect \"\",\"\"() memory(none)\nret void","ptr %a,ptr %v,ptr %b",1},
    {"cmpxchg","store ptr %v,ptr %s\n%x=cmpxchg ptr %s,ptr %v,ptr null seq_cst seq_cst\nret void","ptr %a,ptr %v,ptr %b",0},
    {"atomic_disjoint","store ptr %v,ptr %s\n%x=atomicrmw add ptr %other,i64 1 seq_cst\nret void","ptr %a,ptr %v,ptr %b",1},
    {"atomic_alias","store ptr %v,ptr %s\n%x=atomicrmw add ptr %other,i64 1 seq_cst\nret void","ptr %a,ptr %v,ptr %a",0},
    {"loop_same","store ptr %v,ptr %s\nbr label %loop\nloop:\nstore ptr %v,ptr %s\nbr i1 %c,label %loop,label %exit\nexit:\nret void","ptr %a,ptr %v,ptr %b",1},
    {"loop_clear","store ptr %v,ptr %s\nbr label %loop\nloop:\nbr i1 %c,label %clear,label %exit\nclear:\nstore ptr null,ptr %s\nbr label %loop\nexit:\nret void","ptr %a,ptr %v,ptr %b",0},
    {"no_return","store ptr %v,ptr %s\nbr label %loop\nloop:\nbr label %loop","ptr %a,ptr %v,ptr %b",0,0},
    {"dead_return","store ptr %v,ptr %s\nret void\ndead:\nstore ptr null,ptr %s\nret void","ptr %a,ptr %v,ptr %b",1},
    {"opaque_object","store ptr %v,ptr %s\nret void","ptr %allocated,ptr %v,ptr %b",0,0,false},
    {"opaque_alias","store ptr %v,ptr %s\nstore ptr null,ptr %other\nret void","ptr %a,ptr %v,ptr %allocated",0},
    {"loaded_object","store ptr %v,ptr %s\nret void","ptr %loaded,ptr %v,ptr %b",0,0,false},
    {"incoming_object","store ptr %v,ptr %s\nret void","ptr %input,ptr %v,ptr %b",0,0,false},
    {"null_value","store ptr %v,ptr %s\nret void","ptr %a,ptr null,ptr %b",2},
    {"integer_value","store ptr %v,ptr %s\nret void","ptr %a,ptr inttoptr (i64 17 to ptr),ptr %b",3},
    {"uninitialized_exit","br i1 %c,label %yes,label %exit\nyes:\nstore ptr %v,ptr %s\nbr label %exit\nexit:\nret void","ptr @a,ptr %v,ptr @b",0},
    {"caller_offset","store ptr %v,ptr %s\nret void","ptr %a8,ptr %v,ptr %b",1},
    {"caller_overlap","store ptr %v,ptr %s\nstore ptr null,ptr %other\nret void","ptr %a,ptr %v,ptr %a4",0},
    {"caller_outside","store ptr %v,ptr %s\nret void","ptr %a12,ptr %v,ptr %b",0,0,false},
    {"caller_negative","store ptr %v,ptr %s\nret void","ptr %negative,ptr %v,ptr %b",0,0,false},
    {"caller_dynamic","store ptr %v,ptr %s\nret void","ptr %moving,ptr %v,ptr %b",0,0,false},
    {"variable_alloca","store ptr %v,ptr %s\nret void","ptr %dynamic,ptr %v,ptr %b",0,0,false},
    {"weak_object","store ptr %v,ptr %s\nret void","ptr @weak,ptr %v,ptr %b",0,0,false},
    {"external_object","store ptr %v,ptr %s\nret void","ptr @external,ptr %v,ptr %b",0,0,false},
    {"numeric_object","store ptr %v,ptr %s\nret void","ptr %numeric,ptr %v,ptr %b",0,0,false},
    {"zero_bulk","store ptr %v,ptr %s\ncall void @llvm.memset.p0.i64(ptr %s,i8 0,i64 0,i1 false)\nret void","ptr %a,ptr %v,ptr %b",1},
    {"static_effect_disjoint","store ptr %v,ptr %s\nstore ptr null,ptr @a\nret void","ptr @b,ptr %v,ptr @a",1},
    {"static_effect_alias","store ptr %v,ptr %s\nstore ptr null,ptr @a\nret void","ptr @a,ptr %v,ptr @b",2},
    {"undefined_value","store ptr %v,ptr %s\nret void","ptr %a,ptr undef,ptr %b",0},
    {"poison_value","store ptr %v,ptr %s\nret void","ptr %a,ptr poison,ptr %b",0},
    // An exact return value does not prove exclusive construction or publication.
    {"escaped_object","store ptr %s,ptr @escaped\nstore ptr %v,ptr %s\nret void","ptr %a,ptr %v,ptr %b",1},
    {"opaque_before_store","call void @mutate(ptr %s)\nstore ptr %v,ptr %s\nret void","ptr %a,ptr %v,ptr %b",1},
    {"other_inside","store ptr %v,ptr %s\nstore ptr null,ptr %other\nret void","ptr %a,ptr %v,ptr %b8",1},
    {"other_outside","store ptr %v,ptr %s\nstore ptr null,ptr %other\nret void","ptr %a,ptr %v,ptr %b12",0},
    {"other_negative","store ptr %v,ptr %s\nstore ptr null,ptr %other\nret void","ptr %a,ptr %v,ptr %bnegative",0},
    {"other_offset_overflow","store ptr %v,ptr %s\n%p=getelementptr i8,ptr %other,i64 8\nstore ptr null,ptr %p\nret void","ptr %a,ptr %v,ptr %boverflow",0},
    {"bounded_bulk","store ptr %v,ptr %s\ncall void @llvm.memset.p0.i64(ptr %other,i8 0,i64 8,i1 false)\nret void","ptr %a,ptr %v,ptr %b8",1},
    {"crossing_bulk","store ptr %v,ptr %s\ncall void @llvm.memset.p0.i64(ptr %other,i8 0,i64 16,i1 false)\nret void","ptr %a,ptr %v,ptr %b8",0},
    {"overflow_bulk","store ptr %v,ptr %s\ncall void @llvm.memset.p0.i64(ptr %other,i8 0,i64 18446744073709551615,i1 false)\nret void","ptr %a,ptr %v,ptr %b8",0},
    {"wrong_calling_convention","store ptr %v,ptr %s\nret void","ptr %a,ptr %v,ptr %b",0,0,false,true},
    {"helper_same_object_disjoint","store ptr %v,ptr %s\ncall void @leaf(ptr %other)\nret void","ptr %a,ptr %v,ptr %a8",1},
    {"helper_same_object_overlap","store ptr %v,ptr %s\ncall void @leaf(ptr %other)\nret void","ptr %a,ptr %v,ptr %a",0},
    {"helper_other_stack","store ptr %v,ptr %s\ncall void @leaf(ptr %other)\nret void","ptr %a,ptr %v,ptr %b8",1},
    {"helper_other_stack_oob","store ptr %v,ptr %s\ncall void @leaf(ptr %other)\nret void","ptr %a,ptr %v,ptr %b12",0},
    {"helper_same_stack_oob","store ptr %v,ptr %s\ncall void @leaf(ptr %other)\nret void","ptr %a,ptr %v,ptr %a12",0},
    {"helper_other_global","store ptr %v,ptr %s\ncall void @leaf(ptr %other)\nret void","ptr @a,ptr %v,ptr @b",1},
    {"helper_global_overlap","store ptr %v,ptr %s\ncall void @leaf(ptr @a)\nret void","ptr @a,ptr %v,ptr @b",0},
    {"helper_loaded_child","store ptr %v,ptr %s\ncall void @loaded_child(ptr %s)\nret void","ptr %a,ptr %v,ptr %b",0},
    {"helper_nested_private","store ptr %v,ptr %s\ncall void @private_child()\nret void","ptr %a,ptr %v,ptr %b",1},
    {"helper_noalias_actual_alias","store ptr %v,ptr %s\ncall void @alias_pair(ptr %s,ptr %other)\nret void","ptr %a,ptr %v,ptr %a",0},
    {"helper_lifetime_same","store ptr %v,ptr %s\ncall void @llvm.lifetime.end.p0(i64 8,ptr %s)\nret void","ptr %a,ptr %v,ptr %b",0},
    {"helper_lifetime_other","store ptr %v,ptr %s\ncall void @llvm.lifetime.end.p0(i64 8,ptr %other)\nret void","ptr %a,ptr %v,ptr %b",1},
  };
  unsigned failures=0;
  for (const auto &test:cases) {
    std::string source="target datalayout=\"e-m:e-p:64:64-i64:64-n8:16:32:64-S128\"\n"
      "%S=type {ptr,i64}\n@a=internal global %S zeroinitializer\n@b=internal global %S zeroinitializer\n"
      "@weak=weak global %S zeroinitializer\n@external=external global %S\n"
      "@escaped=internal global ptr null\n"
      "declare ptr @allocate()\ndeclare void @mutate(ptr)\ndeclare void @observe(ptr) memory(read)\n"
      "declare void @llvm.memset.p0.i64(ptr,i8,i64,i1)\n"
      "declare void @llvm.lifetime.end.p0(i64,ptr)\n"
      "define internal void @leaf(ptr %p) {store i64 7,ptr %p\nret void}\n"
      "define internal void @loaded_child(ptr %p) {%v=load ptr,ptr %p\nstore i64 7,ptr %v\nret void}\n"
      "define internal void @private_child() {%local=alloca i64\ncall void @leaf(ptr %local)\nret void}\n"
      "define internal void @alias_pair(ptr noalias %p,ptr noalias %q) {%a=getelementptr i8,ptr %p,i64 8\nstore i64 7,ptr %a\nstore i64 9,ptr %q\nret void}\n"
      "define internal void @ctor(ptr %s,ptr %v,ptr %other,i1 %c,i64 %n){\nentry:\n";
    source+=test.body;
    source+="\n}\ndefine void @caller(ptr %input,ptr %v,i1 %c,i64 %n){\n"
      "%a=alloca %S\n%b=alloca %S\n%a8=getelementptr i8,ptr %a,i64 8\n"
      "%a4=getelementptr i8,ptr %a,i64 4\n%a12=getelementptr i8,ptr %a,i64 12\n"
      "%b8=getelementptr i8,ptr %b,i64 8\n%b12=getelementptr i8,ptr %b,i64 12\n"
      "%bnegative=getelementptr i8,ptr %b,i64 -1\n%boverflow=getelementptr i8,ptr %b,i64 9223372036854775807\n"
      "%negative=getelementptr i8,ptr %a,i64 -1\n%moving=getelementptr i8,ptr %a,i64 %n\n"
      "%dynamic=alloca %S,i64 %n\n%numeric=inttoptr i64 %n to ptr\n"
      "%allocated=call ptr @allocate()\n%loaded=load ptr,ptr %input\ncall void @ctor(";
    source+=test.actual;source+=",i1 %c,i64 %n)\nret void\n}\n";
    LLVMContext context;SMDiagnostic diagnostic;
    auto module=parseAssemblyString(source,diagnostic,context);
    if (!module || verifyModule(*module,&errs())) {if(!module)diagnostic.print("construction",errs());return 2;}
    Function *callee=module->getFunction("ctor"),*caller=module->getFunction("caller");
    StoreInst *representative=nullptr;CallBase *call=nullptr;
    for (Instruction &instruction:instructions(*callee))if (auto *store=dyn_cast<StoreInst>(&instruction)) {
      if (store->getPointerOperand()==callee->getArg(0) && store->getValueOperand()==callee->getArg(1)) {representative=store;break;}
    }
    for (Instruction &instruction:instructions(*caller))if (auto *site=dyn_cast<CallBase>(&instruction))
      if (site->getCalledFunction()==callee)call=site;
    if (test.wrongCallingConv)call->setCallingConv(CallingConv::Fast);
    std::string before,after;raw_string_ostream original(before),current(after);
    module->print(original,nullptr);original.flush();
    auto result=ebpfos::imageFieldConstructionAtCall(*call,*representative);
    module->print(current,nullptr);current.flush();
    int observed=!result.value ? 0 : isa<ConstantPointerNull>(result.value) ? 2 :
      isa<ConstantExpr>(result.value) ? 3 : result.value==caller->getArg(1) ? 1 : -1;
    bool pass=observed==test.expected && result.returns==test.returns && result.actualStorage==test.storage && before==after;
    outs()<<test.name<<","<<observed<<","<<result.returns<<","<<result.actualStorage<<","<<pass<<"\n";
    failures+=!pass;
    if (StringRef(test.name)=="stack_disjoint") {
      DominatorTree dominance(*callee);
      failures+=ebpfos::pointerFieldResult(*representative,dominance).value!=nullptr;
    }
  }
  outs()<<"cases="<<cases.size()<<" failures="<<failures<<" read_promotions=0\n";
  return failures ? 1 : 0;
}
