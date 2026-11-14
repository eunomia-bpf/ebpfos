// SPDX-License-Identifier: GPL-2.0-only
#include "frame_addresses.h"
#include "llvm/IR/Verifier.h"
#include <cstdio>
using namespace llvm;
int main() {
  unsigned checks = 0;
  auto expect = [&](bool ok) { ++checks; if (!ok) std::abort(); };
  for (auto intrinsic : {Intrinsic::returnaddress, Intrinsic::frameaddress})
    for (unsigned form = 0; form < 5; ++form) {
      LLVMContext context; Module module("compiled frame snapshot", context);
      module.setDataLayout(form == 3 ? "e-p:32:32" : "e-p:64:64");
      auto *pointer = PointerType::get(context, 0);
      auto *function = Function::Create(FunctionType::get(pointer, false),
          GlobalValue::ExternalLinkage, "snapshot", module);
      IRBuilder<> builder(BasicBlock::Create(context, "entry", function));
      auto *declaration = intrinsic == Intrinsic::frameaddress ?
          Intrinsic::getDeclaration(&module, intrinsic, {pointer}) :
          Intrinsic::getDeclaration(&module, intrinsic);
      auto *call = builder.CreateCall(declaration, builder.getInt32(form == 1 ? 1 : form == 4 ? 255 : 0));
      builder.CreateRet(call);
      function->setMemoryEffects(MemoryEffects::none());
      auto *caller = Function::Create(function->getFunctionType(),
          GlobalValue::ExternalLinkage, "caller", module);
      caller->setMemoryEffects(MemoryEffects::none());
      IRBuilder<> callerBuilder(BasicBlock::Create(context, "entry", caller));
      auto *site = callerBuilder.CreateCall(function);
      site->setMemoryEffects(MemoryEffects::none());
      callerBuilder.CreateRet(site);
      auto *outer = Function::Create(function->getFunctionType(),
          GlobalValue::ExternalLinkage, "outer", module);
      outer->setMemoryEffects(MemoryEffects::none());
      IRBuilder<> outerBuilder(BasicBlock::Create(context, "entry", outer));
      auto *outerSite = outerBuilder.CreateCall(caller);
      outerSite->setMemoryEffects(MemoryEffects::none());
      outerBuilder.CreateRet(outerSite);
      auto *table = module.getOrInsertNamedMetadata("ebpfos.koperation.bindings");
      if (form != 2) table->addOperand(MDNode::get(context, {
          MDString::get(context, intrinsic == Intrinsic::returnaddress ? "return_address0" : "frame_address0"),
          ConstantAsMetadata::get(builder.getInt32(123))}));
      expect(x86_effects::lowerFrameAddresses(module) == unsigned(form == 0));
      expect(function->getMemoryEffects() == (form == 0 ?
          MemoryEffects::unknown() : MemoryEffects::none()));
      expect(site->getMemoryEffects() == (form == 0 ?
          MemoryEffects::unknown() : MemoryEffects::none()));
      expect(caller->getMemoryEffects() == (form == 0 ?
          MemoryEffects::unknown() : MemoryEffects::none()));
      expect(outer->getMemoryEffects() == (form == 0 ?
          MemoryEffects::unknown() : MemoryEffects::none()));
      expect(outerSite->getMemoryEffects() == (form == 0 ?
          MemoryEffects::unknown() : MemoryEffects::none()));
      expect(!verifyModule(module, &errs()));
      unsigned operations = 0, conversions = 0;
      for (auto &block : *function) for (auto &instruction : block) {
        conversions += isa<IntToPtrInst>(instruction);
        if (auto *next = dyn_cast<CallBase>(&instruction)) {
          if (next->getMetadata("ebpfos.koperation.func")) {
            ++operations; expect(next->getType()->isIntegerTy(64));
            expect(next->arg_empty());
            expect(ebpfos::readOnlyKoperation(*next));
            expect(next->mayReadFromMemory() && next->mayWriteToMemory());
          }
        }
      }
      expect(operations == unsigned(form == 0));
      expect(conversions == unsigned(form == 0));
      expect(x86_effects::lowerFrameAddresses(module) == 0);
    }
  std::printf("FRAME_ADDRESS_CHECKS %u\n", checks);
}
