// SPDX-License-Identifier: GPL-2.0-only
#include "source_integer_bounds.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
int main() {
  using namespace llvm;
  LLVMContext context;SMDiagnostic error;
  auto module=parseAssemblyString(R"(
    declare void @llvm.assume(i1)
    define void @poison(ptr %p) { store i32 poison, ptr %p
      ret void }
    define void @undef(ptr %p) { store i32 undef, ptr %p
      ret void }
    define void @range_metadata(ptr %p, ptr %q) { %x=load i64, ptr %q, !range !0
      store i64 %x, ptr %p
      ret void }
    define void @assume(ptr %p, i64 %x) { %c=icmp ult i64 %x, 4
      call void @llvm.assume(i1 %c)
      store i64 %x, ptr %p
      ret void }
    define void @same_successor(ptr %p, i64 %x) { %c=icmp ult i64 %x, 4
      br i1 %c, label %body, label %body
    body: store i64 %x, ptr %p
      ret void }
    define void @merged_edge(ptr %p, i64 %x, i1 %choose) {
      br i1 %choose, label %check, label %body
    check: %c=icmp ult i64 %x, 4
      br i1 %c, label %body, label %done
    body: store i64 %x, ptr %p
      br label %done
    done: ret void }
    define void @phi_edges(ptr %p, i64 %x, i1 %choose) {
      br i1 %choose, label %check, label %constant
    check: %c=icmp ult i64 %x, 4
      br i1 %c, label %good, label %done
    good: br label %body
    constant: br label %body
    body: %n=phi i64 [%x,%good], [2,%constant]
      store i64 %n, ptr %p
      br label %done
    done: ret void }
    define void @phi_wrong_edge(ptr %p, i64 %x, i64 %y, i1 %choose) {
      %c=icmp ult i64 %x, 4
      br i1 %c, label %good, label %other
    good: br label %body
    other: br label %body
    body: %n=phi i64 [%y,%good], [%x,%other]
      store i64 %n, ptr %p
      ret void }
    define void @cycle(ptr %p, i64 %x) {
      br label %loop
    loop: %n=phi i64 [0,%0], [%next,%loop]
      %next=add i64 %n, 1
      %c=icmp ult i64 %next, %x
      br i1 %c, label %loop, label %done
    done: store i64 %n, ptr %p
      ret void }
    !0=!{i64 0,i64 4}
  )",error,context);
  if(!module){error.print("bounds",errs());return 1;}
  unsigned count=0;
  for(auto &function:*module)if(!function.isDeclaration()) {
    DominatorTree tree(function);
    for(auto &instruction:instructions(function))if(auto *store=dyn_cast<StoreInst>(&instruction)) {
      SmallPtrSet<Value *,16> active;
      auto bound=ebpfos::sourceIntegerBound(store->getValueOperand(),instruction,tree,active);
      bool expected=function.getName()=="phi_edges";
      if(bool(bound)!=expected || (bound && (bound->maximum!=3 || !bound->guarded))) {
        errs()<<"unexpected bound: "<<function.getName()<<'\n';return 2;
      }
      ++count;
    }
  }
  outs()<<"SOURCE_INTEGER_BOUND_CONTROLS "<<count<<'\n';
}
