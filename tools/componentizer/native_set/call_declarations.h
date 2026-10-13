// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"
#include "../btf_image.h"
#include "../plan/asm_inline_constraints.h"
#include "../plan/asm_object_assembler.h"
#include "../plan/asm_register_results.h"
#include "llvm/IR/InstIterator.h"

namespace ebpfos::native_set {
// Inline assembly does not keep a C declaration alive in LLVM IR. Restore
// only the missing void(void) declaration of a registered original function
// from its actual image prototype. Leave all machine instructions, register
// outputs, DF, memory effects and stack proofs to the existing CALL machinery.
inline unsigned materializeNativeVoidCallDeclarations(llvm::Module &module,
    const List &list,const BTF &image) {
 using namespace llvm;
 using namespace asm_lifter;
 SmallVector<CallInst *,16> calls;
 for (Function &caller:module) for (Instruction &instruction:instructions(caller))
  if (auto *call=dyn_cast<CallInst>(&instruction);call && call->isInlineAsm())calls.push_back(call);
 std::set<std::string> targets;
 for (auto *call:calls) {
  auto *assembly=cast<InlineAsm>(call->getCalledOperand());
  if (assembly->getDialect()!=InlineAsm::AD_ATT || assembly->canThrow() ||
      call->getNumOperandBundles())continue;
  InlineBindings binding;
  if (!binding.bind(*call,*assembly) || binding.abi.inputs!=std::vector<std::string>({"RSP"}) ||
      binding.abi.outputs!=std::vector<std::string>({"RSP"}) ||
      binding.arguments.size()!=1 || !call->getType()->isIntegerTy(64) ||
      !binding.arguments[0]->getType()->isIntegerTy(64) ||
      !isStackRegisterIntrinsic(binding.arguments[0],Intrinsic::read_register))continue;
  std::string expanded;
  if (!expand(assembly->getAsmString(),binding.operands,expanded,true))continue;
  auto object=assembleTemplate(".text\n.type __native_declaration_frame,@function\n__native_declaration_frame:\n"+
      expanded+"\nretq\n.size __native_declaration_frame,.-__native_declaration_frame\n");
  if (!object) {consumeError(object.takeError());continue;}
  for (auto symbol:object->getBinary()->symbols()) {
   auto name=symbol.getName();
   if (!name) {consumeError(name.takeError());continue;}
   if (*name!="__native_declaration_frame")continue;
   ObjectDecoder decoder;auto decoded=decodeObjectFunction(*object->getBinary(),symbol,decoder);
   if (!decoded) {consumeError(decoded.takeError());break;}
   for (const auto &instruction:*decoded)
    if (decoder.opcodes->getName(instruction.inst.getOpcode())=="CALL64pcrel32" &&
        !instruction.branch && !instruction.externalFunction.empty())targets.insert(instruction.externalFunction);
   break;
  }
 }
 unsigned count=0;
 for (const auto &name:targets) {
  // A conflicting existing ABI is not repaired by replacing its declaration.
  if (module.getFunction(name))continue;
  auto mapping=list.sources.find(name);
  if (mapping==list.sources.end() || mapping->second!=name || !list.entries.count(name))continue;
  auto ids=image.find(BTF_KIND_FUNC,name);
  if (ids.size()!=1)continue;
  auto *function=image.type(ids.front());auto *prototype=image.type(function->type);
  if (!prototype || !btf_is_func_proto(prototype) || prototype->type || btf_vlen(prototype))continue;
  Function::Create(FunctionType::get(Type::getVoidTy(module.getContext()),false),
      GlobalValue::ExternalLinkage,name,module);
  ++count;
 }
 return count;
}
} // namespace ebpfos::native_set
