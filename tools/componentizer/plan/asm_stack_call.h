// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_lifter.h"
#include "../native_set/call_witness.h"
namespace asm_lifter {
// Bind a CALL's SP identity, without interpreting a template's spelling.
// The whole-module MC pass supplies its independently decoded callee ABI.
static bool stackCallTarget(CallInst *call, std::string &target) {
  auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand());
  if (!assembly || !assembly->hasSideEffects() ||
      !call->getType()->isIntegerTy(64) || call->arg_size() != 1 ||
      !call->getArgOperand(0)->getType()->isIntegerTy(64)) return false;
  auto constraints = assembly->ParseConstraints();
  if (constraints.size() < 3) return false;
  for (unsigned i = 0; i < constraints.size(); ++i) {
    const auto &constraint = constraints[i];
    if (constraint.isIndirect || constraint.isMultipleAlternative ||
        constraint.isEarlyClobber || constraint.isCommutative ||
        constraint.Codes.size() != 1) return false;
    StringRef code = constraint.Codes.front();
    if (i < 2) {
      if (constraint.Type != (i ? InlineAsm::isInput : InlineAsm::isOutput) ||
          (code != "{rsp}" && code != "{sp}" && !(i && code == "0"))) return false;
    } else if (constraint.Type != InlineAsm::isClobber ||
               (code != "{flags}" && code != "{cc}" && code != "{memory}" &&
                code != "{dirflag}" && code != "{fpsr}")) return false;
  }
  if (!llvm::any_of(constraints, [](const auto &constraint) {
        return constraint.Type == InlineAsm::isClobber &&
            (constraint.Codes.front() == "{flags}" || constraint.Codes.front() == "{cc}");
      })) return false;
  std::vector<BoundOperand> operands(2);
  for (auto &operand : operands) operand.text = "%rsp";
  std::string expanded;
  if (!StringRef(assembly->getAsmString()).contains('$'))
    expanded = assembly->getAsmString();
  else if (!expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  // MC expression storage dies with parse's MCContext. Copy symbol names in
  // its observer, never dereference a returned MCInst's expression later.
  auto inspect = [&](const MCInst &inst, const MCInstrInfo &info,
                     const MCRegisterInfo &, MCContext &,
                     const MCSubtargetInfo &, const Target &) {
    if (info.getName(inst.getOpcode()) != "CALL64pcrel32" || inst.getFlags() ||
        inst.getNumOperands() != 1 || !inst.getOperand(0).isExpr()) return;
    auto *symbol = dyn_cast<MCSymbolRefExpr>(inst.getOperand(0).getExpr());
    if (symbol && symbol->getKind() == MCSymbolRefExpr::VK_None)
      target = symbol->getSymbol().getName().str();
  };
  return parse(expanded, instructions, registers, opcodes, inspect, true) &&
         instructions.size() == 1 && !target.empty();
}

static bool nullaryVoidCallee(Function *callee) {
  return callee && callee->getReturnType()->isVoidTy() &&
      !callee->arg_size() && !callee->isVarArg() && !callee->getAddressSpace() &&
      callee->getCallingConv() == CallingConv::C &&
      !callee->hasFnAttribute(Attribute::Naked) &&
      !callee->hasFnAttribute(Attribute::NoReturn) && !callee->isIntrinsic();
}

static bool liftStackCall(CallInst *call) {
  MDNode *record = call->getMetadata("ebpfos.asm.source-call");
  if (!record || record->getNumOperands() != 2) return false;
  auto *wrapper = dyn_cast<MDString>(record->getOperand(0));
  auto *reference = dyn_cast<ValueAsMetadata>(record->getOperand(1));
  auto *callee = reference ? dyn_cast<Function>(reference->getValue()) : nullptr;
  std::string target;
  if (!wrapper || !nullaryVoidCallee(callee) ||
      !stackCallTarget(call, target) || wrapper->getString() != target ||
      callee->getName() != target) return false;
  auto stackRegister = [](CallInst *operation, Intrinsic::ID kind) {
    if (!operation || operation->getIntrinsicID() != kind || operation->arg_empty()) return false;
    auto *value = dyn_cast<MetadataAsValue>(operation->getArgOperand(0));
    auto *node = value ? dyn_cast<MDNode>(value->getMetadata()) : nullptr;
    auto *name = node && node->getNumOperands() == 1 ?
        dyn_cast<MDString>(node->getOperand(0)) : nullptr;
    return name && name->getString() == "rsp";
  };
  auto *read = dyn_cast<CallInst>(call->getArgOperand(0));
  auto *write = dyn_cast_or_null<CallInst>(call->getNextNonDebugInstruction());
  bool closed = stackRegister(read, Intrinsic::read_register) && read->hasOneUse() &&
      read->getNextNonDebugInstruction() == call && call->hasOneUse() &&
      stackRegister(write, Intrinsic::write_register) && write->arg_size() == 2 &&
      write->getArgOperand(1) == call;
  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  auto *replacement=builder.CreateCall(callee); // Preserve scheduling and other effects.
  // NativeSet has already validated this declaration against the image's
  // nullary C prototype. Preserve that import on the newly materialized CALL.
  if(callee->isDeclaration() && callee->getSection()==".ksyms")
    if(auto *record=callee->getMetadata("ebpfos.native.entry"))
      if(ebpfos::native_set::nativeCallKey(record))
        ebpfos::native_set::markNativeCall(*replacement,record);
  // The decoded frame is one ordinary returning CALL, with RSP input/output
  // identity. Keep this existing fact through a later CFG merge and inlining.
  replacement->addFnAttr(Attribute::get(call->getContext(),"ebpfos.asm.stack-identity"));
  errs() << "P_ASM_CALL\t" << call->getFunction()->getName() << '\t' << target
         << '\t' << callee->getName() << '\t' << (closed ? "sp_identity" : "live_sp") << '\n';
  if (closed) write->eraseFromParent();
  call->replaceAllUsesWith(call->getArgOperand(0));
  call->eraseFromParent();
  if (closed) read->eraseFromParent();
  return true;
}
} // namespace asm_lifter
