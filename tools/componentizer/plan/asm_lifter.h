// SPDX-License-Identifier: GPL-2.0-only
#pragma once

#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Intrinsics.h"
#include "llvm/IR/Metadata.h"
#include "llvm/IR/Operator.h"
#include "llvm/MC/MCAsmInfo.h"
#include "llvm/MC/MCContext.h"
#include "llvm/MC/MCExpr.h"
#include "llvm/MC/MCInst.h"
#include "llvm/MC/MCInstrInfo.h"
#include "llvm/MC/MCObjectFileInfo.h"
#include "llvm/MC/MCRegisterInfo.h"
#include "llvm/MC/MCStreamer.h"
#include "llvm/MC/MCSubtargetInfo.h"
#include "llvm/MC/MCSymbol.h"
#include "llvm/MC/TargetRegistry.h"
#include "llvm/MC/MCParser/MCAsmParser.h"
#include "llvm/MC/MCParser/MCTargetAsmParser.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/TargetSelect.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/Transforms/Utils/Local.h"
#include <cctype>
#include <functional>
#include <map>
#include <memory>
#include <set>
#include <string>
#include <vector>

namespace asm_lifter {
using namespace llvm;

static void describeAtomic16Effect(Module &module, FunctionCallee callee) {
  Function *effect = dyn_cast<Function>(callee.getCallee());
  if (!effect || effect->getSubprogram()) return;
  effect->setSection(".ksyms");
  NamedMDNode *units = module.getNamedMetadata("llvm.dbg.cu");
  auto *unit = units && units->getNumOperands() ?
      dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
  if (!unit) report_fatal_error("word atomic effect requires BTF debug metadata");
  DIBuilder debug(module, true);
  DIFile *file = unit->getFile();
  DIType *word = debug.createBasicType("unsigned short", 16, dwarf::DW_ATE_unsigned);
  DIType *ptr = debug.createPointerType(nullptr, 64);
  DIType *size = debug.createBasicType("unsigned int", 32, dwarf::DW_ATE_unsigned);
  auto *type = debug.createSubroutineType(
      debug.getOrCreateTypeArray({word, ptr, size, word}));
  effect->setSubprogram(debug.createFunction(
      file, effect->getName(), effect->getName(), file, 0, type, 0,
      DINode::FlagPrototyped, DISubprogram::SPFlagOptimized));
  debug.finalize();
}

struct RecordingStreamer final : MCStreamer {
  SmallVector<MCInst> instructions;
  unsigned sectionSwitches = 0;
  bool emittedData = false;
  std::function<void(const MCInst &, const MCSubtargetInfo &)> inspect;
  explicit RecordingStreamer(MCContext &context) : MCStreamer(context) {}
  bool emitSymbolAttribute(MCSymbol *, MCSymbolAttr) override { return true; }
  void emitCommonSymbol(MCSymbol *, uint64_t, Align) override {}
  void emitZerofill(MCSection *, MCSymbol *, uint64_t, Align, SMLoc) override {}
  void emitBytes(StringRef) override { emittedData = true; }
  void emitValueImpl(const MCExpr *, unsigned, SMLoc = SMLoc()) override {
    emittedData = true;
  }
  void switchSection(MCSection *section, const MCExpr *subsection = nullptr) override {
    ++sectionSwitches;
    MCStreamer::switchSection(section, subsection);
  }
  void emitInstruction(const MCInst &instruction,
                       const MCSubtargetInfo &subtarget) override {
    instructions.push_back(instruction);
    if (inspect) inspect(instruction, subtarget);
  }
};

struct BoundOperand {
  std::string text;
  std::string reg;
  Value *value = nullptr;
  std::string address;
};

static std::string registerText(unsigned number, unsigned bits) {
  std::string base = "r" + std::to_string(number);
  return "%" + base + (bits == 8 ? "b" : bits == 16 ? "w" :
                        bits == 32 ? "d" : "");
}

static std::string registerKey(StringRef name) {
  // Constraint-bound scratch registers use only r10-r15. Unknown registers
  // fail the lift, including implicit fixed-register operands.
  for (unsigned number = 10; number <= 15; ++number) {
    std::string prefix = "R" + std::to_string(number);
    if (name == prefix || name == prefix + "D") return prefix;
  }
  return {};
}

static bool bindOperands(const InlineAsm &assembly, CallBase &call,
                 std::vector<BoundOperand> &operands,
                 std::map<std::string, Value *> &registers,
                 bool allowSideEffects = false) {
  if (!isa<CallInst>(call) || (assembly.hasSideEffects() && !allowSideEffects) ||
      !call.getType()->isIntegerTy() ||
      (call.getType()->getIntegerBitWidth() != 32 &&
       call.getType()->getIntegerBitWidth() != 64))
    return false;
  unsigned bits = call.getType()->getIntegerBitWidth();
  auto constraints = assembly.ParseConstraints();
  unsigned outputs = 0, argument = 0, nextRegister = 11;
  for (const auto &constraint : constraints) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}" &&
           constraint.Codes.front() != "{cc}"))
        return false;
      continue;
    }
    if (constraint.isIndirect || constraint.isMultipleAlternative ||
        constraint.Codes.size() != 1)
      return false;
    StringRef code = constraint.Codes.front();
    BoundOperand bound;
    if (constraint.Type == InlineAsm::isOutput) {
      if (++outputs != 1 || (code != "r" && code != "q" && code != "er"))
        return false;
      bound.reg = "R10";
      bound.text = registerText(10, bits);
    } else if (constraint.Type == InlineAsm::isInput) {
      if (argument >= call.arg_size()) return false;
      bound.value = call.getArgOperand(argument++);
      if (code == "0") {
        if (operands.empty() || !bound.value->getType()->isIntegerTy(bits))
          return false;
        bound = operands.front();
        bound.value = call.getArgOperand(argument - 1);
      } else if (code == "r" || code == "q" || code == "er") {
        if (nextRegister > 15 || !bound.value->getType()->isIntegerTy() ||
            (bound.value->getType()->getIntegerBitWidth() != 32 &&
             bound.value->getType()->getIntegerBitWidth() != 64))
          return false;
        bound.reg = "R" + std::to_string(nextRegister);
        bound.text = registerText(nextRegister++,
            bound.value->getType()->getIntegerBitWidth());
      } else if (code == "i" || code == "I" || code == "n") {
        auto *constant = dyn_cast<ConstantInt>(bound.value);
        if (!constant || constant->getBitWidth() > 64) return false;
        bound.text = "$" + std::to_string(constant->getSExtValue());
      } else {
        return false;
      }
      if (!bound.reg.empty()) registers[bound.reg] = bound.value;
    } else {
      return false;
    }
    operands.push_back(std::move(bound));
  }
  return outputs == 1 && argument == call.arg_size();
}

static bool expand(StringRef body, const std::vector<BoundOperand> &operands,
                   std::string &expanded, bool allowDirectives = false) {
  if ((!allowDirectives && body.contains('.')) || body.contains('\\') ||
      (body.contains('%') && body.contains("$${")))
    return false; // Metadata sections, labels and macro escapes belong upstream.
  for (size_t i = 0; i < body.size();) {
    if (body[i] != '$') { expanded += body[i++]; continue; }
    if (i + 1 < body.size() && body[i + 1] == '$') {
      expanded += '$'; i += 2; continue;
    }
    size_t start = i + 1;
    bool braced = start < body.size() && body[start] == '{';
    if (braced) ++start;
    size_t end = start;
    while (end < body.size() && std::isdigit(static_cast<unsigned char>(body[end])))
      ++end;
    if (end == start) return false;
    unsigned index = 0;
    for (size_t digit = start; digit < end; ++digit) {
      index = index * 10 + (body[digit] - '0');
      if (index >= operands.size()) return false;
    }
    if (index >= operands.size()) return false;
    char modifier = 0;
    if (braced) {
      if (end + 1 < body.size() && body[end] == ':') {
        modifier = body[end + 1];
        end += 2;
      }
      if (end >= body.size() || body[end++] != '}') return false;
    }
    const BoundOperand &operand = operands[index];
    if (modifier) {
      if (modifier == 'a' && !operand.address.empty()) {
        expanded += operand.address;
        i = end;
        continue;
      }
      if (modifier == 'c' && operand.reg.empty() &&
          !operand.text.empty() && operand.text[0] == '$') {
        expanded += operand.text.substr(1);
        i = end;
        continue;
      }
      if (operand.reg.empty() || (modifier != 'q' && modifier != 'k'))
        return false;
      unsigned number = std::stoul(operand.reg.substr(1));
      expanded += registerText(number, modifier == 'q' ? 64 : 32);
    } else {
      expanded += operand.text;
    }
    i = end;
  }
  return true;
}

// The observer runs before MCContext (and expression operands) are destroyed.
using ParsedInstructionObserver = std::function<void(
    const MCInst &, const MCInstrInfo &, const MCRegisterInfo &, MCContext &,
    const MCSubtargetInfo &, const Target &)>;

static bool parse(StringRef text, SmallVectorImpl<MCInst> &instructions,
                  std::unique_ptr<MCRegisterInfo> &registerInfo,
                  std::unique_ptr<MCInstrInfo> &instructionInfo,
                  ParsedInstructionObserver inspect = {}, bool instructionsOnly = false) {
  // Symbolic MC operands belong to the local MCContext. Inspect/copy their
  // meaning in the observer; returned instructions are safe only for numeric
  // operands, register IDs and opcode inspection.
  static const bool initialized = [] {
    InitializeAllTargetInfos();
    InitializeAllTargetMCs();
    InitializeAllAsmParsers();
    return true;
  }();
  (void)initialized;
  Triple triple("x86_64-pc-linux-gnu");
  std::string error;
  const Target *target = TargetRegistry::lookupTarget(triple.str(), error);
  if (!target) return false;
  MCTargetOptions options;
  registerInfo.reset(target->createMCRegInfo(triple.str()));
  auto asmInfo = std::unique_ptr<MCAsmInfo>(
      target->createMCAsmInfo(*registerInfo, triple.str(), options));
  instructionInfo.reset(target->createMCInstrInfo());
  auto subtarget = std::unique_ptr<MCSubtargetInfo>(
      target->createMCSubtargetInfo(triple.str(), "x86-64", ""));
  if (!asmInfo || !instructionInfo || !subtarget) return false;
  SourceMgr source;
  source.setDiagHandler([](const SMDiagnostic &, void *) {});
  source.AddNewSourceBuffer(MemoryBuffer::getMemBufferCopy(text), SMLoc());
  MCContext context(triple, asmInfo.get(), registerInfo.get(), subtarget.get(),
                    &source, &options);
  auto objectInfo = std::unique_ptr<MCObjectFileInfo>(
      target->createMCObjectFileInfo(context, false));
  context.setObjectFileInfo(objectInfo.get());
  RecordingStreamer streamer(context);
  if (inspect)
    streamer.inspect = [&](const MCInst &instruction,
                           const MCSubtargetInfo &subtarget) {
      inspect(instruction, *instructionInfo, *registerInfo, context, subtarget,
              *target);
    };
  auto parser = std::unique_ptr<MCAsmParser>(
      createMCAsmParser(source, context, streamer, *asmInfo));
  auto targetParser = std::unique_ptr<MCTargetAsmParser>(
      target->createMCAsmParser(*subtarget, *parser, *instructionInfo, options));
  if (!targetParser) return false;
  parser->setTargetParser(*targetParser);
  if (parser->Run(false) || streamer.instructions.empty() ||
      (instructionsOnly &&
       (streamer.sectionSwitches > 1 || streamer.emittedData))) return false;
  instructions.append(streamer.instructions.begin(), streamer.instructions.end());
  return true;
}

// The x86 user-load thunk takes the user address in AX, returns the value in
// DX and zero or -EFAULT in AX, and leaves SP untouched. Bind that ABI before
// interpreting the MC call target; the call opcode alone has no read meaning.
static bool liftUserRead(CallBase *call, InlineAsm *assembly) {
  if (!isa<CallInst>(call) || !assembly->hasSideEffects() ||
      call->arg_size() != 3 || !call->getType()->isStructTy())
    return false;
  auto *resultType = cast<StructType>(call->getType());
  if (resultType->getNumElements() != 3 ||
      !resultType->getElementType(0)->isPointerTy() ||
      !resultType->getElementType(1)->isIntegerTy() ||
      !resultType->getElementType(2)->isIntegerTy(64) ||
      !call->getArgOperand(0)->getType()->isPointerTy() ||
      !call->getArgOperand(1)->getType()->isIntegerTy(64) ||
      !call->getArgOperand(2)->getType()->isIntegerTy(64))
    return false;
  unsigned bits = resultType->getElementType(1)->getIntegerBitWidth();
  if (bits != 8 && bits != 16 && bits != 32 && bits != 64) return false;
  auto *width = dyn_cast<ConstantInt>(call->getArgOperand(1));
  if (!width || width->getZExtValue() != bits / 8) return false;
  auto constraints = assembly->ParseConstraints();
  if (constraints.size() != 9) return false;
  const char *expected[] = {"{ax}", "{rdx}", "{rsp}", "0", "i", "{rsp}"};
  for (unsigned i = 0; i < 6; ++i)
    if (constraints[i].isIndirect || constraints[i].isMultipleAlternative ||
        constraints[i].isEarlyClobber || constraints[i].isCommutative ||
        constraints[i].Codes.size() != 1 ||
        constraints[i].Codes.front() != expected[i] ||
        constraints[i].Type != (i < 3 ? InlineAsm::isOutput : InlineAsm::isInput))
      return false;
  if (constraints[0].MatchingInput != 3 ||
      constraints[1].hasMatchingInput() || constraints[2].hasMatchingInput())
    return false;
  const char *clobbers[] = {"{dirflag}", "{fpsr}", "{flags}"};
  for (unsigned i = 6; i < 9; ++i)
    if (constraints[i].Type != InlineAsm::isClobber ||
        constraints[i].Codes.size() != 1 ||
        constraints[i].Codes.front() != clobbers[i - 6]) return false;
  std::vector<BoundOperand> operands(6);
  operands[4].text = "$" + std::to_string(bits / 8);
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  std::string target;
  auto inspect = [&](const MCInst &inst, const MCInstrInfo &info,
                     const MCRegisterInfo &, MCContext &,
                     const MCSubtargetInfo &, const Target &) {
    if (info.getName(inst.getOpcode()) != "CALL64pcrel32" || inst.getFlags() ||
        inst.getNumOperands() != 1 || !inst.getOperand(0).isExpr()) return;
    auto *symbol = dyn_cast<MCSymbolRefExpr>(inst.getOperand(0).getExpr());
    if (symbol && symbol->getKind() == MCSymbolRefExpr::VK_None)
      target = symbol->getSymbol().getName().str();
  };
  if (!parse(expanded, instructions, registerInfo, instructionInfo, inspect, true) ||
      instructions.size() != 1 ||
      target != "__get_user_nocheck_" + std::to_string(bits / 8)) return false;

  IRBuilder<> builder(call);
  IRBuilder<> entry(&*call->getFunction()->getEntryBlock().getFirstInsertionPt());
  Value *slot = entry.CreateAlloca(resultType->getElementType(1));
  builder.CreateStore(Constant::getNullValue(resultType->getElementType(1)), slot);
  FunctionType *helper = FunctionType::get(builder.getInt64Ty(),
      {builder.getPtrTy(), builder.getInt32Ty(), builder.getPtrTy()}, false);
  Value *number = ConstantExpr::getIntToPtr(builder.getInt64(112), builder.getPtrTy());
  Value *error = builder.CreateCall(helper, number,
      {slot, builder.getInt32(bits / 8), call->getArgOperand(0)});
  Value *success = builder.CreateICmpEQ(error, builder.getInt64(0));
  Value *status = builder.CreateSelect(success,
      builder.getInt64(0), builder.getInt64(-14));
  Value *result = PoisonValue::get(resultType);
  result = builder.CreateInsertValue(result, builder.CreateIntToPtr(status,
      resultType->getElementType(0)), 0);
  result = builder.CreateInsertValue(result, builder.CreateSelect(success,
      builder.CreateLoad(resultType->getElementType(1), slot),
      Constant::getNullValue(resultType->getElementType(1))), 1);
  result = builder.CreateInsertValue(result, call->getArgOperand(2), 2);
  call->replaceAllUsesWith(result);
  call->eraseFromParent();
  return true;
}

static bool supported(StringRef opcode, const MCInst &instruction) {
  if (instruction.getFlags() || instruction.getNumOperands() < 2) return false;
  for (unsigned bits : {32U, 64U}) {
    std::string stem = std::to_string(bits);
    if ((opcode == "MOV" + stem + "rr" ||
         opcode == "MOV" + stem + "ri" ||
         opcode == "NOT" + stem + "r" ||
         opcode == "BSF" + stem + "rr" ||
         opcode == "BSR" + stem + "rr" ||
         opcode == "TZCNT" + stem + "rr" ||
         opcode == "LZCNT" + stem + "rr") &&
        instruction.getNumOperands() == 2 &&
        instruction.getOperand(0).isReg() &&
        (instruction.getOperand(1).isReg() ||
         (opcode == "MOV" + stem + "ri" &&
          instruction.getOperand(1).isImm())))
      return true;
    // Register-count shifts encode as SHL32r1_ND (BMI2) or SHL32rCL, never
    // SHL32rr, so shift counts reach this table only as immediates (ri) or a
    // fixed 1 (r1); ri8 covers the byte-immediate arithmetic encodings.
    for (StringRef operation : {"ADD", "ADC", "SUB", "AND", "OR", "XOR",
                                "SHL", "SHR", "SAR"})
      if ((opcode == operation.str() + stem + "rr" ||
           opcode == operation.str() + stem + "ri" ||
           opcode == operation.str() + stem + "ri8") &&
          instruction.getNumOperands() == 3 &&
          instruction.getOperand(0).isReg() &&
          instruction.getOperand(1).isReg() &&
          (instruction.getOperand(2).isReg() ||
           instruction.getOperand(2).isImm()))
        return true;
  }
  return false;
}

static Value *bitIndex(IRBuilder<> &builder, Value *input, bool first) {
  unsigned bits = input->getType()->getIntegerBitWidth();
  Value *work = input;
  Value *index = builder.getIntN(bits, 0);
  for (unsigned step = bits / 2; step; step /= 2) {
    Value *shifted = builder.CreateLShr(work, step);
    Value *choose = first ? builder.CreateICmpEQ(
        builder.CreateAnd(work, ConstantInt::get(input->getType(),
            APInt::getLowBitsSet(bits, step))), builder.getIntN(bits, 0)) :
        builder.CreateICmpNE(shifted, builder.getIntN(bits, 0));
    work = builder.CreateSelect(choose, shifted, work);
    index = builder.CreateAdd(index, builder.CreateSelect(
        choose, builder.getIntN(bits, step), builder.getIntN(bits, 0)));
  }
  return index;
}

static Value *populationCount(IRBuilder<> &builder, Value *value) {
  unsigned bits = value->getType()->getIntegerBitWidth();
  auto constant = [&](uint64_t number) { return builder.getIntN(bits, number); };
  Value *work = builder.CreateSub(value, builder.CreateAnd(
      builder.CreateLShr(value, 1), constant(0x5555555555555555ULL)));
  work = builder.CreateAdd(
      builder.CreateAnd(work, constant(0x3333333333333333ULL)),
      builder.CreateAnd(builder.CreateLShr(work, 2),
                        constant(0x3333333333333333ULL)));
  work = builder.CreateAnd(builder.CreateAdd(work, builder.CreateLShr(work, 4)),
                           constant(0x0f0f0f0f0f0f0f0fULL));
  work = builder.CreateMul(work, constant(0x0101010101010101ULL));
  return builder.CreateLShr(work, bits - 8);
}

static Value *trailingCount(IRBuilder<> &builder, Value *input) {
  unsigned bits = input->getType()->getIntegerBitWidth();
  Value *lowest = builder.CreateAnd(input, builder.CreateNeg(input));
  return populationCount(builder,
      builder.CreateSub(lowest, builder.getIntN(bits, 1)));
}

static Value *leadingCount(IRBuilder<> &builder, Value *input) {
  unsigned bits = input->getType()->getIntegerBitWidth();
  Value *filled = input;
  for (unsigned shift = 1; shift < bits; shift *= 2)
    filled = builder.CreateOr(filled, builder.CreateLShr(filled, shift));
  return builder.CreateSub(builder.getIntN(bits, bits),
                           populationCount(builder, filled));
}

static Value *gsCurrentCpuPointer(IRBuilder<> &builder, Value *target,
                                  bool allowOffsetRead = false,
                                  bool allowDynamic = false) {
  SmallVector<GEPOperator *, 4> offsets;
  Value *base = target->stripPointerCasts();
  while (auto *ge = dyn_cast<GEPOperator>(base)) {
    offsets.push_back(ge);
    base = ge->getPointerOperand()->stripPointerCasts();
  }
  auto *global = dyn_cast<GlobalVariable>(base);
  if (global) {
    if ((!global->getSection().starts_with(".data..percpu") &&
         !global->getMetadata("ebpfos.percpu_ksym")) ||
        (global->getName() == "this_cpu_off" && !allowOffsetRead))
      return nullptr;
    // U runs first. It marks globals already converted for its own imports;
    // convert any remaining named per-CPU global before emitting helper 154.
    global->setInitializer(nullptr);
    global->setLinkage(GlobalValue::ExternalLinkage);
    global->setVisibility(GlobalValue::DefaultVisibility);
    global->setSection(".ksyms");
    global->setMetadata("ebpfos.percpu_ksym",
                        MDNode::get(global->getContext(), {}));
  } else if (!allowDynamic || !base->getType()->isPointerTy()) {
    return nullptr;
  }
  // For a dynamic per-CPU operand the stock verifier must prove the helper's
  // ARG_PTR_TO_PERCPU_BTF_ID input. No cast can manufacture that provenance.
  FunctionType *type = FunctionType::get(builder.getPtrTy(),
                                         {builder.getPtrTy()}, false);
  Value *helper = ConstantExpr::getIntToPtr(
      ConstantInt::get(builder.getInt64Ty(), 154), builder.getPtrTy());
  Value *pointer = builder.CreateCall(type, helper, {base});
  for (GEPOperator *ge : reverse(offsets)) {
    SmallVector<Value *, 4> indices(ge->idx_begin(), ge->idx_end());
    pointer = builder.CreateGEP(ge->getSourceElementType(), pointer, indices);
  }
  return pointer;
}

static bool liftDeadLea(CallBase *call, InlineAsm *assembly,
                        std::string *liftedOpcode = nullptr) {
  if (!isa<CallInst>(call) || assembly->hasSideEffects() ||
      !call->getType()->isIntegerTy(64))
    return false;
  for (User *user : call->users())
    if (!user->isDroppable()) return false;
  std::vector<BoundOperand> operands;
  std::map<std::string, Value *> registers;
  if (!bindOperands(*assembly, *call, operands, registers)) return false;
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  if (!parse(expanded, instructions, registerInfo, instructionInfo) ||
      instructions.size() != 1)
    return false;
  const MCInst &instruction = instructions.front();
  if (instruction.getFlags() ||
      instructionInfo->getName(instruction.getOpcode()) != "LEA64r" ||
      instruction.getNumOperands() != 6 ||
      !instruction.getOperand(0).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(0).getReg())) !=
          "R10" ||
      !instruction.getOperand(1).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(1).getReg())) !=
          "RIP" ||
      !instruction.getOperand(2).isImm() ||
      instruction.getOperand(2).getImm() != 1 ||
      !instruction.getOperand(3).isReg() ||
      instruction.getOperand(3).getReg() != 0 ||
      !instruction.getOperand(4).isImm() ||
      instruction.getOperand(4).getImm() != 0 ||
      !instruction.getOperand(5).isReg() ||
      instruction.getOperand(5).getReg() != 0)
    return false;
  if (liftedOpcode) *liftedOpcode = "LEA64r";
  call->dropDroppableUses();
  call->eraseFromParent();
  return true;
}

static bool liftWideMultiply(CallBase *call, InlineAsm *assembly,
                             std::string *liftedOpcode = nullptr) {
  auto *resultType = dyn_cast<StructType>(call->getType());
  if (!isa<CallInst>(call) || assembly->hasSideEffects() || !resultType ||
      resultType->getNumElements() != 2 ||
      !resultType->getElementType(0)->isIntegerTy(64) ||
      !resultType->getElementType(1)->isIntegerTy(64) ||
      call->arg_size() != 2 ||
      !call->getArgOperand(0)->getType()->isIntegerTy(64) ||
      !call->getArgOperand(1)->getType()->isIntegerTy(64))
    return false;
  std::vector<BoundOperand> operands;
  unsigned output = 0, argument = 0;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}" &&
           constraint.Codes.front() != "{cc}"))
        return false;
      continue;
    }
    if (constraint.isIndirect || constraint.isMultipleAlternative) return false;
    BoundOperand bound;
    if (constraint.Type == InlineAsm::isOutput) {
      if (constraint.Codes.size() != 1 ||
          constraint.Codes.front() != (output == 0 ? "{ax}" : "{dx}") ||
          output >= 2)
        return false;
      bound.text = output++ == 0 ? "%rax" : "%rdx";
    } else if (constraint.Type == InlineAsm::isInput) {
      if (argument >= 2) return false;
      if (argument == 0 &&
          ((constraint.Codes.size() == 1 &&
            constraint.Codes.front() == "r") ||
           (constraint.Codes.size() == 2 &&
            constraint.Codes[0] == "r" && constraint.Codes[1] == "m"))) {
        bound.text = "%r12";
      } else if (argument == 1 && constraint.Codes.size() == 1 &&
                 constraint.Codes.front() == "0") {
        bound.text = "%rax";
      } else {
        return false;
      }
      ++argument;
    } else {
      return false;
    }
    operands.push_back(std::move(bound));
  }
  if (output != 2 || argument != 2 || operands.size() != 4) return false;
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  if (!parse(expanded, instructions, registerInfo, instructionInfo) ||
      instructions.size() != 1)
    return false;
  const MCInst &instruction = instructions.front();
  if (instruction.getFlags() ||
      instructionInfo->getName(instruction.getOpcode()) != "MUL64r" ||
      instruction.getNumOperands() != 1 ||
      !instruction.getOperand(0).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(0).getReg())) !=
          "R12")
    return false;
  if (liftedOpcode) *liftedOpcode = "MUL64r";
  IRBuilder<> builder(call);
  Value *a = call->getArgOperand(1), *b = call->getArgOperand(0);
  Value *mask = builder.getInt64(0xffffffffULL);
  Value *a0 = builder.CreateAnd(a, mask);
  Value *a1 = builder.CreateLShr(a, 32);
  Value *b0 = builder.CreateAnd(b, mask);
  Value *b1 = builder.CreateLShr(b, 32);
  Value *p00 = builder.CreateMul(a0, b0);
  Value *p01 = builder.CreateMul(a0, b1);
  Value *p10 = builder.CreateMul(a1, b0);
  Value *p11 = builder.CreateMul(a1, b1);
  Value *middle = builder.CreateAdd(builder.CreateLShr(p00, 32),
      builder.CreateAdd(builder.CreateAnd(p01, mask),
                        builder.CreateAnd(p10, mask)));
  Value *low = builder.CreateOr(builder.CreateAnd(p00, mask),
                                builder.CreateShl(middle, 32));
  Value *high = builder.CreateAdd(p11,
      builder.CreateAdd(builder.CreateLShr(p01, 32),
      builder.CreateAdd(builder.CreateLShr(p10, 32),
                        builder.CreateLShr(middle, 32))));
  Value *result = builder.CreateInsertValue(PoisonValue::get(resultType), low, 0);
  result = builder.CreateInsertValue(result, high, 1);
  call->replaceAllUsesWith(result);
  call->eraseFromParent();
  return true;
}

static bool liftWideDivide(CallBase *call, InlineAsm *assembly,
                           std::string *liftedOpcode = nullptr) {
  auto *resultType = dyn_cast<StructType>(call->getType());
  if (!isa<CallInst>(call) || assembly->hasSideEffects() || !resultType ||
      resultType->getNumElements() != 2 || call->arg_size() != 3)
    return false;
  for (Type *type : {resultType->getElementType(0),
                     resultType->getElementType(1),
                     call->getArgOperand(0)->getType(),
                     call->getArgOperand(1)->getType(),
                     call->getArgOperand(2)->getType()})
    if (!type->isIntegerTy(64)) return false;
  std::vector<BoundOperand> operands;
  unsigned output = 0, argument = 0;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}" &&
           constraint.Codes.front() != "{cc}")) return false;
      continue;
    }
    if (constraint.isIndirect || constraint.isMultipleAlternative ||
        constraint.Codes.empty()) return false;
    BoundOperand bound;
    if (constraint.Type == InlineAsm::isOutput) {
      if (output >= 2 || constraint.Codes.size() != 1 ||
          constraint.Codes.front() != (output ? "{dx}" : "{ax}"))
        return false;
      bound.text = output++ ? "%rdx" : "%rax";
    } else if (constraint.Type == InlineAsm::isInput) {
      if (argument >= 3) return false;
      if (argument == 0 &&
          ((constraint.Codes.size() == 1 &&
            constraint.Codes.front() == "r") ||
           (constraint.Codes.size() == 2 &&
            constraint.Codes[0] == "r" && constraint.Codes[1] == "m")))
        bound.text = "%r12";
      else if (argument == 1 && constraint.Codes.size() == 1 &&
               constraint.Codes.front() == "0")
        bound.text = "%rax";
      else if (argument == 2 && constraint.Codes.size() == 1 &&
               constraint.Codes.front() == "1")
        bound.text = "%rdx";
      else return false;
      ++argument;
    } else return false;
    operands.push_back(std::move(bound));
  }
  if (output != 2 || argument != 3 || operands.size() != 5) return false;
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  if (!parse(expanded, instructions, registerInfo, instructionInfo) ||
      instructions.size() != 1) return false;
  const MCInst &instruction = instructions.front();
  if (instruction.getFlags() ||
      instructionInfo->getName(instruction.getOpcode()) != "DIV64r" ||
      instruction.getNumOperands() != 1 ||
      !instruction.getOperand(0).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(0).getReg())) !=
          "R12") return false;
  if (liftedOpcode) *liftedOpcode = "DIV64r";

  // Build a private subprogram instead of changing the caller's CFG while
  // the outer lowering pass is iterating that caller's instructions.
  auto *type = FunctionType::get(Type::getInt64Ty(call->getContext()),
      {Type::getInt64Ty(call->getContext()), Type::getInt64Ty(call->getContext()),
       Type::getInt64Ty(call->getContext()), PointerType::getUnqual(call->getContext())},
      false);
  Function *helper = Function::Create(type, GlobalValue::PrivateLinkage,
                                      "p.lift.div64", call->getModule());
  BasicBlock *before = BasicBlock::Create(call->getContext(), "div.entry", helper);
  BasicBlock *loop = BasicBlock::Create(call->getContext(), "div.loop", helper);
  BasicBlock *after = BasicBlock::Create(call->getContext(), "div.exit", helper);
  IRBuilder<>(before).CreateBr(loop);
  IRBuilder<> builder(loop);
  auto helperArgs = helper->arg_begin();
  Value *divisor = &*helperArgs++;
  Value *low = &*helperArgs++;
  Value *high = &*helperArgs++;
  Value *remainderOut = &*helperArgs;
  auto *bit = builder.CreatePHI(builder.getInt64Ty(), 2, "div.bit");
  auto *remainder = builder.CreatePHI(builder.getInt64Ty(), 2, "div.rem");
  auto *quotient = builder.CreatePHI(builder.getInt64Ty(), 2, "div.quot");
  bit->addIncoming(builder.getInt64(63), before);
  remainder->addIncoming(high, before);
  quotient->addIncoming(builder.getInt64(0), before);
  // For the defined x86 DIV domain (divisor != 0 and high < divisor), each
  // doubled partial remainder is below 2 * divisor, so one subtraction is
  // enough. Track the 65th bit explicitly; every emitted operation is i64.
  Value *carry = builder.CreateLShr(remainder, 63);
  Value *next = builder.CreateOr(builder.CreateShl(remainder, 1),
      builder.CreateAnd(builder.CreateLShr(low, bit), builder.getInt64(1)));
  Value *subtract = builder.CreateOr(
      builder.CreateICmpNE(carry, builder.getInt64(0)),
      builder.CreateICmpUGE(next, divisor));
  Value *nextRemainder = builder.CreateSelect(subtract,
      builder.CreateSub(next, divisor), next);
  Value *nextQuotient = builder.CreateOr(quotient,
      builder.CreateShl(builder.CreateZExt(subtract, builder.getInt64Ty()), bit));
  Value *done = builder.CreateICmpEQ(bit, builder.getInt64(0));
  Value *nextBit = builder.CreateSub(bit, builder.getInt64(1));
  auto *branch = builder.CreateCondBr(done, after, loop);
  bit->addIncoming(nextBit, loop);
  remainder->addIncoming(nextRemainder, loop);
  quotient->addIncoming(nextQuotient, loop);
  MDNode *noUnroll = MDNode::get(call->getContext(),
      {MDString::get(call->getContext(), "llvm.loop.unroll.disable")});
  MDNode *loopID = MDNode::getDistinct(call->getContext(), {nullptr, noUnroll});
  loopID->replaceOperandWith(0, loopID);
  branch->setMetadata(LLVMContext::MD_loop, loopID);
  IRBuilder<> resultBuilder(after);
  resultBuilder.CreateStore(nextRemainder, remainderOut);
  resultBuilder.CreateRet(nextQuotient);
  // A scratch result is private to this call site, but must be a static
  // frame slot even when DIV is inside a branch or loop.
  IRBuilder<> frame(&*call->getFunction()->getEntryBlock().getFirstInsertionPt());
  Value *slot = frame.CreateAlloca(frame.getInt64Ty());
  IRBuilder<> site(call);
  Value *quotientValue = site.CreateCall(helper,
      {call->getArgOperand(0), call->getArgOperand(1),
       call->getArgOperand(2), slot});
  Value *replacement = site.CreateInsertValue(PoisonValue::get(resultType),
                                              quotientValue, 0);
  replacement = site.CreateInsertValue(replacement,
                                      site.CreateLoad(site.getInt64Ty(), slot), 1);
  call->replaceAllUsesWith(replacement);
  call->eraseFromParent();
  return true;
}

static bool liftCmpxchg(CallBase *call, InlineAsm *assembly,
                        std::string *liftedOpcode = nullptr) {
  if (!isa<CallInst>(call)) return false;
  std::vector<BoundOperand> operands;
  Value *memory = nullptr, *duplicate = nullptr;
  Value *expected = nullptr, *desired = nullptr;
  unsigned argument = 0, output = 0, accumulatorOutput = ~0U;
  bool flagOutput = false;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{memory}" &&
           constraint.Codes.front() != "{cc}" &&
           constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}"))
        return false;
      continue;
    }
    if (constraint.isMultipleAlternative || constraint.Codes.size() != 1)
      return false;
    StringRef code = constraint.Codes.front();
    BoundOperand bound;
    if (constraint.Type == InlineAsm::isOutput) {
      if (!constraint.isIndirect && code == "{@ccz}" && output == 0) {
        flagOutput = true;
      } else if (constraint.isIndirect && code == "m" && !memory) {
        if (argument >= call->arg_size()) return false;
        memory = call->getArgOperand(argument++);
        bound.text = "(%r11)";
      } else if (!constraint.isIndirect && code == "{ax}" &&
                 accumulatorOutput == ~0U) {
        accumulatorOutput = output;
        bound.reg = "AX";
      } else {
        return false;
      }
      ++output;
    } else if (constraint.Type == InlineAsm::isInput) {
      if (argument >= call->arg_size()) return false;
      Value *value = call->getArgOperand(argument++);
      if (constraint.isIndirect && code == "m" && !duplicate) {
        duplicate = value;
        bound.text = "(%r11)";
      } else if (!constraint.isIndirect && code == "r" && !desired) {
        desired = value;
        bound.reg = "NEW";
      } else if (!constraint.isIndirect &&
                 code == std::to_string(accumulatorOutput) && !expected) {
        expected = value;
        bound.reg = "AX";
      } else {
        return false;
      }
    } else {
      return false;
    }
    operands.push_back(std::move(bound));
  }
  if (!memory || !duplicate || !expected || !desired ||
      argument != call->arg_size() || !memory->getType()->isPointerTy() ||
      !duplicate->getType()->isPointerTy() ||
      memory->stripPointerCasts() != duplicate->stripPointerCasts() ||
      expected->getType() != desired->getType() ||
      !expected->getType()->isIntegerTy())
    return false;
  unsigned bits = expected->getType()->getIntegerBitWidth();
  if (bits != 32 && bits != 64) return false;
  if (flagOutput) {
    auto *result = dyn_cast<StructType>(call->getType());
    if (output != 3 || accumulatorOutput != 2 || !result ||
        result->getNumElements() != 2 ||
        result->getElementType(0) != Type::getInt8Ty(call->getContext()) ||
        result->getElementType(1) != expected->getType())
      return false;
  } else if (output != 2 || accumulatorOutput != 0 ||
             call->getType() != expected->getType()) {
    return false;
  }
  for (BoundOperand &operand : operands) {
    if (operand.reg == "AX") operand.text = bits == 32 ? "%eax" : "%rax";
    if (operand.reg == "NEW") operand.text = bits == 32 ? "%r12d" : "%r12";
  }
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  if (!parse(expanded, instructions, registerInfo, instructionInfo) ||
      instructions.size() != 1)
    return false;
  const MCInst &instruction = instructions.front();
  // LLVM 18 records LOCK as MCInst flag 0x10. CMPXCHG already becomes one
  // sequentially consistent LLVM atomic operation for either prefix form.
  constexpr unsigned lockPrefix = 0x10;
  if ((instruction.getFlags() != 0 &&
       instruction.getFlags() != lockPrefix) ||
      instruction.getNumOperands() != 6 ||
      instructionInfo->getName(instruction.getOpcode()) !=
          "CMPXCHG" + std::to_string(bits) + "rm" ||
      !instruction.getOperand(0).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(0).getReg())) != "R11" ||
      !instruction.getOperand(1).isImm() ||
      instruction.getOperand(1).getImm() != 1 ||
      !instruction.getOperand(2).isReg() ||
      instruction.getOperand(2).getReg() != 0 ||
      !instruction.getOperand(3).isImm() ||
      instruction.getOperand(3).getImm() != 0 ||
      !instruction.getOperand(4).isReg() ||
      instruction.getOperand(4).getReg() != 0 ||
      !instruction.getOperand(5).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(5).getReg())) !=
          (bits == 32 ? "R12D" : "R12"))
    return false;
  if (liftedOpcode)
    *liftedOpcode = instructionInfo->getName(instruction.getOpcode()).str();
  IRBuilder<> builder(call);
  auto *pair = builder.CreateAtomicCmpXchg(
      memory, expected, desired, MaybeAlign(bits / 8),
      AtomicOrdering::SequentiallyConsistent,
      AtomicOrdering::SequentiallyConsistent);
  Value *old = builder.CreateExtractValue(pair, 0);
  Value *result = old;
  if (flagOutput) {
    Value *success = builder.CreateZExt(builder.CreateExtractValue(pair, 1),
                                        builder.getInt8Ty());
    result = builder.CreateInsertValue(PoisonValue::get(call->getType()),
                                       success, 0);
    result = builder.CreateInsertValue(result, old, 1);
  }
  call->replaceAllUsesWith(result);
  call->eraseFromParent();
  return true;
}

static bool liftXadd(CallBase *call, InlineAsm *assembly,
                     std::string *liftedOpcode = nullptr) {
  if (!isa<CallInst>(call) || !call->getType()->isIntegerTy()) return false;
  unsigned bits = call->getType()->getIntegerBitWidth();
  if (bits != 16 && bits != 32 && bits != 64) return false;
  StringRef scratch = bits == 16 ? "R12W" : bits == 32 ? "R12D" : "R12";
  StringRef scratchText = bits == 16 ? "%r12w" :
                          bits == 32 ? "%r12d" : "%r12";
  std::vector<BoundOperand> operands;
  Value *memory = nullptr, *duplicate = nullptr, *delta = nullptr;
  unsigned argument = 0, outputs = 0;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{memory}" &&
           constraint.Codes.front() != "{cc}" &&
           constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}"))
        return false;
      continue;
    }
    if (constraint.isMultipleAlternative || constraint.Codes.size() != 1)
      return false;
    StringRef code = constraint.Codes.front();
    BoundOperand bound;
    if (constraint.Type == InlineAsm::isOutput) {
      if (outputs == 0 && !constraint.isIndirect && code == "r") {
        bound.text = scratchText.str();
      } else if (outputs == 1 && constraint.isIndirect && code == "m" &&
                 argument < call->arg_size()) {
        memory = call->getArgOperand(argument++);
        bound.text = "(%r11)";
      } else {
        return false;
      }
      ++outputs;
    } else if (constraint.Type == InlineAsm::isInput) {
      if (argument >= call->arg_size()) return false;
      Value *value = call->getArgOperand(argument++);
      if (!constraint.isIndirect && code == "0" && !delta) {
        delta = value;
        bound.text = scratchText.str();
      } else if (constraint.isIndirect && code == "m" && !duplicate) {
        duplicate = value;
        bound.text = "(%r11)";
      } else {
        return false;
      }
    } else {
      return false;
    }
    operands.push_back(std::move(bound));
  }
  if (outputs != 2 || operands.size() != 4 || !memory || !duplicate ||
      !delta || argument != call->arg_size() ||
      !memory->getType()->isPointerTy() ||
      !duplicate->getType()->isPointerTy() ||
      memory->stripPointerCasts() != duplicate->stripPointerCasts() ||
      delta->getType() != call->getType())
    return false;
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  if (!parse(expanded, instructions, registerInfo, instructionInfo) ||
      instructions.size() != 1)
    return false;
  const MCInst &instruction = instructions.front();
  // LLVM 18's X86 parser records LOCK as prefix flag 0x10.
  constexpr unsigned lockPrefix = 0x10;
  if ((instruction.getFlags() != 0 &&
       instruction.getFlags() != lockPrefix) ||
      instructionInfo->getName(instruction.getOpcode()) !=
          "XADD" + std::to_string(bits) + "rm" ||
      instruction.getNumOperands() != 7 ||
      !instruction.getOperand(0).isReg() ||
      !instruction.getOperand(1).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(0).getReg())) !=
          scratch ||
      instruction.getOperand(0).getReg() !=
          instruction.getOperand(1).getReg() ||
      !instruction.getOperand(2).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(2).getReg())) !=
          "R11" ||
      !instruction.getOperand(3).isImm() ||
      instruction.getOperand(3).getImm() != 1 ||
      !instruction.getOperand(4).isReg() ||
      instruction.getOperand(4).getReg() != 0 ||
      !instruction.getOperand(5).isImm() ||
      instruction.getOperand(5).getImm() != 0 ||
      !instruction.getOperand(6).isReg())
    return false;
  bool gs = instruction.getOperand(6).getReg() != 0;
  if (gs && (StringRef(registerInfo->getName(
          instruction.getOperand(6).getReg())) != "GS" ||
      getKnownAlignment(memory, call->getModule()->getDataLayout(), call).value()
          < bits / 8))
    return false;
  if (liftedOpcode)
    *liftedOpcode = instructionInfo->getName(instruction.getOpcode()).str();
  IRBuilder<> builder(call);
  if (gs) {
    memory = gsCurrentCpuPointer(builder, memory);
    if (!memory) return false;
  }
  Value *old;
  if (bits == 16) {
    FunctionCallee effect = call->getModule()->getOrInsertFunction(
        "bpf_ebpfos_effect_atomic_fetch_add16",
        FunctionType::get(builder.getInt16Ty(),
                          {builder.getPtrTy(), builder.getInt32Ty(),
                           builder.getInt16Ty()}, false));
    describeAtomic16Effect(*call->getModule(), effect);
    old = builder.CreateCall(effect, {memory, builder.getInt32(2), delta});
  } else {
    old = builder.CreateAtomicRMW(
        AtomicRMWInst::Add, memory, delta, MaybeAlign(bits / 8),
        AtomicOrdering::SequentiallyConsistent);
  }
  call->replaceAllUsesWith(old);
  call->eraseFromParent();
  return true;
}

static bool liftXchg(CallBase *call, InlineAsm *assembly,
                     std::string *liftedOpcode = nullptr) {
  if (!isa<CallInst>(call)) return false;
  Type *type = call->getType();
  unsigned bits = type->isPointerTy() ? 64 :
      type->isIntegerTy() ? type->getIntegerBitWidth() : 0;
  if (bits != 32 && bits != 64) return false;
  std::vector<BoundOperand> operands;
  Value *memory = nullptr, *duplicate = nullptr, *replacement = nullptr;
  unsigned argument = 0, outputs = 0;
  unsigned memoryArgument = 0, duplicateArgument = 0;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{memory}" &&
           constraint.Codes.front() != "{cc}" &&
           constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}"))
        return false;
      continue;
    }
    if (constraint.isMultipleAlternative || constraint.Codes.size() != 1)
      return false;
    StringRef code = constraint.Codes.front();
    BoundOperand bound;
    if (constraint.Type == InlineAsm::isOutput) {
      if (outputs == 0 && !constraint.isIndirect && code == "r") {
        bound.reg = "R12";
        bound.text = bits == 32 ? "%r12d" : "%r12";
      } else if (outputs == 1 && constraint.isIndirect && code == "m" &&
                 argument < call->arg_size()) {
        memoryArgument = argument;
        memory = call->getArgOperand(argument++);
        bound.text = "(%r11)";
      } else {
        return false;
      }
      ++outputs;
    } else if (constraint.Type == InlineAsm::isInput) {
      if (argument >= call->arg_size()) return false;
      Value *value = call->getArgOperand(argument++);
      if (!constraint.isIndirect && code == "0" && !replacement) {
        replacement = value;
        bound.reg = "R12";
        bound.text = bits == 32 ? "%r12d" : "%r12";
      } else if (constraint.isIndirect && code == "m" && !duplicate) {
        duplicateArgument = argument - 1;
        duplicate = value;
        bound.text = "(%r11)";
      } else {
        return false;
      }
    } else {
      return false;
    }
    operands.push_back(std::move(bound));
  }
  if (outputs != 2 || operands.size() != 4 || !memory || !duplicate ||
      !replacement || argument != call->arg_size() ||
      !memory->getType()->isPointerTy() ||
      !duplicate->getType()->isPointerTy() ||
      memory->stripPointerCasts() != duplicate->stripPointerCasts() ||
      replacement->getType() != type ||
      call->getParamElementType(memoryArgument) != type ||
      call->getParamElementType(duplicateArgument) != type)
    return false;
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  if (!parse(expanded, instructions, registerInfo, instructionInfo) ||
      instructions.size() != 1)
    return false;
  const MCInst &instruction = instructions.front();
  constexpr unsigned lockPrefix = 0x10;
  if ((instruction.getFlags() != 0 &&
       instruction.getFlags() != lockPrefix) ||
      instructionInfo->getName(instruction.getOpcode()) !=
          "XCHG" + std::to_string(bits) + "rm" ||
      instruction.getNumOperands() != 7 ||
      !instruction.getOperand(0).isReg() ||
      !instruction.getOperand(1).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(0).getReg())) !=
          (bits == 32 ? "R12D" : "R12") ||
      instruction.getOperand(0).getReg() !=
          instruction.getOperand(1).getReg() ||
      !instruction.getOperand(2).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(2).getReg())) !=
          "R11" ||
      !instruction.getOperand(3).isImm() ||
      instruction.getOperand(3).getImm() != 1 ||
      !instruction.getOperand(4).isReg() ||
      instruction.getOperand(4).getReg() != 0 ||
      !instruction.getOperand(5).isImm() ||
      instruction.getOperand(5).getImm() != 0 ||
      !instruction.getOperand(6).isReg() ||
      instruction.getOperand(6).getReg() != 0)
    return false;
  if (liftedOpcode)
    *liftedOpcode = instructionInfo->getName(instruction.getOpcode()).str();
  IRBuilder<> builder(call);
  Value *old = builder.CreateAtomicRMW(
      AtomicRMWInst::Xchg, memory, replacement, MaybeAlign(bits / 8),
      AtomicOrdering::SequentiallyConsistent);
  call->replaceAllUsesWith(old);
  call->eraseFromParent();
  return true;
}

static bool liftMemoryRmw(CallBase *call, InlineAsm *assembly,
                          std::string *liftedOpcode = nullptr) {
  if (!isa<CallInst>(call) ||
      (!call->getType()->isVoidTy() && !call->getType()->isIntegerTy(8)))
    return false;
  std::vector<BoundOperand> operands;
  Value *memory = nullptr, *duplicate = nullptr, *source = nullptr;
  bool sourceImmediate = false, signFlag = false, zeroFlag = false;
  bool memoryClobber = false;
  unsigned argument = 0, outputs = 0;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{memory}" &&
           constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}" &&
           constraint.Codes.front() != "{cc}"))
        return false;
      memoryClobber |= constraint.Codes.front() == "{memory}";
      continue;
    }
    BoundOperand bound;
    if (constraint.Type == InlineAsm::isOutput) {
      if (!constraint.isIndirect && constraint.Codes.size() == 1 &&
          (constraint.Codes.front() == "{@ccs}" ||
           constraint.Codes.front() == "{@ccz}" ||
           constraint.Codes.front() == "{@cce}") && outputs == 1 &&
          call->getType()->isIntegerTy(8)) {
        signFlag = constraint.Codes.front() == "{@ccs}";
        zeroFlag = !signFlag;
        ++outputs;
        operands.push_back(std::move(bound));
        continue;
      }
      if (++outputs != 1 || !constraint.isIndirect ||
          constraint.Codes.size() != 1 || constraint.Codes.front() != "m" ||
          argument >= call->arg_size())
        return false;
      memory = call->getArgOperand(argument++);
      bound.text = "(%r11)";
    } else if (constraint.Type == InlineAsm::isInput) {
      if (argument >= call->arg_size()) return false;
      Value *value = call->getArgOperand(argument++);
      if (constraint.isIndirect && constraint.Codes.size() == 1 &&
          constraint.Codes.front() == "m" && !duplicate) {
        duplicate = value;
        bound.text = "(%r11)";
      } else if (!constraint.isIndirect && !source &&
                 value->getType()->isIntegerTy() &&
                 (value->getType()->getIntegerBitWidth() == 32 ||
                  value->getType()->getIntegerBitWidth() == 64) &&
                 ((constraint.Codes.size() == 2 &&
                   (((constraint.Codes[0] == "i" ||
                      constraint.Codes[0] == "e") &&
                     constraint.Codes[1] == "r") ||
                    (constraint.Codes[0] == "r" &&
                     (constraint.Codes[1] == "i" ||
                      constraint.Codes[1] == "e")))) ||
                  (constraint.Codes.size() == 1 &&
                   constraint.Codes.front() == "r"))) {
        source = value;
        auto *constant = dyn_cast<ConstantInt>(value);
        sourceImmediate = constraint.Codes.size() == 2 && constant &&
            (constant->getBitWidth() == 32 ||
             constant->getValue().isSignedIntN(32));
        if (sourceImmediate)
          bound.text = "$" + std::to_string(constant->getSExtValue());
        else {
          bound.reg = "NEW";
          bound.text = value->getType()->getIntegerBitWidth() == 32 ?
              "%r12d" : "%r12";
        }
      } else {
        return false;
      }
    } else {
      return false;
    }
    operands.push_back(std::move(bound));
  }
  if (outputs != (signFlag || zeroFlag ? 2U : 1U) ||
      (signFlag || zeroFlag) != call->getType()->isIntegerTy(8) ||
      (memoryClobber && !signFlag && !zeroFlag) ||
      !memory || !duplicate ||
      argument != call->arg_size() || !memory->getType()->isPointerTy() ||
      !duplicate->getType()->isPointerTy() ||
      memory->stripPointerCasts() != duplicate->stripPointerCasts())
    return false;
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  if (!parse(expanded, instructions, registerInfo, instructionInfo) ||
      instructions.size() != 1)
    return false;
  const MCInst &instruction = instructions.front();
  StringRef opcode = instructionInfo->getName(instruction.getOpcode());
  unsigned bits = opcode.contains("64") ? 64 : 32;
  bool increment = opcode == "INC" + std::to_string(bits) + "m";
  bool decrement = opcode == "DEC" + std::to_string(bits) + "m";
  bool add = opcode == "ADD" + std::to_string(bits) + "mr" ||
             opcode == "ADD" + std::to_string(bits) + "mi8" ||
             opcode == "ADD32mi" ||
             opcode == "ADD" + std::to_string(bits) + "mi32";
  bool sub = opcode == "SUB" + std::to_string(bits) + "mr" ||
             opcode == "SUB" + std::to_string(bits) + "mi8" ||
             opcode == "SUB32mi" ||
             opcode == "SUB" + std::to_string(bits) + "mi32";
  bool bitOr = opcode == "OR" + std::to_string(bits) + "mr" ||
               opcode == "OR" + std::to_string(bits) + "mi8" ||
               opcode == "OR32mi" ||
               opcode == "OR" + std::to_string(bits) + "mi32";
  bool binary = add || sub || bitOr;
  if (instruction.getFlags() || !(increment || decrement || binary) ||
      (source && !binary) ||
      instruction.getNumOperands() != (binary ? 6U : 5U) ||
      !instruction.getOperand(0).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(0).getReg())) !=
          "R11" ||
      !instruction.getOperand(1).isImm() ||
      instruction.getOperand(1).getImm() != 1 ||
      !instruction.getOperand(2).isReg() ||
      instruction.getOperand(2).getReg() != 0 ||
      !instruction.getOperand(3).isImm() ||
      instruction.getOperand(3).getImm() != 0 ||
      !instruction.getOperand(4).isReg())
    return false;
  bool gs = instruction.getOperand(4).getReg() != 0;
  if (gs && StringRef(registerInfo->getName(
          instruction.getOperand(4).getReg())) != "GS")
    return false;
  Value *memoryBase = memory->stripPointerCasts();
  while (auto *ge = dyn_cast<GEPOperator>(memoryBase))
    memoryBase = ge->getPointerOperand()->stripPointerCasts();
  if (gs && isa<GlobalVariable>(memoryBase) && (
      getKnownAlignment(memory, call->getModule()->getDataLayout(), call).value()
          < bits / 8))
    return false;
  if (binary) {
    const MCOperand &encoded = instruction.getOperand(5);
    if (encoded.isReg()) {
      if (!source || StringRef(registerInfo->getName(encoded.getReg())) !=
              (bits == 32 ? "R12D" : "R12") || sourceImmediate)
        return false;
    } else if (!encoded.isImm() || (source && !sourceImmediate)) {
      return false;
    }
  }
  if (liftedOpcode) *liftedOpcode = opcode.str();
  IRBuilder<> builder(call);
  if (gs) {
    memory = gsCurrentCpuPointer(builder, memory, false, true);
    if (!memory) return false;
  }
  if (memoryClobber) {
    FunctionType *barrierType = FunctionType::get(builder.getVoidTy(), false);
    builder.CreateCall(InlineAsm::get(barrierType, "", "~{memory}", true));
  }
  Type *integer = builder.getIntNTy(bits);
  Value *amount = builder.getIntN(bits, 1);
  if (binary) {
    if (instruction.getOperand(5).isImm())
      amount = builder.getIntN(bits, instruction.getOperand(5).getImm());
    else
      amount = builder.CreateZExtOrTrunc(source, integer);
  }
  Value *updated;
  if (gs) {
    Value *old = builder.CreateAtomicRMW(
        (decrement || sub) ? AtomicRMWInst::Sub : bitOr ? AtomicRMWInst::Or :
            AtomicRMWInst::Add, memory, amount,
        MaybeAlign(bits / 8), AtomicOrdering::SequentiallyConsistent);
    updated = (decrement || sub) ? builder.CreateSub(old, amount) :
              bitOr ? builder.CreateOr(old, amount) :
                      builder.CreateAdd(old, amount);
  } else {
    auto *old = builder.CreateLoad(integer, memory, true, "asm.old");
    old->setAlignment(Align(1));
    updated = decrement || sub ? builder.CreateSub(old, amount) :
              bitOr ? builder.CreateOr(old, amount) :
                      builder.CreateAdd(old, amount);
    auto *store = builder.CreateStore(updated, memory, true);
    store->setAlignment(Align(1));
  }
  if (memoryClobber) {
    FunctionType *barrierType = FunctionType::get(builder.getVoidTy(), false);
    builder.CreateCall(InlineAsm::get(barrierType, "", "~{memory}", true));
  }
  if (signFlag || zeroFlag) {
    Value *flag = signFlag ?
        builder.CreateICmpSLT(updated, builder.getIntN(bits, 0)) :
        builder.CreateICmpEQ(updated, builder.getIntN(bits, 0));
    call->replaceAllUsesWith(builder.CreateZExt(flag, builder.getInt8Ty()));
  }
  call->eraseFromParent();
  return true;
}

static bool liftMemoryMove(CallBase *call, InlineAsm *assembly,
                           std::string *liftedOpcode = nullptr) {
  if (!isa<CallInst>(call)) return false;
  bool returnsRegister = call->getType()->isIntegerTy(8) ||
                         call->getType()->isIntegerTy(16) ||
                         call->getType()->isIntegerTy(32) ||
                         call->getType()->isIntegerTy(64);
  if (!call->getType()->isVoidTy() && !returnsRegister) return false;
  std::vector<BoundOperand> operands;
  Value *memory = nullptr, *source = nullptr;
  SmallVector<unsigned, 2> memoryArguments;
  unsigned argument = 0;
  bool immediate = false, memoryClobber = false, outputRegister = false;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{memory}" &&
           constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}" &&
           constraint.Codes.front() != "{cc}"))
        return false;
      memoryClobber |= constraint.Codes.front() == "{memory}";
      continue;
    }
    if (constraint.isMultipleAlternative)
      return false;
    if (returnsRegister && constraint.Type == InlineAsm::isOutput &&
        !constraint.isIndirect && constraint.Codes.size() == 1 &&
        (constraint.Codes.front() == "r" || constraint.Codes.front() == "q")) {
      if (outputRegister || !operands.empty()) return false;
      outputRegister = true;
      operands.push_back({registerText(12, call->getType()->getIntegerBitWidth()),
                          "R12", nullptr});
      continue;
    }
    if (argument >= call->arg_size()) return false;
    Value *value = call->getArgOperand(argument++);
    BoundOperand bound;
    if (constraint.isIndirect && constraint.Codes.size() == 1 &&
        constraint.Codes.front() == "m" &&
        value->getType()->isPointerTy()) {
      if (memory && (!returnsRegister ||
                    memory->stripPointerCasts() != value->stripPointerCasts()))
        return false;
      memory = value;
      memoryArguments.push_back(argument - 1);
      bound.text = "(%r11)";
    } else if (returnsRegister && outputRegister &&
               constraint.Type == InlineAsm::isInput &&
               !constraint.isIndirect && constraint.Codes.size() == 1 &&
               constraint.Codes.front() == "0" && !source &&
               value->getType() == call->getType()) {
      source = value;
      bound = operands.front();
    } else if (returnsRegister && constraint.Type == InlineAsm::isInput &&
               !constraint.isIndirect && constraint.Codes.size() == 1 &&
               constraint.Codes.front() == "i" && isa<ConstantInt>(value) &&
               value->getType()->getIntegerBitWidth() <= 64) {
      // Alternatives can retain an immediate operand unused by the selected
      // instruction. Bind it too; MC operands decide which values are read.
      bound.text = "$" + std::to_string(cast<ConstantInt>(value)->getSExtValue());
    } else if (constraint.Type == InlineAsm::isInput &&
               !returnsRegister && !constraint.isIndirect && !source &&
               value->getType()->isIntegerTy() &&
               (value->getType()->getIntegerBitWidth() == 8 ||
                value->getType()->getIntegerBitWidth() == 16 ||
                value->getType()->getIntegerBitWidth() == 32 ||
                value->getType()->getIntegerBitWidth() == 64) &&
               ((constraint.Codes.size() == 1 &&
                 (constraint.Codes.front() == "r" ||
                  constraint.Codes.front() == "q" ||
                  constraint.Codes.front() == "i")) ||
                (constraint.Codes.size() == 2 &&
                 (constraint.Codes[0] == "r" || constraint.Codes[0] == "q") &&
                 constraint.Codes[1] == "i") ||
                (constraint.Codes.size() == 2 &&
                 constraint.Codes[0] == "i" &&
                 (constraint.Codes[1] == "r" || constraint.Codes[1] == "q")))) {
      source = value;
      immediate = isa<ConstantInt>(value) &&
          (constraint.Codes.front() == "i" || constraint.Codes.size() == 2);
      if (immediate)
        bound.text = "$" + std::to_string(cast<ConstantInt>(value)->getSExtValue());
      else {
        if (constraint.Codes.size() == 1 && constraint.Codes.front() == "i")
          return false;
        bound.text = registerText(12, value->getType()->getIntegerBitWidth());
      }
    } else {
      return false;
    }
    operands.push_back(std::move(bound));
  }
  if (!memory || argument != call->arg_size() ||
      (returnsRegister ? !outputRegister || !source :
                         operands.size() != (source ? 2U : 1U)))
    return false;
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  if (!parse(expanded, instructions, registerInfo, instructionInfo) ||
      instructions.size() != 1)
    return false;
  const MCInst &instruction = instructions.front();
  StringRef opcode = instructionInfo->getName(instruction.getOpcode());
  unsigned bits = opcode.starts_with("MOV8") ? 8 :
                  opcode.starts_with("MOV16") ? 16 :
                  opcode.starts_with("MOV32") ? 32 : 64;
  if (source && source->getType()->getIntegerBitWidth() != bits &&
      !(immediate && bits < 32 &&
        source->getType()->getIntegerBitWidth() > bits))
    return false; // Promoted byte/word immediates are truncated by MOV.
  if (returnsRegister)
    for (unsigned index : memoryArguments)
      if (call->getParamElementType(index) != call->getType()) return false;
  std::string stem = "MOV" + std::to_string(bits);
  if (instruction.getFlags() || instruction.getNumOperands() != 6 ||
      (opcode != stem + "mr" && opcode != stem + "mi" &&
       opcode != stem + "mi32") ||
      !instruction.getOperand(0).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(0).getReg())) !=
          "R11" ||
      !instruction.getOperand(1).isImm() ||
      instruction.getOperand(1).getImm() != 1 ||
      !instruction.getOperand(2).isReg() ||
      instruction.getOperand(2).getReg() != 0 ||
      !instruction.getOperand(3).isImm() ||
      instruction.getOperand(3).getImm() != 0 ||
      !instruction.getOperand(4).isReg())
    return false;
  bool gs = instruction.getOperand(4).getReg() != 0;
  if (gs && StringRef(registerInfo->getName(
          instruction.getOperand(4).getReg())) != "GS")
    return false;
  const MCOperand &encoded = instruction.getOperand(5);
  if (opcode == stem + "mr") {
    if (!source || immediate || !encoded.isReg() ||
        StringRef(registerInfo->getName(encoded.getReg())) !=
            (bits == 8 ? "R12B" : bits == 16 ? "R12W" :
             bits == 32 ? "R12D" : "R12"))
      return false;
  } else if (!encoded.isImm() || (source && !immediate && !returnsRegister)) {
    return false;
  }
  if (liftedOpcode) *liftedOpcode = opcode.str();
  IRBuilder<> builder(call);
  if (gs) {
    // A dynamic operand must retain ARG_PTR_TO_PERCPU_BTF_ID provenance.
    // Helper 154 checks that input; this lowering introduces no pointer cast.
    memory = gsCurrentCpuPointer(builder, memory, false, true);
    if (!memory) return false;
  }
  FunctionType *barrierType = FunctionType::get(builder.getVoidTy(), false);
  InlineAsm *barrier = InlineAsm::get(barrierType, "", "~{memory}", true);
  if (memoryClobber) builder.CreateCall(barrier);
  Value *value = encoded.isImm() ?
      static_cast<Value *>(builder.getIntN(bits, encoded.getImm())) : source;
  auto *store = builder.CreateStore(value, memory, true);
  store->setAlignment(Align(1));
  if (memoryClobber) builder.CreateCall(barrier);
  // A memory-destination MOV does not modify its source register. A tied
  // output therefore returns exactly its input, including for immediate MOVs.
  if (returnsRegister) call->replaceAllUsesWith(source);
  call->eraseFromParent();
  return true;
}

static bool liftMemoryLoad(CallBase *call, InlineAsm *assembly,
                           std::string *liftedOpcode = nullptr) {
  if (!isa<CallInst>(call) || !call->getType()->isIntegerTy() ||
      call->arg_size() != 1)
    return false;
  unsigned bits = call->getType()->getIntegerBitWidth();
  if (bits != 8 && bits != 16 && bits != 32 && bits != 64)
    return false;
  Value *memory = call->getArgOperand(0);
  if (!memory->getType()->isPointerTy()) return false;
  std::vector<BoundOperand> operands;
  unsigned outputs = 0, inputs = 0;
  bool symbolic = false;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{memory}" &&
           constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}" &&
           constraint.Codes.front() != "{cc}"))
        return false;
      continue;
    }
    if (constraint.isMultipleAlternative || constraint.Codes.size() != 1)
      return false;
    BoundOperand bound;
    if (constraint.Type == InlineAsm::isOutput && !constraint.isIndirect &&
        ++outputs == 1 &&
        (constraint.Codes.front() == "r" ||
         constraint.Codes.front() == "q")) {
      bound.reg = "R10";
      bound.text = bits == 8 ? "%r10b" : bits == 16 ? "%r10w" :
                   registerText(10, bits);
    } else if (constraint.Type == InlineAsm::isInput &&
               ++inputs == 1) {
      if (constraint.isIndirect && constraint.Codes.front() == "m") {
        bound.text = "(%r11)";
      } else if (!constraint.isIndirect && constraint.Codes.front() == "i" &&
                 isa<Constant>(memory)) {
        // Preserve an address immediate as an MC symbol, rather than
        // manufacturing a register input for the source's constraint.
        symbolic = true;
        bound.address = "__p_lifter_address";
        bound.text = "$" + bound.address;
      } else return false;
    } else {
      return false;
    }
    operands.push_back(std::move(bound));
  }
  if (outputs != 1 || inputs != 1 || operands.size() != 2) return false;
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  bool addressMatches = !symbolic;
  auto inspect = [&](const MCInst &inst, const MCInstrInfo &,
                     const MCRegisterInfo &, MCContext &,
                     const MCSubtargetInfo &, const Target &) {
    if (!symbolic || inst.getNumOperands() != 6 ||
        !inst.getOperand(4).isExpr()) return;
    auto *symbol = dyn_cast<MCSymbolRefExpr>(inst.getOperand(4).getExpr());
    addressMatches = symbol &&
        symbol->getSymbol().getName() == "__p_lifter_address";
  };
  if (!parse(expanded, instructions, registerInfo, instructionInfo, inspect) ||
      instructions.size() != 1)
    return false;
  const MCInst &instruction = instructions.front();
  if (instruction.getFlags() ||
      instructionInfo->getName(instruction.getOpcode()) !=
          "MOV" + std::to_string(bits) + "rm" ||
      instruction.getNumOperands() != 6 ||
      !instruction.getOperand(0).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(0).getReg())) !=
          (bits == 8 ? "R10B" : bits == 16 ? "R10W" :
           bits == 32 ? "R10D" : "R10") ||
      !instruction.getOperand(1).isReg() ||
      (symbolic ? instruction.getOperand(1).getReg() != 0 :
       StringRef(registerInfo->getName(instruction.getOperand(1).getReg())) != "R11") ||
      !instruction.getOperand(2).isImm() ||
      instruction.getOperand(2).getImm() != 1 ||
      !instruction.getOperand(3).isReg() ||
      instruction.getOperand(3).getReg() != 0 ||
      !addressMatches || (!symbolic &&
       (!instruction.getOperand(4).isImm() ||
        instruction.getOperand(4).getImm() != 0)) ||
      !instruction.getOperand(5).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(5).getReg())) !=
          "GS")
    return false;
  IRBuilder<> builder(call);
  memory = gsCurrentCpuPointer(builder, memory, true);
  if (!memory) return false;
  if (liftedOpcode)
    *liftedOpcode = instructionInfo->getName(instruction.getOpcode()).str();
  auto *value = builder.CreateLoad(call->getType(), memory, true);
  value->setAlignment(Align(1));
  call->replaceAllUsesWith(value);
  call->eraseFromParent();
  return true;
}

static bool liftMemoryBitTest(CallBase *call, InlineAsm *assembly,
                              std::string *liftedOpcode = nullptr) {
  if (!isa<CallInst>(call) || !call->getType()->isIntegerTy(8) ||
      call->arg_size() != 2) return false;
  std::vector<BoundOperand> operands;
  Value *memory = nullptr, *index = nullptr;
  bool output = false, memoryClobber = false;
  unsigned argument = 0;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.isMultipleAlternative || constraint.Codes.empty()) return false;
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{memory}" &&
           constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}" &&
           constraint.Codes.front() != "{cc}")) return false;
      memoryClobber |= constraint.Codes.front() == "{memory}";
      continue;
    }
    BoundOperand bound;
    if (constraint.Type == InlineAsm::isOutput && !constraint.isIndirect &&
        !output && constraint.Codes.size() == 1 &&
        constraint.Codes.front() == "{@ccc}") {
      output = true;
    } else if (constraint.Type == InlineAsm::isInput && constraint.isIndirect &&
               !memory && constraint.Codes.size() == 1 &&
               constraint.Codes.front() == "m" && argument < call->arg_size()) {
      memory = call->getArgOperand(argument++);
      if (!memory->getType()->isPointerTy()) return false;
      bound.text = "(%r11)";
    } else if (constraint.Type == InlineAsm::isInput && !constraint.isIndirect &&
               !index && argument < call->arg_size()) {
      index = call->getArgOperand(argument++);
      if (!index->getType()->isIntegerTy(32) &&
          !index->getType()->isIntegerTy(64)) return false;
      bool registerAllowed = false, immediateAllowed = false;
      auto *constant = dyn_cast<ConstantInt>(index);
      for (const std::string &code : constraint.Codes) {
        if (code == "r") registerAllowed = true;
        else if (code == "I")
          immediateAllowed |= constant && constant->getValue().ule(31);
        else if (code == "i") immediateAllowed |= constant != nullptr;
        else return false;
      }
      if (immediateAllowed) bound.text = "$" + std::to_string(constant->getSExtValue());
      else if (registerAllowed) {
        bound.reg = "R12";
        bound.text = registerText(12, index->getType()->getIntegerBitWidth());
      } else return false;
    } else return false;
    operands.push_back(std::move(bound));
  }
  if (!output || !memory || !index || argument != call->arg_size()) return false;
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  if (!parse(expanded, instructions, registerInfo, instructionInfo, {}, true) ||
      instructions.size() != 1) return false;
  const MCInst &instruction = instructions.front();
  StringRef opcode = instructionInfo->getName(instruction.getOpcode());
  unsigned bits = opcode == "BT64mr" || opcode == "BT64mi8" ? 64 :
                  opcode == "BT32mr" || opcode == "BT32mi8" ? 32 : 0;
  if (!bits || instruction.getFlags() || instruction.getNumOperands() != 6 ||
      !instruction.getOperand(0).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(0).getReg())) != "R11" ||
      !instruction.getOperand(1).isImm() || instruction.getOperand(1).getImm() != 1 ||
      !instruction.getOperand(2).isReg() || instruction.getOperand(2).getReg() ||
      !instruction.getOperand(3).isImm() || instruction.getOperand(3).getImm() ||
      !instruction.getOperand(4).isReg() || instruction.getOperand(4).getReg())
    return false;
  const MCOperand &encoded = instruction.getOperand(5);
  if (encoded.isReg()) {
    if (StringRef(registerInfo->getName(encoded.getReg())) !=
        (bits == 64 ? "R12" : "R12D")) return false;
  } else if (!encoded.isImm()) return false;
  IRBuilder<> builder(call);
  Type *integer = builder.getIntNTy(bits);
  Value *bit;
  if (encoded.isImm()) {
    // Immediate BT uses only the low index bits within this word. Register
    // BT addresses a signed bit-string offset, which can span several words.
    bit = ConstantInt::get(integer, encoded.getImm() & (bits - 1));
  } else {
    bit = builder.CreateZExtOrTrunc(index, integer);
    Value *offset = builder.CreateAShr(bit, ConstantInt::get(integer, bits == 64 ? 6 : 5));
    memory = builder.CreateGEP(integer, memory, builder.CreateSExt(offset, builder.getInt64Ty()));
    bit = builder.CreateAnd(bit, ConstantInt::get(integer, bits - 1));
  }
  auto barrier = [&] {
    if (memoryClobber)
      builder.CreateCall(InlineAsm::get(FunctionType::get(builder.getVoidTy(), false),
                                       "", "~{memory}", true));
  };
  barrier();
  auto *word = builder.CreateAlignedLoad(integer, memory, Align(1));
  word->setVolatile(assembly->hasSideEffects());
  Value *flag = builder.CreateTrunc(builder.CreateLShr(word, bit), builder.getInt1Ty());
  barrier();
  call->replaceAllUsesWith(builder.CreateZExt(flag, call->getType()));
  if (liftedOpcode) *liftedOpcode = opcode.str();
  call->eraseFromParent();
  return true;
}

// PAUSE is a spin-wait hint, not a memory-ordering instruction. Retain its
// compiler side effect, without an opaque native call in a resumable loop.
static bool liftPause(CallBase *call, InlineAsm *assembly) {
  if (!isa<CallInst>(call) || !call->getType()->isVoidTy() ||
      !call->arg_empty()) return false;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type != InlineAsm::isClobber || constraint.Codes.size() != 1)
      return false;
    StringRef code = constraint.Codes.front();
    if (code != "{memory}" && code != "{dirflag}" && code != "{fpsr}" &&
        code != "{flags}" && code != "{cc}") return false;
  }
  std::string expanded;
  if (!expand(assembly->getAsmString(), {}, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  if (!parse(expanded, instructions, registers, opcodes, {}, true) ||
      instructions.empty()) return false;
  for (const MCInst &instruction : instructions)
    if (opcodes->getName(instruction.getOpcode()) != "PAUSE" ||
        instruction.getFlags() || instruction.getNumOperands()) return false;
  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  builder.CreateCall(InlineAsm::get(FunctionType::get(builder.getVoidTy(), false),
                                   "", "~{memory}", true));
  call->eraseFromParent();
  return true;
}

static bool lift(CallBase *call, InlineAsm *assembly) {
  if (liftPause(call, assembly)) return true;
  if (liftUserRead(call, assembly)) return true;
  if (liftDeadLea(call, assembly)) return true;
  if (liftWideMultiply(call, assembly)) return true;
  if (liftWideDivide(call, assembly)) return true;
  if (liftCmpxchg(call, assembly)) return true;
  if (liftXchg(call, assembly)) return true;
  if (liftXadd(call, assembly)) return true;
  if (liftMemoryRmw(call, assembly)) return true;
  if (liftMemoryMove(call, assembly)) return true;
  if (liftMemoryLoad(call, assembly)) return true;
  if (liftMemoryBitTest(call, assembly)) return true;
  std::vector<BoundOperand> operands;
  std::map<std::string, Value *> registers;
  if (!bindOperands(*assembly, *call, operands, registers, true)) return false;
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  if (!parse(expanded, instructions, registerInfo, instructionInfo)) return false;
  // Validate the whole stream before mutating IR. Only bound registers may
  // participate; unsupported opcodes leave the original call untouched.
  std::set<std::string> initialized;
  for (const auto &[reg, value] : registers)
    if (value) initialized.insert(reg);
  bool carryReady = false;
  for (const MCInst &instruction : instructions) {
    StringRef opcode = instructionInfo->getName(instruction.getOpcode());
    if (!supported(opcode, instruction)) return false;
    // A volatile register MOV has no memory, flag or trapping effect.
    // Keep other side-effecting instruction streams for their own lowering.
    if (assembly->hasSideEffects() && !opcode.starts_with("MOV")) return false;
    if (opcode.starts_with("ADC") && !carryReady) return false;
    for (const MCOperand &operand : instruction)
      if (operand.isReg() &&
          registerKey(registerInfo->getName(operand.getReg())).empty())
        return false;
    for (unsigned i = 1; i < instruction.getNumOperands(); ++i) {
      const MCOperand &operand = instruction.getOperand(i);
      if (operand.isReg() && !initialized.count(
          registerKey(registerInfo->getName(operand.getReg()))))
        return false;
    }
    initialized.insert(registerKey(
        registerInfo->getName(instruction.getOperand(0).getReg())));
    if (opcode.starts_with("ADD") || opcode.starts_with("SUB") ||
        opcode.starts_with("ADC") || opcode.starts_with("AND") ||
        opcode.starts_with("OR") || opcode.starts_with("XOR"))
      carryReady = true;
    else if (!opcode.starts_with("MOV") && !opcode.starts_with("NOT"))
      carryReady = false;
  }
  if (!initialized.count(operands.front().reg)) return false;
  IRBuilder<> builder(call);
  auto read = [&](const MCOperand &operand, unsigned bits) -> Value * {
    if (operand.isImm())
      return ConstantInt::get(builder.getIntNTy(bits), operand.getImm());
    std::string key = registerKey(registerInfo->getName(operand.getReg()));
    Value *value = registers[key];
    if (!value) return nullptr;
    if (value->getType()->getIntegerBitWidth() > bits)
      return builder.CreateTrunc(value, builder.getIntNTy(bits));
    if (value->getType()->getIntegerBitWidth() < bits)
      return builder.CreateZExt(value, builder.getIntNTy(bits));
    return value;
  };
  Value *carry = builder.getFalse();
  for (const MCInst &instruction : instructions) {
    StringRef opcode = instructionInfo->getName(instruction.getOpcode());
    unsigned bits = opcode.contains("64") ? 64 : 32;
    Value *left = nullptr, *right = nullptr, *result = nullptr;
    if (opcode.starts_with("MOV") || opcode.starts_with("NOT") ||
        opcode.starts_with("BSF") ||
        opcode.starts_with("BSR") || opcode.starts_with("TZCNT") ||
        opcode.starts_with("LZCNT")) {
      right = read(instruction.getOperand(1), bits);
      if (!right) return false;
      if (opcode.starts_with("MOV")) result = right;
      else if (opcode.starts_with("NOT")) result = builder.CreateNot(right);
      else if (opcode.starts_with("TZCNT"))
        result = trailingCount(builder, right);
      else if (opcode.starts_with("LZCNT"))
        result = leadingCount(builder, right);
      else {
        Value *index = bitIndex(builder, right, opcode.starts_with("BSF"));
        Value *old = read(instruction.getOperand(0), bits);
        result = builder.CreateSelect(builder.CreateICmpEQ(
            right, builder.getIntN(bits, 0)),
            old ? old : builder.getIntN(bits, 0), index);
      }
    } else {
      left = read(instruction.getOperand(1), bits);
      right = read(instruction.getOperand(2), bits);
      if (!left || !right) return false;
      if (opcode.starts_with("ADD") || opcode.starts_with("ADC")) {
        Value *base = builder.CreateAdd(left, right);
        result = opcode.starts_with("ADC") ?
            builder.CreateAdd(base, builder.CreateZExt(carry, left->getType())) :
            base;
        Value *overflow = builder.CreateICmpULT(base, left);
        carry = opcode.starts_with("ADC") ?
            builder.CreateOr(overflow, builder.CreateICmpULT(result, base)) :
            overflow;
      } else if (opcode.starts_with("SUB")) {
        result = builder.CreateSub(left, right);
        carry = builder.CreateICmpULT(left, right);
      } else if (opcode.starts_with("AND")) {
        result = builder.CreateAnd(left, right);
        carry = builder.getFalse();
      } else if (opcode.starts_with("OR")) {
        result = builder.CreateOr(left, right);
        carry = builder.getFalse();
      } else if (opcode.starts_with("XOR")) {
        result = builder.CreateXor(left, right);
        carry = builder.getFalse();
      }
      else {
        Value *shift = builder.CreateAnd(right, builder.getIntN(bits, bits - 1));
        if (opcode.starts_with("SHL")) result = builder.CreateShl(left, shift);
        else if (opcode.starts_with("SHR")) result = builder.CreateLShr(left, shift);
        else result = builder.CreateAShr(left, shift);
      }
    }
    std::string destination = registerKey(
        registerInfo->getName(instruction.getOperand(0).getReg()));
    registers[destination] = result;
  }
  Value *result = registers[operands.front().reg];
  if (!result) return false;
  if (result->getType() != call->getType())
    result = builder.CreateZExtOrTrunc(result, call->getType());
  call->replaceAllUsesWith(result);
  call->eraseFromParent();
  return true;
}
} // namespace asm_lifter
