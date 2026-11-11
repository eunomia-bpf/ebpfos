// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_barrier.h"
#include "asm_lifter.h"
#include <algorithm>

namespace asm_lifter {
static bool stringStoreStackRegister(CallInst *call, Intrinsic::ID kind) {
  if (!call || call->getIntrinsicID() != kind || call->arg_empty()) return false;
  auto *value = dyn_cast<MetadataAsValue>(call->getArgOperand(0));
  auto *node = value ? dyn_cast<MDNode>(value->getMetadata()) : nullptr;
  auto *name = node && node->getNumOperands() == 1 ?
      dyn_cast<MDString>(node->getOperand(0)) : nullptr;
  return name && name->getString() == "rsp";
}

// Native C entry has DF clear. REP STOS writes AX's low word, decrements CX
// to zero and advances DI; it does not change SP or the condition flags.
// The constraint-bound SP value is passed through, never read from BPF's SP.
static bool liftStringStore(CallBase *call, InlineAsm *assembly,
                            std::string *liftedOpcode = nullptr) {
  if (!isa<CallInst>(call) || !assembly->hasSideEffects()) return false;
  auto *result = dyn_cast<StructType>(call->getType());
  if (!result || result->getNumElements() < 2 ||
      result->getNumElements() > 3) return false;
  SmallVector<std::string> outputs;
  std::map<std::string, Value *> inputs;
  std::vector<BoundOperand> operands;
  unsigned argument = 0;
  bool memory = false;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.isIndirect || constraint.isMultipleAlternative ||
        constraint.Codes.size() != 1) return false;
    StringRef code = constraint.Codes.front();
    if (constraint.Type == InlineAsm::isClobber) {
      if (!ebpfos::asmPseudoClobber(code)) return false;
      memory |= code == "{memory}";
      continue;
    }
    std::string reg;
    if (code == "{cx}" || code == "{rcx}") reg = "rcx";
    else if (code == "{di}" || code == "{rdi}") reg = "rdi";
    else if (code == "{rsp}" || code == "{sp}") reg = "rsp";
    else if (code == "{ax}" || code == "{rax}") reg = "rax";
    else {
      unsigned tied;
      if (constraint.Type != InlineAsm::isInput || code.getAsInteger(10, tied) ||
          tied >= outputs.size()) return false;
      reg = outputs[tied];
    }
    Value *value = nullptr;
    if (constraint.Type == InlineAsm::isOutput) {
      if (reg == "rax" || outputs.size() >= result->getNumElements() ||
          llvm::is_contained(outputs, reg)) return false;
      Type *type = result->getElementType(outputs.size());
      if (reg == "rdi" ? !type->isPointerTy() || type->getPointerAddressSpace() :
                         !type->isIntegerTy(64))
        return false;
      outputs.push_back(reg);
    } else if (constraint.Type == InlineAsm::isInput) {
      if (argument >= call->arg_size() || inputs.count(reg)) return false;
      value = call->getArgOperand(argument++);
      Type *type = value->getType();
      if (reg == "rdi" ? !type->isPointerTy() || type->getPointerAddressSpace() :
          reg == "rax" ? !type->isIntegerTy(8) && !type->isIntegerTy(16) &&
                         !type->isIntegerTy(32) && !type->isIntegerTy(64) :
                         !type->isIntegerTy(64)) return false;
      inputs[reg] = value;
    } else return false;
    std::string text = "%" + reg;
    if (reg == "rax" && value && !value->getType()->isIntegerTy(64))
      text = value->getType()->isIntegerTy(32) ? "%eax" :
             value->getType()->isIntegerTy(16) ? "%ax" : "%al";
    operands.push_back({text, "", value});
  }
  if (!memory || argument != call->arg_size() ||
      outputs.size() != result->getNumElements() ||
      !llvm::is_contained(outputs, std::string("rcx")) ||
      !llvm::is_contained(outputs, std::string("rdi")) ||
      !inputs.count("rax") || !inputs.count("rcx") || !inputs.count("rdi"))
    return false;
  for (const auto &reg : outputs)
    if (!inputs.count(reg)) return false;
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  if (!parse(expanded, instructions, registers, opcodes, {}, true) ||
      instructions.empty() || instructions.size() > 2) return false;
  unsigned shift = 0;
  if (instructions.size() == 2) {
    const MCInst &inst = instructions.front();
    if (opcodes->getName(inst.getOpcode()) != "SHR64ri" || inst.getFlags() ||
        inst.getNumOperands() != 3 || !inst.getOperand(0).isReg() ||
        !inst.getOperand(1).isReg() || !inst.getOperand(2).isImm() ||
        StringRef(registers->getName(inst.getOperand(0).getReg())) != "RCX" ||
        StringRef(registers->getName(inst.getOperand(1).getReg())) != "RCX")
      return false;
    shift = inst.getOperand(2).getImm() & 63;
  }
  const MCInst &inst = instructions.back();
  StringRef opcode = opcodes->getName(inst.getOpcode());
  unsigned bits = opcode == "STOSB" ? 8 : opcode == "STOSW" ? 16 :
                  opcode == "STOSL" ? 32 : opcode == "STOSQ" ? 64 : 0;
  // LLVM18's IP_HAS_REPEAT flag is 8. Reject REPNE, LOCK, address-size
  // changes and segment overrides, rather than discarding their semantics.
  if (!bits || inst.getFlags() != 8 || inst.getNumOperands() != 1 ||
      !inst.getOperand(0).isReg() ||
      StringRef(registers->getName(inst.getOperand(0).getReg())) != "RDI")
    return false;
  unsigned accumulatorBits = inputs["rax"]->getType()->getIntegerBitWidth();
  // A narrow live register operand does not define its wider alias. In
  // particular LLVM may coalesce an i32 input with a live i64 RAX value.
  // Constant zero uses the native x86 zero-register materialization; keep
  // all other wider implicit reads opaque instead of inventing high bits.
  auto *constant = dyn_cast<ConstantInt>(inputs["rax"]);
  bool zero32 = accumulatorBits == 32 && constant && constant->isZero();
  if (accumulatorBits < bits && !(zero32 && bits == 64))
    return false;

  // Clang's fixed-register variable emits read_register/ write_register even
  // when the asm leaves SP alone. Delete only the closed source identity:
  // read immediately before this call, SP result used solely by one nearby
  // write of that register. No dynamic allocation, call or other instruction
  // can change SP between them. A live numeric SP remains a native value.
  CallInst *stackRead = nullptr, *stackWrite = nullptr;
  ExtractValueInst *stackResult = nullptr;
  if (llvm::is_contained(outputs, std::string("rsp"))) {
    auto *read = dyn_cast<CallInst>(inputs["rsp"]);
    bool closed = stringStoreStackRegister(read, Intrinsic::read_register) &&
                  read->hasOneUse() && read->getNextNonDebugInstruction() == call;
    unsigned slot = std::find(outputs.begin(), outputs.end(), "rsp") - outputs.begin();
    for (User *user : call->users()) {
      auto *extract = dyn_cast<ExtractValueInst>(user);
      if (!extract || extract->getNumIndices() != 1) { closed = false; break; }
      if (extract->getIndices()[0] != slot) continue;
      if (stackResult || !extract->hasOneUse()) { closed = false; break; }
      stackResult = extract;
      auto *write = dyn_cast<CallInst>(*extract->user_begin());
      if (!stringStoreStackRegister(write, Intrinsic::write_register) ||
          write->arg_size() != 2 || write->getArgOperand(1) != extract ||
          write->getParent() != call->getParent()) { closed = false; break; }
      stackWrite = write;
    }
    if (closed && stackWrite) {
      for (Instruction *next = call->getNextNonDebugInstruction();
           next != stackWrite; next = next->getNextNonDebugInstruction())
        if (!next || !isa<ExtractValueInst>(next)) { closed = false; break; }
    }
    if (closed && stackWrite) stackRead = read;
    else { stackWrite = nullptr; stackResult = nullptr; }
  }

  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  auto barrier = [&] {
    builder.CreateCall(InlineAsm::get(FunctionType::get(builder.getVoidTy(), false),
                                     "", "~{memory}", true));
  };
  barrier();
  Value *count = builder.CreateLShr(inputs["rcx"], shift);
  Type *word = builder.getIntNTy(bits);
  Value *value = builder.CreateZExtOrTrunc(inputs["rax"], word);
  BasicBlock *before = call->getParent();
  BasicBlock *after = before->splitBasicBlock(call, "stos.complete");
  before->getTerminator()->eraseFromParent();
  builder.SetInsertPoint(before);
  Function *function = call->getFunction();
  // Whole eight-byte words first (the BPF backend turns an unaligned or one-byte
  // store into single-byte stores, so a page clear would be 4096 of them), then
  // the remaining words. Every byte gets the byte REP STOS would write, in
  // another order; the stores do not overlap.
  unsigned shortWords = bits < 64 ? 64 / bits : 1;
  unsigned shortShift = Log2_32(shortWords);
  Value *wideCount = bits < 64 ? builder.CreateLShr(count, shortShift) : builder.getInt64(0);
  Value *start = bits < 64 ? builder.CreateShl(wideCount, shortShift) : builder.getInt64(0);
  BasicBlock *remainder = BasicBlock::Create(call->getContext(), "stos.remainder", function, after);
  BasicBlock *loop = BasicBlock::Create(call->getContext(), "stos.loop", function, after);
  BasicBlock *wide = nullptr;
  if (bits < 64) {
    wide = BasicBlock::Create(call->getContext(), "stos.wide", function, remainder);
    builder.CreateCondBr(builder.CreateICmpEQ(wideCount, builder.getInt64(0)), remainder, wide);
    builder.SetInsertPoint(wide);
    auto *wideIndex = builder.CreatePHI(builder.getInt64Ty(), 2, "stos.wide.index");
    wideIndex->addIncoming(builder.getInt64(0), before);
    Value *pattern = builder.CreateMul(builder.CreateZExt(value, builder.getInt64Ty()),
        builder.getInt64(UINT64_MAX / ((uint64_t(1) << bits) - 1)));
    builder.CreateAlignedStore(pattern, builder.CreateGEP(builder.getInt64Ty(), inputs["rdi"], wideIndex),
        Align(8), true);
    Value *wideNext = builder.CreateAdd(wideIndex, builder.getInt64(1));
    wideIndex->addIncoming(wideNext, wide);
    builder.CreateCondBr(builder.CreateICmpNE(wideNext, wideCount), wide, remainder);
  } else {
    builder.CreateBr(remainder);
  }
  builder.SetInsertPoint(remainder);
  auto *first = builder.CreatePHI(builder.getInt64Ty(), 2, "stos.start");
  first->addIncoming(start, before);
  if (wide) first->addIncoming(start, wide);
  builder.CreateCondBr(builder.CreateICmpEQ(first, count), after, loop);
  builder.SetInsertPoint(loop);
  auto *index = builder.CreatePHI(builder.getInt64Ty(), 2, "stos.index");
  index->addIncoming(first, remainder);
  Value *address = builder.CreateGEP(word, inputs["rdi"], index);
  builder.CreateAlignedStore(value, address, Align(bits / 8), true);
  Value *next = builder.CreateAdd(index, builder.getInt64(1));
  index->addIncoming(next, loop);
  builder.CreateCondBr(builder.CreateICmpNE(next, count), loop, after);
  builder.SetInsertPoint(call);
  barrier();
  Value *advanced = builder.CreateGEP(word, inputs["rdi"], count);
  Value *returned = PoisonValue::get(result);
  if (stackWrite) {
    stackWrite->eraseFromParent();
    stackResult->eraseFromParent();
  }
  for (unsigned i = 0; i < outputs.size(); ++i) {
    // The closed SP field has no remaining consumer; leave it undefined.
    if (stackRead && outputs[i] == "rsp") continue;
    returned = builder.CreateInsertValue(returned,
        outputs[i] == "rcx" ? builder.getInt64(0) :
        outputs[i] == "rdi" ? advanced : inputs["rsp"], i);
  }
  call->replaceAllUsesWith(returned);
  if (liftedOpcode) *liftedOpcode = opcode.str();
  errs() << "P_ASM_STOS\t" << call->getFunction()->getName() << '\t'
         << opcode << '\n';
  call->eraseFromParent();
  if (stackRead) {
    stackRead->eraseFromParent();
    errs() << "P_ASM_SP_IDENTITY\n";
  }
  return true;
}
} // namespace asm_lifter
