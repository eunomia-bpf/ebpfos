// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "koperation_emitter.h"
#include "../component_link/compiler_rcu_scopes.h"
#include "llvm/Object/ObjectFile.h"

namespace asm_lifter {
using namespace llvm;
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
inline void retainHardwareEntries(CallInst &call,ArrayRef<StringRef> entries) {
  // Hardware exceptions are real control-flow dependencies. Carry them to
  // the object so WK's existing compiled-dependency join cannot close a body
  // merely because the instruction itself admits. Neither entry is a native
  // implementation of this opcode, nor is its availability asserted here.
  // Keep the object record with the actual operation. Module retention roots
  // are not copied by per-function extraction, and a metadata-only global can
  // disappear in GlobalDCE. MC emits this non-executable section only when
  // it emits the surviving trap; extraction/inlining cannot separate them.
  auto *operation=cast<InlineAsm>(call.getCalledOperand());
  std::string body=operation->getAsmString()+
      "\n.pushsection .ebpfos.exceptions,\"a\",@progbits\n.asciz \"";
  for (StringRef entry:entries) body+=entry.str()+"\\n";
  body+="\"\n.popsection\n";
  call.setCalledOperand(InlineAsm::get(operation->getFunctionType(),body,
      operation->getConstraintString(),operation->hasSideEffects(),
      operation->isAlignStack(),operation->getDialect(),operation->canThrow()));
}
inline void emitTerminalTrap(IRBuilder<> &builder,unsigned descriptor) {
  component_link::closeCompilerRcuBeforeTerminal(builder);
  Value *result=koperation_data::emitKoperation(builder,descriptor,
      descriptor,{},64,true);
  auto *call=ebpfos::koperationOperation(result);
  call->addFnAttr(Attribute::NoReturn);
  retainHardwareEntries(*call,{"asm_exc_invalid_op","exc_invalid_op"});
}
} // namespace asm_lifter
