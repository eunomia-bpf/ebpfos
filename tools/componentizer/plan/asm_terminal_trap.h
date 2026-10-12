// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "koperation_emitter.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"

namespace asm_lifter {
// These records can change trap dispatch or supply a returning continuation.
// Their binding is a separate rule; a no-return annotation cannot replace it.
inline bool terminalTrapObject(const object::ObjectFile &object) {
  for (auto section:object.sections()) {
    StringRef name=cantFail(section.getName());
    if (section.getSize() && (name=="__bug_table" || name=="__ex_table" ||
        name==".altinstructions" || name=="__jump_table")) return false;
  }
  return true;
}
template<typename Instruction>
inline bool exactTerminalTrap(const Instruction &item) {
  return item.size==2 && !item.inst.getFlags() && !item.inst.getNumOperands() &&
      !item.recovery && !item.branch && !item.hasRelocation;
}
inline void emitTerminalTrap(IRBuilder<> &builder,unsigned descriptor) {
  auto *call=cast<CallInst>(koperation_data::emitKoperation(builder,descriptor,
      descriptor,{},64,true));
  call->addFnAttr(Attribute::NoReturn);
  // Hardware exceptions are real control-flow dependencies. Carry them to
  // the object so WK's existing compiled-dependency join cannot close a body
  // merely because the instruction itself admits. Neither entry is a native
  // implementation of this opcode, nor is its availability asserted here.
  Module &module=*call->getModule();
  auto *text=ConstantDataArray::getString(module.getContext(),
      "asm_exc_invalid_op\nexc_invalid_op\n");
  for (auto &global:module.globals())
    if (global.isConstant() && global.hasInitializer() &&
        global.getInitializer()==text && global.getSection()==".ebpfos.exceptions") {
      appendToCompilerUsed(module,{&global});return;
    }
  auto *entries=new GlobalVariable(module,text->getType(),true,
      GlobalValue::PrivateLinkage,text,"__ebpfos_ud2_entries");
  entries->setSection(".ebpfos.exceptions");
  appendToCompilerUsed(module,{entries});
}
} // namespace asm_lifter
