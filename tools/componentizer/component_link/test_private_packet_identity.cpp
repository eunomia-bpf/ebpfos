// SPDX-License-Identifier: GPL-2.0-only
#include "private_packet_identity.h"
#include <llvm/AsmParser/Parser.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Support/SourceMgr.h>
#include <cassert>
#include <iostream>

int main() {
  using namespace llvm;
  LLVMContext context;SMDiagnostic error;
  auto module=parseAssemblyString(R"(
define ptr @root(ptr %external) {
  %packet=alloca [2 x i64], align 8
  %other=alloca i64, align 8
  %a=call ptr asm sideeffect "", "=r,0"(ptr %packet)
  %field=getelementptr [2 x i64], ptr %a, i64 0, i64 1
  %b=call ptr asm sideeffect "", "=r,0"(ptr %field)
  %c=call ptr asm sideeffect "", "=r,0"(ptr %b)
  %foreign=call ptr asm sideeffect "", "=r,0"(ptr %external)
  %separate=call ptr asm sideeffect "", "=r,0"(ptr %other)
  %clobber=call ptr asm sideeffect "", "=r,0,~{memory}"(ptr %packet)
  %code=call ptr asm sideeffect "nop", "=r,0"(ptr %packet)
  %untied=call ptr asm sideeffect "", "=r,r"(ptr %packet)
  %align=call ptr asm sideeffect alignstack "", "=r,0"(ptr %packet)
  %scalar=call i64 asm sideeffect "", "=r,0"(i64 1)
  ret ptr %c
}
)",error,context);
  assert(module && !verifyModule(*module,&errs()));
  auto &function=*module->getFunction("root");
  auto &packet=cast<AllocaInst>(function.getEntryBlock().front());
  assert(component_link::foldPrivatePacketIdentities(function,packet)==3);
  assert(component_link::foldPrivatePacketIdentities(function,packet)==0);
  unsigned assembly=0;
  for(auto &instruction:instructions(function))
    if(auto *call=dyn_cast<CallInst>(&instruction))assembly+=call->isInlineAsm();
  assert(assembly==7 && !verifyModule(*module,&errs()));
  auto *result=cast<ReturnInst>(function.getEntryBlock().getTerminator())->getReturnValue();
  assert(isa<GetElementPtrInst>(result) && getUnderlyingObject(result)==&packet);
  std::cout<<"3 private identities folded;7 assembly controls preserved;LLVM verified\n";
}
