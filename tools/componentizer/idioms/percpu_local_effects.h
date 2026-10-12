// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "percpu_effects.h"
#include "../plan/asm_lifter.h"
#include "../plan/koperation_binding.h"
#include "../plan/koperation_emitter.h"

namespace x86_effects {
// Source GS updates are locally indivisible, but are not LOCK operations.
// Select storage exactly as for a GS read; a matching L1 descriptor performs
// the one unlocked memory instruction. An image without it stays unresolved.
inline bool lowerGsLocalArithmetic(CallBase &call) {
  using namespace llvm;
  auto *assembly = dyn_cast<InlineAsm>(call.getCalledOperand());
  if (!assembly || !isa<CallInst>(call) ||
      (!call.getType()->isVoidTy() && !call.getType()->isIntegerTy(8))) return false;
  SmallVector<asm_lifter::BoundOperand, 6> operands;
  Value *memory = nullptr, *amount = nullptr;
  unsigned argument = 0, bits = 0;
  bool sign = false, zero = false;
  for (auto constraint : assembly->ParseConstraints()) {
    if (constraint.isMultipleAlternative) return false;
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes[0] != "{memory}" && constraint.Codes[0] != "{flags}" &&
           constraint.Codes[0] != "{cc}" && constraint.Codes[0] != "{dirflag}" &&
           constraint.Codes[0] != "{fpsr}")) return false;
      continue;
    }
    asm_lifter::BoundOperand operand;
    if (constraint.Type == InlineAsm::isOutput && !constraint.isIndirect) {
      if (constraint.Codes.size() != 1 || sign || zero) return false;
      auto code = asm_lifter::canonicalFlagConstraint(constraint.Codes[0]);
      sign = code == "{@ccs}"; zero = code == "{@ccz}";
      if ((!sign && !zero) || !call.getType()->isIntegerTy(8)) return false;
      operand.text = "%r13b";
    } else {
      if (argument >= call.arg_size()) return false;
      Value *value = call.getArgOperand(argument);
      if (constraint.isIndirect && constraint.Codes.size() == 1 && constraint.Codes[0] == "m") {
        auto *type = call.getParamElementType(argument);
        if (!value->getType()->isPointerTy() || !type ||
            (!type->isIntegerTy(8) && !type->isIntegerTy(16) &&
             !type->isIntegerTy(32) && !type->isIntegerTy(64)) ||
            (bits && bits != type->getIntegerBitWidth())) return false;
        Value *current=value->stripPointerCasts();
        Value *previous=memory ? memory->stripPointerCasts():nullptr;
        auto *currentGep=dyn_cast<GetElementPtrInst>(current);
        auto *previousGep=dyn_cast_or_null<GetElementPtrInst>(previous);
        // The read and write constraints can contain duplicate pure address
        // calculations before CSE. Exact GEP operands/flags prove equality;
        // distinct loads, calls or merely aliasing objects do not.
        bool same=!previous || previous==current ||
            (currentGep && previousGep && currentGep->isIdenticalTo(previousGep));
        if (!same)return false;
        memory = value; bits = type->getIntegerBitWidth(); operand.text = "(%r11)";
      } else {
        bool immediate = constraint.Codes.size() == 1 &&
            (constraint.Codes[0] == "i" || constraint.Codes[0] == "e");
        auto registerCode = [&](StringRef code) { return code == "r" || (bits == 8 && code == "q"); };
        bool reg = constraint.Codes.size() == 1 && registerCode(constraint.Codes[0]);
        bool either = constraint.Codes.size() == 2 &&
            ((registerCode(constraint.Codes[0]) && (constraint.Codes[1] == "i" || constraint.Codes[1] == "e")) ||
             ((constraint.Codes[0] == "i" || constraint.Codes[0] == "e") && registerCode(constraint.Codes[1])));
        if (constraint.Type != InlineAsm::isInput || constraint.isIndirect || amount ||
            (!immediate && !reg && !either) || !value->getType()->isIntegerTy() ||
            (value->getType()->getIntegerBitWidth() < bits ||
             value->getType()->getIntegerBitWidth() > 64)) return false;
        amount = value;
        if (immediate || (either && isa<ConstantInt>(value))) {
          auto *integer = dyn_cast<ConstantInt>(value); if (!integer) return false;
          bool signed32=llvm::is_contained(constraint.Codes,std::string("e"));
          if (signed32 && !integer->getValue().isSignedIntN(32)) {
            if (!either)return false;
            operand.reg="R12";
            operand.text=asm_lifter::registerText(12,value->getType()->getIntegerBitWidth());
          } else
          operand.text = "$" + std::to_string(integer->getSExtValue());
        } else {
          operand.reg="R12";
          operand.text=asm_lifter::registerText(12,value->getType()->getIntegerBitWidth());
        }
      }
      ++argument;
    }
    operands.push_back(std::move(operand));
  }
  if (!memory || argument != call.arg_size() ||
      (amount && amount->getType()->getIntegerBitWidth() < bits) ||
      (call.getType()->isVoidTy() != (!sign && !zero))) return false;
  std::vector<asm_lifter::BoundOperand> bound(operands.begin(), operands.end());
  std::string expanded;
  if (!asm_lifter::expand(assembly->getAsmString(), bound, expanded, true)) return false;
  SmallVector<MCInst, 2> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> info;
  if (!asm_lifter::parse(expanded, instructions, registers, info) || instructions.size() != 1) return false;
  auto &instruction = instructions.front();
  StringRef name = info->getName(instruction.getOpcode());
  std::string width = std::to_string(bits);
  bool inc = name == "INC" + width + "m", dec = name == "DEC" + width + "m";
  bool add = name == "ADD" + width + "mr" || name == "ADD" + width + "mi8" ||
      name == "ADD" + width + (bits == 64 ? "mi32" : "mi");
  bool sub = name == "SUB" + width + "mr" || name == "SUB" + width + "mi8" ||
      name == "SUB" + width + (bits == 64 ? "mi32" : "mi");
  auto logical = [&](StringRef opcode) {
    return name == opcode.str() + width + "mr" || name == opcode.str() + width + "mi8" ||
        name == opcode.str() + width + (bits == 64 ? "mi32" : "mi");
  };
  bool bitAnd = logical("AND"), bitOr = logical("OR"), bitXor = logical("XOR");
  bool binary = add || sub || bitAnd || bitOr || bitXor;
  if (instruction.getFlags() || !(inc || dec || binary) ||
      (amount && !binary) ||
      instruction.getNumOperands() != (binary ? 6u : 5u)) return false;
  auto reg = [&](unsigned index, StringRef expected) {
    const auto &part = instruction.getOperand(index);
    return part.isReg() && part.getReg() && StringRef(registers->getName(part.getReg())) == expected;
  };
  if (!reg(0,"R11") || !instruction.getOperand(1).isImm() || instruction.getOperand(1).getImm()!=1 ||
      !instruction.getOperand(2).isReg() || instruction.getOperand(2).getReg() ||
      !instruction.getOperand(3).isImm() || instruction.getOperand(3).getImm() || !reg(4,"GS")) return false;
  if (!amount && binary) {
    const auto &encoded=instruction.getOperand(5);
    if (!encoded.isImm() || (bits==64 && !isInt<32>(encoded.getImm())))return false;
    amount=ConstantInt::get(Type::getIntNTy(call.getContext(),bits),encoded.getImm());
  }
  if (amount) {
    const auto &encoded = instruction.getOperand(5);
    if (encoded.isReg()) { if (!reg(5,bits==8 ? "R12B" : bits==16 ? "R12W" : bits==32 ? "R12D" : "R12")) return false; }
    else if (!encoded.isImm() || !isa<ConstantInt>(amount) ||
        APInt(bits,encoded.getImm()) != cast<ConstantInt>(amount)->getValue().sextOrTrunc(bits)) return false;
  }
  // The descriptor emits the same unlocked GS instruction, including an
  // unaligned source address. Its ordinary proof accesses retain the actual
  // verifier alignment checks; this is never lowered to a BPF atomic RMW.
  IRBuilder<> builder(&call); builder.SetCurrentDebugLocation(call.getDebugLoc());
  auto *result=cpuNativeArithmetic(cast<CallInst>(call),memory,bits,
      amount ? amount : builder.getIntN(bits,1),inc ? "inc" : dec ? "dec" : add ? "add" :
      sub ? "sub" : bitAnd ? "and" : bitOr ? "or" : "xor",
      zero ? 1 : sign ? 2 : 0);
  if (!result)return false;
  if (sign || zero) {
    IRBuilder<> returned(&call);
    returned.SetCurrentDebugLocation(call.getDebugLoc());
    call.replaceAllUsesWith(returned.CreateTrunc(result,returned.getInt8Ty()));
  }
  call.eraseFromParent(); return true;
}
inline unsigned lowerGsLocalArithmetic(Module &module) {
  SmallVector<CallBase *,32> calls;
  for(auto &function:module)for(auto &block:function)for(auto &instruction:block)
    if(auto *call=dyn_cast<CallBase>(&instruction))if(isa<InlineAsm>(call->getCalledOperand()))calls.push_back(call);
  unsigned changed=0;
  for(auto *call:calls)if(lowerGsLocalArithmetic(*call))++changed;
  errs()<<"U_GS_LOCAL_ARITHMETIC sites="<<changed<<'\n'; return changed;
}
} // namespace x86_effects
