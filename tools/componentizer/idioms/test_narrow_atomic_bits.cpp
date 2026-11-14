// SPDX-License-Identifier: GPL-2.0-only
#include "narrow_atomic_bits.h"
#include "../plan/koperation_result.h"
#include "llvm/IR/Verifier.h"
#include <cstdio>
#include <cstdlib>
using namespace llvm;
int main() {
  unsigned cases = 0;
  for (unsigned bits : {8U,16U})
    for (auto operation : {AtomicRMWInst::And, AtomicRMWInst::Or, AtomicRMWInst::Xor})
      for (unsigned form = 0; form < 9; ++form) {
        LLVMContext context; Module module("narrow atomics",context);
        module.setDataLayout("e-p:64:64-p1:64:64-i64:64-n8:16:32:64-S128");
        auto *word = IntegerType::get(context, form == 6 ? 32 : bits);
        auto *pointer = PointerType::get(context,form == 4 ? 1 : 0);
        auto *fn = Function::Create(FunctionType::get(word,{pointer,word},false),
            GlobalValue::ExternalLinkage,"effect",module);
        IRBuilder<> builder(BasicBlock::Create(context,"entry",fn));
        StringRef name = operation == AtomicRMWInst::And ? "and" :
            operation == AtomicRMWInst::Or ? "or" : "xor";
        auto *table=module.getOrInsertNamedMetadata("ebpfos.koperation.bindings");
        if (form != 5) table->addOperand(MDNode::get(context,{
            MDString::get(context,"locked_"+name.str()+std::to_string(bits)),
            ConstantAsMetadata::get(builder.getInt32(501))}));
        auto *atomic=builder.CreateAtomicRMW(form == 7 ? AtomicRMWInst::Add : operation,
            fn->getArg(0),fn->getArg(1),Align(bits/8),form == 2 ?
            AtomicOrdering::Monotonic : AtomicOrdering::SequentiallyConsistent,
            form == 3 ? SyncScope::SingleThread : SyncScope::System);
        atomic->setVolatile(form == 8);
        builder.CreateRet(form == 1 ? static_cast<Value *>(atomic) : builder.getIntN(word->getBitWidth(),0));
        bool valid = form == 0 || form == 8;
        if (x86_effects::lowerNarrowAtomicBits(module) != unsigned(valid) || verifyModule(module,&errs())) return 1;
        unsigned calls=0,atomics=0;
        for (auto &block:*fn) for (auto &instruction:block) {
          atomics+=isa<AtomicRMWInst>(instruction);
          if (auto *call=dyn_cast<CallInst>(&instruction)) {
            if (ebpfos::koperationFunction(*call)!=501) return 2;
            auto access=ebpfos::koperationMemoryAccess(*call,call->getArgOperandUse(0));
            if (!access || !access->writes || access->bytes!=bits/8 ||
                call->getArgOperand(0)!=fn->getArg(0) ||
                !call->getArgOperand(1)->getType()->isIntegerTy(32)) return 3;
            ++calls;
          }
        }
        if (calls != unsigned(valid) || atomics != unsigned(!valid) || x86_effects::lowerNarrowAtomicBits(module)) return 4;
        ++cases;
      }
  std::printf("NARROW_ATOMIC_BITS cases=%u valid=12 refused=42\n",cases);
}
