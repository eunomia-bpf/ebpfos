// SPDX-License-Identifier: GPL-2.0-only
#include "pointer_field_postconditions.h"
#include "image_nonnull_arguments.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Support/SourceMgr.h"
#include <iostream>
#include <string>

int main() {
  using namespace llvm;
  struct Case {const char *name,*body,*value;unsigned returns;bool nonzero;};
  const Case cases[]={
    {"direct","store ptr %v,ptr %p\nret ptr %p","v",1,false},
    {"null_failure","store ptr %v,ptr %p\nbr i1 %c,label %yes,label %no\nyes:\nbr label %exit\nno:\nstore ptr null,ptr %p\nbr label %exit\nexit:\n%r=phi ptr [%p,%yes],[null,%no]\nret ptr %r","v",1,false},
    {"source_check","store ptr %v,ptr %p\n%ok=icmp ne ptr %v,null\nbr i1 %ok,label %yes,label %no\nyes:\nbr label %exit\nno:\nstore ptr null,ptr %p\nbr label %exit\nexit:\n%r=phi ptr [%p,%yes],[null,%no]\nret ptr %r","v",1,true},
    {"two_successes","store ptr %v,ptr %p\nbr i1 %c,label %yes,label %no\nyes:\nbr label %exit\nno:\nbr label %exit\nexit:\n%r=phi ptr [%p,%yes],[%p,%no]\nret ptr %r","v",2,false},
    {"different_successes","store ptr %v,ptr %p\nbr i1 %c,label %yes,label %no\nyes:\nbr label %exit\nno:\nstore ptr %a,ptr %p\nbr label %exit\nexit:\n%r=phi ptr [%p,%yes],[%p,%no]\nret ptr %r","",2,false},
    {"null_success","store ptr null,ptr %p\nret ptr %p","null",1,false},
    {"partial_success","store ptr %v,ptr %p\nstore i8 0,ptr %p\nret ptr %p","",1,false},
    {"opaque_success","store ptr %v,ptr %p\ncall void @mutate(ptr %p)\nret ptr %p","",1,false},
    {"readonly_success","store ptr %v,ptr %p\ncall void @observe(ptr %p)\nret ptr %p","v",1,false},
    {"alias_success","store ptr %v,ptr %p\nstore ptr null,ptr %a\nret ptr %p","",1,false},
    {"postjoin_overwrite","store ptr %v,ptr %p\nbr i1 %c,label %yes,label %no\nyes:\nbr label %exit\nno:\nbr label %exit\nexit:\n%r=phi ptr [%p,%yes],[null,%no]\nstore ptr null,ptr %p\nret ptr %r","null",1,false},
    {"postjoin_call","store ptr %v,ptr %p\nbr i1 %c,label %yes,label %no\nyes:\nbr label %exit\nno:\nbr label %exit\nexit:\n%r=phi ptr [%p,%yes],[null,%no]\ncall void @mutate(ptr %p)\nret ptr %r","",1,false},
    {"null_returns_only","store ptr %v,ptr %p\nret ptr null","",0,false},
    {"mixed_roots","store ptr %v,ptr %p\nbr i1 %c,label %yes,label %no\nyes:\nbr label %exit\nno:\nbr label %exit\nexit:\n%r=phi ptr [%p,%yes],[%a,%no]\nret ptr %r","",0,false},
    {"selected_return","store ptr %v,ptr %p\n%r=select i1 %c,ptr %p,ptr null\nret ptr %r","",0,false},
    {"offset_return","store ptr %v,ptr %p\n%r=getelementptr i8,ptr %p,i64 8\nret ptr %r","",0,false},
    {"failure_opaque","store ptr %v,ptr %p\nbr i1 %c,label %yes,label %no\nyes:\nret ptr %p\nno:\ncall void @mutate(ptr %p)\nret ptr null","v",1,false},
    {"unchecked_success","store ptr %v,ptr %p\n%ok=icmp ne ptr %v,null\nbr i1 %ok,label %yes,label %no\nyes:\nret ptr %p\nno:\nret ptr %p","v",2,false},
    {"integer_pointer","%x=inttoptr i64 256 to ptr\nstore ptr %x,ptr %p\nret ptr %p","x",1,false},
    {"atomic_clear","store ptr %v,ptr %p\n%old=cmpxchg ptr %p,ptr %v,ptr null seq_cst seq_cst\nret ptr %p","",1,false},
    {"loop_invariant","store ptr %v,ptr %p\nbr label %loop\nloop:\nstore ptr %v,ptr %p\nbr i1 %c,label %loop,label %exit\nexit:\nret ptr %p","v",1,false},
    {"loop_changes","store ptr %v,ptr %p\nbr label %loop\nloop:\nbr i1 %c,label %clear,label %exit\nclear:\nstore ptr null,ptr %p\nbr label %loop\nexit:\nret ptr %p","",1,false},
    {"unreachable_other_return","store ptr %v,ptr %p\nret ptr %p\ndead:\nret ptr %a","v",1,false},
    {"poison_return","store ptr %v,ptr %p\nret ptr poison","",0,false},
    {"optimization_attribute","store ptr %v,ptr %p\nret ptr %p","v",1,false},
    {"reentered_value","br label %loop\nloop:\n%i=phi i32 [0,%entry],[%next,%after]\n%cell=phi ptr [%a,%entry],[%v,%after]\n%first=icmp eq i32 %i,0\nbr i1 %first,label %save,label %after\nsave:\nstore ptr %cell,ptr %p\nbr label %after\nafter:\n%next=add i32 %i,1\n%more=icmp ult i32 %next,2\nbr i1 %more,label %loop,label %exit\nexit:\nret ptr %p","",1,false},
  };
  unsigned failures=0;
  for (const auto &test:cases) {
    LLVMContext context;SMDiagnostic error;
    std::string ir="target datalayout=\"e-m:e-p:64:64-i64:64-n8:16:32:64-S128\"\n"
      "declare ptr @raw()\ndeclare void @mutate(ptr)\ndeclare void @observe(ptr) memory(read)\n"
      "define ptr @check(ptr %v,i1 %c,ptr %a) null_pointer_is_valid {\nentry:\n%p=call ptr @raw()\n";
    ir+=test.body;ir+="\n}\n";
    if (StringRef(test.name)=="optimization_attribute")
      ir.replace(ir.find("ptr %v,i1"),9,"ptr nonnull %v,i1");
    auto module=parseAssemblyString(ir,error,context);
    if (!module) {error.print(test.name,errs());return 2;}
    auto &function=*module->getFunction("check");StoreInst *representative=nullptr;
    CallBase *root=nullptr;
    for (Instruction &instruction:instructions(function)) {
      if (auto *call=dyn_cast<CallBase>(&instruction);call && call->getName()=="p")root=call;
      if (!representative)representative=dyn_cast<StoreInst>(&instruction);
    }
    DominatorTree dominance(function);
    auto result=ebpfos::pointerFieldResult(*representative,dominance,root);
    std::string value=result.value ? isa<ConstantPointerNull>(result.value) ? "null" :
        result.value->getName().str() : "";
    SmallPtrSet<const Argument *,4> checked;ebpfos::ImageNonnullOptions options;
    bool nonzero=result.value && result.returns;
    if (result.value)for (Instruction *site:result.contexts)
      nonzero &= ebpfos::sourceNonnullAt(result.value,*site,dominance,checked,options);
    bool passed=value==test.value && result.returns==test.returns && nonzero==test.nonzero;
    std::cout<<test.name<<','<<passed<<','<<value<<','<<result.returns<<','<<nonzero<<'\n';
    failures+=!passed;
  }
  std::cout<<"COMPLETED,"<<std::size(cases)<<",errors,"<<failures<<'\n';
  return failures ? 1 : 0;
}
