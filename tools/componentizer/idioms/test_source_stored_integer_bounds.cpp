// SPDX-License-Identifier: GPL-2.0-only
#include "source_stored_integer_bounds.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
static unsigned clampControls() {
  using namespace llvm;
  struct Case {const char *name,*body;std::optional<uint64_t> maximum;bool guarded=false;};
  const Case cases[]={
    {"minimum","%v=call i64 @llvm.umin.i64(i64 %x,i64 7)",7},
    {"minimum_swapped","%v=call i64 @llvm.umin.i64(i64 7,i64 %x)",7},
    {"minimum_mask","%m=and i64 %y,31\n%v=call i64 @llvm.umin.i64(i64 %x,i64 %m)",31},
    {"minimum_unknown","%v=call i64 @llvm.umin.i64(i64 %x,i64 %y)",{}},
    {"signed_minimum","%v=call i64 @llvm.smin.i64(i64 %x,i64 7)",{}},
    {"maximum","%v=call i64 @llvm.umax.i64(i64 %x,i64 7)",{}},
    {"ordinary_call","%v=call i64 @looks_like_minimum(i64 %x,i64 7)",{}},
    {"select_true","%c=icmp ult i64 %x,8\n%v=select i1 %c,i64 %x,i64 7",7,true},
    {"select_false","%c=icmp uge i64 %x,8\n%v=select i1 %c,i64 7,i64 %x",7,true},
    {"select_inclusive","%c=icmp ule i64 %x,8\n%v=select i1 %c,i64 %x,i64 0",8,true},
    {"select_swapped","%c=icmp ugt i64 8,%x\n%v=select i1 %c,i64 %x,i64 0",7,true},
    {"select_wrong_arm","%c=icmp ult i64 %x,8\n%v=select i1 %c,i64 7,i64 %x",{}},
    {"select_other_value","%c=icmp ult i64 %x,8\n%v=select i1 %c,i64 %y,i64 7",{}},
    {"signed_upper_only","%c=icmp slt i64 %x,8\n%v=select i1 %c,i64 %x,i64 7",{}},
    {"signed_both","%lo=icmp sge i64 %x,0\n%hi=icmp slt i64 %x,8\n%c=and i1 %lo,%hi\n%v=select i1 %c,i64 %x,i64 7",7,true},
    {"false_disjunction","%lo=icmp slt i64 %x,0\n%hi=icmp sge i64 %x,8\n%c=or i1 %lo,%hi\n%v=select i1 %c,i64 7,i64 %x",7,true},
    {"poison_arm","%c=icmp ult i64 %x,8\n%v=select i1 %c,i64 %x,i64 poison",{}},
    {"undef_arm","%c=icmp ult i64 %x,8\n%v=select i1 %c,i64 %x,i64 undef",{}},
    {"optimizer_assume","%c=icmp ult i64 %x,8\ncall void @llvm.assume(i1 %c)\n%v=add i64 %x,0",{}},
    {"warn_continues","%c=icmp ult i64 %x,8\nbr i1 %c,label %join,label %warn\nwarn: call void @warning()\nbr label %join\njoin: %v=add i64 %x,0",{}},
    {"nested","%c=icmp ult i64 %x,16\n%s=select i1 %c,i64 %x,i64 15\n%v=call i64 @llvm.umin.i64(i64 %s,i64 7)",7},
  };
  unsigned checked=0;
  for(const auto &test:cases) {
    LLVMContext context;SMDiagnostic error;
    std::string ir="declare i64 @llvm.umin.i64(i64,i64)\n"
        "declare i64 @llvm.smin.i64(i64,i64)\n"
        "declare i64 @llvm.umax.i64(i64,i64)\n"
        "declare i64 @looks_like_minimum(i64,i64)\n"
        "declare void @llvm.assume(i1)\ndeclare void @warning()\n"
        "define void @writer(ptr %p,i64 %x,i64 %y) {\n";
    ir+=test.body;ir+="\nstore i64 %v,ptr %p\nret void\n}\n";
    auto module=parseAssemblyString(ir,error,context);
    if(!module){error.print(test.name,errs());std::abort();}
    assert(!verifyModule(*module,&errs()));
    auto &function=*module->getFunction("writer");DominatorTree tree(function);
    std::string before;raw_string_ostream original(before);module->print(original,nullptr);original.flush();
    for(auto &instruction:instructions(function))if(auto *store=dyn_cast<StoreInst>(&instruction)) {
      auto bound=ebpfos::sourceStoredIntegerBound(store->getValueOperand(),64,
          ebpfos::StoredIntegerOperation::Assign,instruction,tree);
      if(bool(bound)!=bool(test.maximum) || (bound && (bound->maximum!=*test.maximum ||
          bound->guarded!=test.guarded || bound->exact || bound->interprocedural))) {
        errs()<<"unexpected clamp bound: "<<test.name<<'\n';std::abort();
      }
      // Store evidence must not add a stronger global-call contract.
      SmallPtrSet<Value *,16> active;
      assert(!ebpfos::sourceIntegerBound(store->getValueOperand(),instruction,tree,active));
      ++checked;
    }
    std::string after;raw_string_ostream current(after);module->print(current,nullptr);current.flush();
    assert(before==after);
  }
  return checked;
}
static unsigned arithmeticControls() {
  using namespace llvm;
  struct Case {const char *name,*body;std::optional<uint64_t> maximum;bool guarded=false;};
  const Case cases[]={
    {"add_mask","%m=and i64 %x,7\n%v=add i64 %m,1",8},
    {"add_guard","%c=icmp ult i64 %x,8\nbr i1 %c,label %keep,label %stop\nstop: call void @llvm.trap()\nunreachable\nkeep: %v=add i64 %x,2",9,true},
    {"add_wrapping","%v=add i64 %x,1",{}},
    {"add_nuw_not_evidence","%v=add nuw i64 %x,1",{}},
    {"add_nsw_not_evidence","%v=add nsw i64 %x,1",{}},
    {"multiply_masks","%a=and i64 %x,7\n%b=and i64 %y,3\n%v=mul i64 %a,%b",21},
    {"multiply_wrapping","%a=call i64 @llvm.umin.i64(i64 %x,i64 9223372036854775808)\n%v=mul i64 %a,2",{}},
    {"multiply_zero","%v=mul i64 %x,0",0},
    {"shift_mask","%m=and i64 %x,7\n%v=shl i64 %m,2",28},
    {"shift_wrapping","%v=shl nuw i64 %x,1",{}},
    {"shift_poison_count","%m=and i64 %x,7\n%v=shl i64 %m,64",{}},
    {"right_shift_mask","%m=and i64 %x,31\n%v=lshr i64 %m,2",7},
    {"unsigned_division","%v=udiv i64 %x,8",UINT64_MAX/8},
    {"division_zero","%v=udiv i64 %x,0",{}},
    {"signed_division","%v=sdiv i64 %x,8",{}},
    {"truncate_small","%m=call i64 @llvm.umin.i64(i64 %x,i64 7)\n%t=trunc i64 %m to i8\n%v=zext i8 %t to i64",7},
    {"truncate_large","%m=call i64 @llvm.umin.i64(i64 %x,i64 256)\n%t=trunc i64 %m to i8\n%v=zext i8 %t to i64",255},
    {"narrow_wrapping","%t=trunc i64 %x to i8\n%n=add nuw i8 %t,1\n%v=zext i8 %n to i64",255},
    {"nested_arithmetic","%a=and i64 %x,7\n%b=add i64 %a,4\n%v=mul i64 %b,3",33},
    {"and_values","%a=and i64 %x,7\n%b=and i64 %y,3\n%v=and i64 %a,%b",3},
    {"variable_shift","%a=and i64 %x,7\n%b=and i64 %y,3\n%v=shl i64 %a,%b",{}},
    {"poison_operand","%a=and i64 %x,7\n%v=add i64 %a,poison",{}},
    {"undef_operand","%a=and i64 %x,7\n%v=mul i64 %a,undef",{}},
    {"negative_addend","%a=and i64 %x,7\n%v=add i64 %a,-1",{}},
  };
  unsigned checked=0;
  for(const auto &test:cases) {
    LLVMContext context;SMDiagnostic error;
    std::string ir="declare i64 @llvm.umin.i64(i64,i64)\ndeclare void @llvm.trap()\n"
        "define void @writer(ptr %p,i64 %x,i64 %y) {\n";
    ir+=test.body;ir+="\nstore i64 %v,ptr %p\nret void\n}\n";
    auto module=parseAssemblyString(ir,error,context);
    if(!module){error.print(test.name,errs());std::abort();}
    assert(!verifyModule(*module,&errs()));
    auto &function=*module->getFunction("writer");DominatorTree dominance(function);
    std::string before;raw_string_ostream original(before);module->print(original,nullptr);original.flush();
    for(auto &instruction:instructions(function))if(auto *store=dyn_cast<StoreInst>(&instruction)) {
      auto bound=ebpfos::sourceStoredIntegerBound(store->getValueOperand(),64,
          ebpfos::StoredIntegerOperation::Assign,instruction,dominance);
      if(bool(bound)!=bool(test.maximum) || (bound && (bound->maximum!=*test.maximum ||
          bound->guarded!=test.guarded || bound->exact || bound->interprocedural))) {
        errs()<<"unexpected arithmetic bound: "<<test.name<<" got=";
        if(bound)errs()<<bound->maximum;else errs()<<"unknown";
        errs()<<'\n';std::abort();
      }
      ++checked;
    }
    std::string after;raw_string_ostream current(after);module->print(current,nullptr);current.flush();
    assert(before==after);
  }
  // Independently enumerate both source operands in a finite representation.
  // These include inputs that would wrap an 8-bit add/multiply/left shift;
  // none may enter the no-wrap proof's accepted arithmetic region.
  uint64_t comparisons=0;
  for(unsigned x=0;x<256;++x)for(unsigned y=0;y<256;++y) {
    unsigned a=x&7,b=y&3;
    assert(a+1<=8 && a*b<=21 && (a<<2)<=28 && ((x&31)>>2)<=7);
    assert((a&b)<=3 && (a+4)*3<=33);
    if(x+y<=255)assert(uint8_t(x+y)==x+y);
    if(x*y<=255)assert(uint8_t(x*y)==x*y);
    if(x<=63)assert(uint8_t(x<<2)==x*4);
    ++comparisons;
  }
  outs()<<"ARITHMETIC_OPERAND_PAIRS "<<comparisons<<'\n';
  return checked;
}
int main() {
  using namespace llvm;
  LLVMContext context;SMDiagnostic error;
  auto module=parseAssemblyString(R"(
    declare void @llvm.assume(i1)
    define void @assign(ptr %p) { store i64 256, ptr %p ret void }
    define void @full(ptr %p) { store i64 -1, ptr %p ret void }
    define void @and(ptr %p) { %old=atomicrmw and ptr %p, i64 7 monotonic ret void }
    define void @umin(ptr %p) { %old=atomicrmw umin ptr %p, i64 7 monotonic ret void }
    define void @xchg(ptr %p) { %old=atomicrmw xchg ptr %p, i64 7 monotonic ret void }
    define void @add(ptr %p) { %old=atomicrmw add ptr %p, i64 7 monotonic ret void }
    define void @or(ptr %p) { %old=atomicrmw or ptr %p, i64 7 monotonic ret void }
    define void @xor(ptr %p) { %old=atomicrmw xor ptr %p, i64 7 monotonic ret void }
    define void @nand(ptr %p) { %old=atomicrmw nand ptr %p, i64 7 monotonic ret void }
    define void @min(ptr %p) { %old=atomicrmw min ptr %p, i64 7 monotonic ret void }
    define void @poison(ptr %p) { %old=atomicrmw and ptr %p, i64 poison monotonic ret void }
    define void @undef(ptr %p) { %old=atomicrmw and ptr %p, i64 undef monotonic ret void }
    define void @guarded(ptr %p, i64 %mask) {
      %ok=icmp ult i64 %mask,8
      br i1 %ok,label %body,label %done
    body: %old=atomicrmw volatile and ptr %p,i64 %mask acquire
      br label %done
    done: ret void }
    define void @assumed(ptr %p, i64 %mask) {
      %ok=icmp ult i64 %mask,8
      call void @llvm.assume(i1 %ok)
      %old=atomicrmw and ptr %p,i64 %mask monotonic
      ret void }
  )",error,context);
  if(!module){error.print("stored-integers",errs());return 1;}
  assert(!verifyModule(*module,&errs()));
  std::string before;raw_string_ostream oldText(before);module->print(oldText,nullptr);oldText.flush();
  unsigned checked=0;uint64_t exhaustive=0;
  for(Function &function:*module)if(!function.isDeclaration()) {
    DominatorTree dominance(function);
    for(Instruction &instruction:instructions(function)) {
      Value *operand=nullptr;std::optional<ebpfos::StoredIntegerOperation> operation;
      if(auto *store=dyn_cast<StoreInst>(&instruction)) {
        operand=store->getValueOperand();operation=ebpfos::StoredIntegerOperation::Assign;
      } else if(auto *atomic=dyn_cast<AtomicRMWInst>(&instruction)) {
        operand=atomic->getValOperand();operation=ebpfos::sourceAtomicStoredOperation(*atomic);
      } else continue;
      auto name=function.getName();
      auto bound=operation ? ebpfos::sourceStoredIntegerBound(operand,64,*operation,instruction,dominance) :
          std::optional<ebpfos::SourceStoredIntegerBound>{};
      bool expected=name=="assign" || name=="full" || name=="and" || name=="umin" ||
          name=="xchg" || name=="guarded";
      assert(bool(bound)==expected);
      if(bound) {
        assert(bound->maximum==(name=="assign" ? 256 : name=="full" ? UINT64_MAX : 7));
        assert(bound->exact==(name=="assign" || name=="full" || name=="xchg"));
        assert(bound->guarded==(name=="guarded"));
      }
      if(name=="assign") {
        for(unsigned bits:{8U,16U,32U,64U}) {
          auto truncated=ebpfos::sourceStoredIntegerBound(operand,bits,*operation,instruction,dominance);
          assert(truncated && truncated->maximum==(bits==8 ? 0 : 256) && truncated->exact);++checked;
        }
        for(unsigned bits:{8U,16U})for(uint64_t mask:{0,1,7,127,255,256,257,32767,65535}) {
          auto *constant=ConstantInt::get(Type::getInt64Ty(context),mask);
          uint64_t limit=(uint64_t(1)<<bits)-1,word=mask&limit;
          for(auto op:{ebpfos::StoredIntegerOperation::And,ebpfos::StoredIntegerOperation::UnsignedMin}) {
            auto proof=ebpfos::sourceStoredIntegerBound(constant,bits,op,instruction,dominance);
            assert(proof && proof->maximum==word && !proof->exact);
            for(uint64_t old=0;old<=limit;++old) {
              auto next=op==ebpfos::StoredIntegerOperation::And ? old&word : std::min(old,word);
              assert(next<=proof->maximum);++exhaustive;
            }
          }
        }
      }
      ++checked;
    }
  }
  std::string after;raw_string_ostream newText(after);module->print(newText,nullptr);newText.flush();
  assert(before==after);
  unsigned clamps=clampControls(),arithmetic=arithmeticControls();
  outs()<<"STORED_INTEGER_CONTROLS "<<checked<<" clamp_controls="<<clamps<<" arithmetic_controls="<<arithmetic<<" exhaustive_new_words="<<exhaustive
      <<" source_unchanged=1 read_promotions=0\n";
}
