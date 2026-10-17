// SPDX-License-Identifier: GPL-2.0-only
#include "source_stored_integer_bounds.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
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
  outs()<<"STORED_INTEGER_CONTROLS "<<checked<<" exhaustive_new_words="<<exhaustive
      <<" source_unchanged=1 read_promotions=0\n";
}
