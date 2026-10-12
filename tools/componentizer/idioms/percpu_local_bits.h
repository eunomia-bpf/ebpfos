// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "percpu_effects.h"
#include "../plan/asm_lifter.h"
#include "../plan/koperation_binding.h"
#include "../plan/koperation_emitter.h"
#include "narrow_atomic_bits.h"

namespace x86_effects {
// A bitwise memory update is one unlocked instruction. A load/store pair permits
// a local interrupt between the accesses; LOCK adds remote ordering. Neither
// is the source operation. Locked XOR descriptors return SF from that same
// instruction; other flag outputs require their own descriptor contract.
inline bool lowerLocalBits(llvm::CallBase &call) {
  using namespace llvm;
  auto *assembly = dyn_cast<InlineAsm>(call.getCalledOperand());
  if (!assembly || !isa<CallInst>(call) || (!call.getType()->isVoidTy() && !call.getType()->isIntegerTy(8)) ||
      call.getNumOperandBundles() || assembly->canThrow() ||
      assembly->getDialect() != InlineAsm::AD_ATT) return false;
  std::vector<asm_lifter::BoundOperand> operands;
  Value *memory = nullptr, *mask = nullptr;
  unsigned argument = 0, bits = 0, memoryUses = 0;
  bool output = false, signOutput = false, invertSign = false;
  for (auto constraint : assembly->ParseConstraints()) {
    if (constraint.isMultipleAlternative) return false;
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes[0] != "{memory}" && constraint.Codes[0] != "{flags}" &&
           constraint.Codes[0] != "{cc}" && constraint.Codes[0] != "{dirflag}" &&
           constraint.Codes[0] != "{fpsr}")) return false;
      continue;
    }
    if (constraint.Type == InlineAsm::isOutput && !constraint.isIndirect) {
      if (signOutput || !call.getType()->isIntegerTy(8) || constraint.Codes.size()!=1 ||
          (constraint.Codes[0]!="{@ccs}" && constraint.Codes[0]!="{@ccns}")) return false;
      signOutput=true;invertSign=constraint.Codes[0]=="{@ccns}";
      operands.emplace_back();continue;
    }
    if (argument == call.arg_size()) return false;
    auto *value = call.getArgOperand(argument);
    asm_lifter::BoundOperand bound;
    if (constraint.isIndirect && constraint.Codes.size() == 1 && constraint.Codes[0] == "m") {
      auto *type = call.getParamElementType(argument);
      if (!value->getType()->isPointerTy() || !type || !type->isIntegerTy() ||
          (type->getIntegerBitWidth() != 8 && type->getIntegerBitWidth() != 16 &&
           type->getIntegerBitWidth() != 32 && type->getIntegerBitWidth() != 64) ||
          (memory && memory->stripPointerCasts() != value->stripPointerCasts()) ||
          (bits && bits != type->getIntegerBitWidth())) return false;
      if (constraint.Type == InlineAsm::isOutput) {
        if (output) return false;
        output = true;
      } else if (constraint.Type != InlineAsm::isInput) return false;
      memory = value; bits = type->getIntegerBitWidth(); ++memoryUses;
      bound.text = "(%r11)";
    } else {
      if (constraint.Type != InlineAsm::isInput || constraint.isIndirect || mask ||
          !value->getType()->isIntegerTy()) return false;
      bool immediate = constraint.Codes.size() == 1 && constraint.Codes[0] == "i";
      bool reg = constraint.Codes.size() == 1 &&
          (constraint.Codes[0] == "r" || constraint.Codes[0] == "q");
      bool either = constraint.Codes.size() == 2 &&
          ((constraint.Codes[0] == "r" && (constraint.Codes[1] == "i" || constraint.Codes[1] == "e")) ||
           (constraint.Codes[0] == "q" && constraint.Codes[1] == "i") ||
           (constraint.Codes[0] == "i" && constraint.Codes[1] == "q"));
      if (!immediate && !reg && !either) return false;
      mask = value;
      if (immediate || (either && isa<ConstantInt>(value))) {
        auto *integer = dyn_cast<ConstantInt>(value);
        if (!integer || integer->getBitWidth() > 64) return false;
        bound.text = "$" + std::to_string(integer->getSExtValue());
      } else {
        unsigned width = value->getType()->getIntegerBitWidth();
        if (width != 8 && width != 16 && width != 32 && width != 64) return false;
        bound.reg="R12";
        bound.text = asm_lifter::registerText(12, width);
      }
    }
    ++argument; operands.push_back(std::move(bound));
  }
  if (!output || memoryUses != 2 || argument != call.arg_size() ||
      signOutput != call.getType()->isIntegerTy(8)) return false;
  std::string expanded;
  if (!asm_lifter::expand(assembly->getAsmString(), operands, expanded, true)) return false;
  SmallVector<MCInst, 2> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> info;
  if (!asm_lifter::parse(expanded, instructions, registers, info, {}, false, true) || instructions.size() != 1) return false;
  auto &instruction = instructions.front();
  StringRef opcode = info->getName(instruction.getOpcode());
  StringRef operation = opcode.starts_with("AND") ? "and" : opcode.starts_with("OR") ? "or" :
      opcode.starts_with("XOR") ? "xor" : "";
  std::string stem = operation.upper() + std::to_string(bits);
  bool locked = instruction.getFlags() == 0x10;
  // XOR uses the same exact-width remote-atomic memory contract. The
  // unlocked family has no XOR descriptor; retain that separate obligation.
  if (operation == "xor" && !locked) return false;
  if (!mask && operation != "xor") return false;
  if (signOutput && (operation != "xor" || !locked)) return false;
  if (!locked && getKnownAlignment(memory,call.getModule()->getDataLayout(),&call).value()<bits/8) return false;
  if (operation.empty() || (instruction.getFlags() && !locked) ||
      (locked && bits > 16) || instruction.getNumOperands() != 6 ||
      (opcode != stem + "mr" && opcode != stem + "mi" && opcode != stem + "mi8" && opcode != stem + "mi32")) return false;
  auto reg = [&](unsigned i, StringRef name) {
    auto &part = instruction.getOperand(i);
    return part.isReg() && part.getReg() && StringRef(registers->getName(part.getReg())) == name;
  };
  if (memory->getType()->getPointerAddressSpace() || !reg(0, "R11") || !instruction.getOperand(1).isImm() || instruction.getOperand(1).getImm() != 1 ||
      !instruction.getOperand(2).isReg() || instruction.getOperand(2).getReg() ||
      !instruction.getOperand(3).isImm() || instruction.getOperand(3).getImm() ||
      !instruction.getOperand(4).isReg()) return false;
  bool gs = instruction.getOperand(4).getReg();
  if (gs && !reg(4, "GS")) return false;
  // This family takes an ordinary exact-width destination. CPU selection
  // plus a second instruction would change the source's indivisible effect.
  if (locked && gs) return false;
  auto &encoded = instruction.getOperand(5);
  if (encoded.isReg()) {
    StringRef name = bits == 8 ? "R12B" : bits == 16 ? "R12W" : bits == 32 ? "R12D" : "R12";
    if (!mask || !reg(5, name)) return false;
    if (mask->getType()->getIntegerBitWidth()<bits) return false;
  } else if (!encoded.isImm() || (mask && (!isa<ConstantInt>(mask) ||
      APInt(bits, encoded.getImm()) != cast<ConstantInt>(mask)->getValue().sextOrTrunc(bits)))) return false;
  // MC validates the low register slice or narrow immediate modifier;
  // Linux passes i32 masks to ORB. Only those decoded bits participate.
  unsigned id = koperation_data::descriptorId(*call.getModule(),
      (locked ? "locked_" : "local_") + operation.str() + std::to_string(bits));
  if (!id) return false;
  IRBuilder<> builder(&call); builder.SetCurrentDebugLocation(call.getDebugLoc());
  auto *selected = gs ? cpuStorageAddress(builder, memory, bits, CpuAccess::LocalRmw) : memory;
  if (!selected) return false;
  // Narrow masks use the scalar u32 ABI; the checked store span retains the
  // original byte/halfword width, including neighboring fields.
  Value *narrow = mask ? builder.CreateZExtOrTrunc(mask, builder.getIntNTy(bits)) :
      builder.getIntN(bits,encoded.getImm());
  Value *input = bits < 32 ? builder.CreateZExt(narrow, builder.getInt32Ty()) : narrow;
  // The descriptor returns i32 even for byte/halfword updates. Describe the
  // decoded memory width, not that return width, for source access checks.
  Value *result=koperation_data::emitKoperation(builder, id, id, {selected, input}, 32, true, bits / 8, true);
  if (signOutput) {
    Value *sign=builder.CreateTrunc(result,builder.getInt1Ty());
    if (invertSign) sign=builder.CreateNot(sign);
    call.replaceAllUsesWith(builder.CreateZExt(sign,call.getType()));
  }
  call.eraseFromParent(); return true;
}
inline unsigned lowerLocalBits(llvm::Module &module) {
  llvm::SmallVector<llvm::CallBase *, 32> calls;
  for (auto &function : module) for (auto &block : function) for (auto &instruction : block)
    if (auto *call = llvm::dyn_cast<llvm::CallBase>(&instruction))
      if (llvm::isa<llvm::InlineAsm>(call->getCalledOperand())) calls.push_back(call);
  unsigned changed = lowerNarrowAtomicBits(module);
  for (auto *call : calls) changed += lowerLocalBits(*call);
  llvm::errs() << "U_LOCAL_BITS sites=" << changed << '\n'; return changed;
}
}
