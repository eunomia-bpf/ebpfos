// SPDX-License-Identifier: GPL-2.0-only
#pragma once

#include "../idioms/x86_locked_effects.h"
#include "../idioms/x86_local_effects.h"
#include "../idioms/percpu_effects.h"
#include "../idioms/wide_divide.h"
#include "asm_immediate_constraints.h"

#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/MapVector.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Intrinsics.h"
#include "llvm/IR/IntrinsicInst.h"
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
#include "llvm/MC/MCSection.h"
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
#include <optional>
#include <set>
#include <string>
#include <vector>

namespace asm_lifter {
using namespace llvm;

// Whole-function object lifting shares this translator's MC and IR utilities.
// The implementation is in asm_function_lifter.h; no assembler text matcher
// or per-function replacement is involved. Registers name the caller ABI.
struct FunctionRegisterABI {
  std::vector<std::string> inputs;
  std::vector<std::string> outputs;
  std::set<unsigned> zeroHighInputs; // proven from original MC caller instructions
  std::set<unsigned> encodingInputs; // constant template operands, not machine-register inputs
  // One inline helper has one source site. Specialize only integer inputs
  // whose values are constants at that site; file-function ABIs stay generic.
  std::map<unsigned, ConstantInt *> constantInputs;
  // Entry facts for variants rebound only to their proved direct C calls.
  std::map<unsigned, ConstantRange> inputRanges;
  std::map<unsigned,unsigned> conditionOutputs; // LLVM flag-output constraint -> x86 condition code
  // Synthetic inline exits only: results proved unobserved by the source CFG.
  // Whole-function ABIs retain every output on every return.
  std::map<uint64_t,std::set<unsigned>> unusedExitOutputs;
  bool directionFlagClear=false; // System V C ABI; raw register callers must bind it.
};

struct RecordingStreamer final : MCStreamer {
  SmallVector<MCInst> instructions;
  unsigned sectionSwitches = 0;
  bool emittedData = false;
  bool instructionMetadataValid = true;
  std::function<void(const MCInst &, const MCSubtargetInfo &)> inspect;
  explicit RecordingStreamer(MCContext &context) : MCStreamer(context) {}
  bool emitSymbolAttribute(MCSymbol *, MCSymbolAttr) override { return true; }
  void emitCommonSymbol(MCSymbol *, uint64_t, Align) override {instructionMetadataValid=false;}
  void emitZerofill(MCSection *, MCSymbol *, uint64_t, Align, SMLoc) override {instructionMetadataValid=false;}
  void emitBytes(StringRef) override { emittedData = true; instructionMetadataValid=false; }
  void emitValueImpl(const MCExpr *, unsigned size, SMLoc = SMLoc()) override {
    emittedData = true;
    instructionMetadataValid &= getCurrentSectionOnly() &&
        getCurrentSectionOnly()->getName()==".smp_locks" && size==4;
  }
  void switchSection(MCSection *section, const MCExpr *subsection = nullptr) override {
    ++sectionSwitches;
    instructionMetadataValid &= section->getName()==".text" || section->getName()==".smp_locks";
    MCStreamer::switchSection(section, subsection);
  }
  void emitInstruction(const MCInst &instruction,
                       const MCSubtargetInfo &subtarget) override {
    instructions.push_back(instruction);
    instructionMetadataValid &= getCurrentSectionOnly() && getCurrentSectionOnly()->getName()==".text";
    if (inspect) inspect(instruction, subtarget);
  }
};

struct BoundOperand {
  std::string text;
  std::string reg;
  Value *value = nullptr;
  std::string address;
  bool label = false;
};

// LLVM accepts synonymous x86 condition names in flag-output constraints.
// Normalize the constraint, never the assembly text or decoded instruction.
static StringRef canonicalFlagConstraint(StringRef code) {
  if (code=="{@cce}") return "{@ccz}";
  if (code=="{@ccne}") return "{@ccnz}";
  if (code=="{@ccb}" || code=="{@ccnae}") return "{@ccc}";
  if (code=="{@ccae}" || code=="{@ccnb}") return "{@ccnc}";
  return code;
}


static std::string registerText(unsigned number, unsigned bits) {
  static const char *legacy[][4] = {
      {"al","ax","eax","rax"}, {"cl","cx","ecx","rcx"},
      {"dl","dx","edx","rdx"}, {"bl","bx","ebx","rbx"},
      {"spl","sp","esp","rsp"}, {"bpl","bp","ebp","rbp"},
      {"sil","si","esi","rsi"}, {"dil","di","edi","rdi"}};
  if (number<8) return "%"+std::string(legacy[number][bits==8?0:bits==16?1:bits==32?2:3]);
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
    StringRef code = canonicalFlagConstraint(constraint.Codes.front());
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
  if ((!allowDirectives && (body.contains('.') || body.contains('\\'))) ||
      (body.contains('%') && body.contains("$${")))
    return false; // Metadata sections, labels and macro escapes belong upstream.
  for (size_t i = 0; i < body.size();) {
    if (body[i] != '$') { expanded += body[i++]; continue; }
    if (i + 1 < body.size() && body[i + 1] == '$') {
      expanded += '$'; i += 2; continue;
    }
    if (i + 1 < body.size() && body[i+1]=='|') {
      expanded += body[i+1];i+=2;continue;
    }
    if (body.substr(i).starts_with("${:uid}")) {
      // Each template is assembled in a separate MCContext.
      expanded += '0'; i += 7; continue;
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
    if (operand.label) {
      if (modifier && modifier!='l') return false;
      expanded+=operand.text;i=end;continue;
    }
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
      if (operand.reg.empty() && !operand.text.empty() && operand.text[0]=='$' &&
          (modifier=='b' || modifier=='w' || modifier=='k' || modifier=='q' || modifier=='a')) {
        expanded += modifier=='a'?operand.text.substr(1):operand.text;
        i=end;continue;
      }
      if (operand.reg.empty() || (modifier != 'q' && modifier != 'k' &&
          modifier != 'w' && modifier != 'b'))
        return false;
      std::optional<unsigned> number;
      for (unsigned bank=0;bank<16;++bank) for (unsigned width:{8U,16U,32U,64U})
        if (operand.text==registerText(bank,width)) number=bank;
      if (!number) return false;
      expanded += registerText(*number, modifier == 'q' ? 64 : modifier == 'k' ? 32 : modifier == 'w' ? 16 : 8);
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

// MC emits a separately written LOCK prefix as its own MCInst. It belongs
// to the following instruction; joining this pair never erases another
// instruction or an existing prefix.
inline void joinSingleLockPrefix(SmallVectorImpl<MCInst> &instructions,
                                 const MCInstrInfo &opcodes) {
  if (instructions.size()==2 &&
      opcodes.getName(instructions.front().getOpcode())=="LOCK_PREFIX" &&
      !instructions.front().getFlags() && !instructions.front().getNumOperands() &&
      !instructions.back().getFlags()) {
    instructions.back().setFlags(0x10);
    instructions.erase(instructions.begin());
  }
}

static bool parse(StringRef text, SmallVectorImpl<MCInst> &instructions,
                  std::unique_ptr<MCRegisterInfo> &registerInfo,
                  std::unique_ptr<MCInstrInfo> &instructionInfo,
                  ParsedInstructionObserver inspect = {}, bool instructionsOnly = false,
                  bool lockMetadataOnly = false) {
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
      (lockMetadataOnly && !streamer.instructionMetadataValid) ||
      (instructionsOnly &&
       (streamer.sectionSwitches > 1 || streamer.emittedData))) return false;
  joinSingleLockPrefix(streamer.instructions, *instructionInfo);
  instructions.append(streamer.instructions.begin(), streamer.instructions.end());
  return true;
}

// The same decoded RFLAGS read serves source effects and IR KOperations.
// The observer may additionally bind an existing stock instruction recipe.
inline bool flagsSnapshot(StringRef assembly,ParsedInstructionObserver inspect={}) {
  BoundOperand output{"%r11", "R11", nullptr};
  std::string expanded;
  if (!expand(assembly, {output}, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  return parse(expanded, instructions, registers, opcodes, inspect, true) &&
      instructions.size() == 2 &&
      opcodes->getName(instructions[0].getOpcode()) == "PUSHF64" &&
      !instructions[0].getFlags() && !instructions[0].getNumOperands() &&
      opcodes->getName(instructions[1].getOpcode()) == "POP64r" &&
      !instructions[1].getFlags() && instructions[1].getNumOperands() == 1 &&
      instructions[1].getOperand(0).isReg() &&
      StringRef(registers->getName(instructions[1].getOperand(0).getReg())) == "R11";
}

// Shared source/IR recognition of a single operand-free IRQ-state instruction.
// MC decides the opcode and rejects data, prefixes and extra instructions.
inline std::optional<bool> irqState(StringRef assembly) {
  std::string expanded;
  if (!expand(assembly, {}, expanded)) return {};
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  if (!parse(expanded, instructions, registers, opcodes, {}, true) ||
      instructions.size() != 1 || instructions[0].getFlags() ||
      instructions[0].getNumOperands()) return {};
  auto opcode = opcodes->getName(instructions[0].getOpcode());
  if (opcode == "CLI") return true;
  if (opcode == "STI") return false;
  return {};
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
  // Retain the decoded instruction's integer semantics for source progress
  // proofs. The existing zero-count pass expands this before BPF codegen.
  return builder.CreateIntrinsic(Intrinsic::cttz, {input->getType()},
                                  {input, builder.getFalse()});
}

static Value *leadingCount(IRBuilder<> &builder, Value *input) {
  unsigned bits = input->getType()->getIntegerBitWidth();
  Value *filled = input;
  for (unsigned shift = 1; shift < bits; shift *= 2)
    filled = builder.CreateOr(filled, builder.CreateLShr(filled, shift));
  return builder.CreateSub(builder.getIntN(bits, bits),
                           populationCount(builder, filled));
}

// Resolve the selected original Linux CPU object. An unlocked memory RMW needs
// its single-instruction KOperation; neither a split load/store nor a LOCK
// operation has the original local-interruption/remote-CPU semantics.
static Value *gsCurrentCpuPointer(IRBuilder<> &builder, Value *address,
                                 unsigned bits, x86_effects::CpuAccess access) {
  return x86_effects::cpuStorageAddress(builder, address, bits, access);
}

// All continuations must reach an observed source access before an exit,
// throwing/non-returning operation or unchecked cycle. Postdominance alone
// would also accept a path which loops forever without making the access.
static bool guaranteedFollowingAccess(CallBase *site,
    const SmallPtrSetImpl<Instruction *> &accesses, bool unchangedMemory=false) {
  auto *assembly = dyn_cast<InlineAsm>(site->getCalledOperand());
  if (site->doesNotReturn() || (assembly && assembly->canThrow())) return false;
  DenseMap<BasicBlock *, unsigned> state;
  std::function<bool(Instruction *)> reachesAccess;
  std::function<bool(BasicBlock *)> visit = [&](BasicBlock *block) {
    auto found = state.find(block);
    if (found != state.end()) return found->second == 2;
    state[block] = 1;
    bool result = reachesAccess(&block->front());
    state[block] = result ? 2 : 3;
    return result;
  };
  reachesAccess = [&](Instruction *first) {
    for (Instruction *next = first; next; next = next->getNextNode()) {
      if (accesses.contains(next)) return true;
      // A later read cannot establish initialized neighboring bytes if an
      // intervening write might have supplied their contents.
      if (unchangedMemory && next->mayWriteToMemory()) {
        auto *call = dyn_cast<CallBase>(next);
        if (!call || !call->onlyAccessesInaccessibleMemory()) return false;
      }
      if (isa<BranchInst>(next) || isa<SwitchInst>(next)) {
        for (BasicBlock *successor : successors(next->getParent()))
          if (!visit(successor)) return false;
        return true;
      }
      if (!isGuaranteedToTransferExecutionToSuccessor(next)) return false;
    }
    return false;
  };
  return reachesAccess(site->getNextNode());
}

// An executed LLVM memory access already requires its declared alignment.
// Transfer it only between proved offsets of the identical SSA base;
// this adds no contract to the function's callers or to another control path.
static Align sourceMemoryAlignment(Value *pointer, CallBase *site,
                                   unsigned required) {
  const DataLayout &layout = site->getModule()->getDataLayout();
  Align known = getKnownAlignment(pointer, layout, site);
  if (known.value() >= required) return known;
  unsigned addressSpace = pointer->getType()->getPointerAddressSpace();
  unsigned width = layout.getIndexSizeInBits(addressSpace);
  if (width > 64) return known;
  APInt offset(width, 0);
  // Alignment is an address residue, including when a plain GEP wraps.
  // Stripping constant offsets does not need the optional inbounds promise;
  // the original access still supplies the alignment and path obligation.
  Value *base = pointer->stripAndAccumulateConstantOffsets(layout, offset, true);
  DominatorTree dominators(*site->getFunction());
  // A later access in this block also constrains every defined execution of
  // the source instruction, provided nothing can leave or stop the block
  // first. The later graph check also requires a finite path to an access;
  // postdominance alone cannot exclude a path that loops forever.
  SmallPtrSet<Instruction *, 16> following;
  auto *assembly = dyn_cast<InlineAsm>(site->getCalledOperand());
  if (!site->doesNotReturn() && (!assembly || !assembly->canThrow()))
    for (Instruction *next = site->getNextNode(); next;
         next = next->getNextNode()) {
      // Reaching the access is enough. In particular a volatile store may
      // stop execution, so its alignment constrains this site but nothing
      // after that store does.
      following.insert(next);
      if (!isGuaranteedToTransferExecutionToSuccessor(next)) break;
    }
  SmallPtrSet<BasicBlock *, 32> established;
  SmallPtrSet<Instruction *, 32> establishesAlignment;
  for (Instruction &instruction : instructions(*site->getFunction())) {
    Value *access = nullptr;
    Value *second = nullptr;
    Align alignment(1);
    Align secondAlignment(1);
    if (auto *load = dyn_cast<LoadInst>(&instruction)) {
      access = load->getPointerOperand(); alignment = load->getAlign();
    } else if (auto *store = dyn_cast<StoreInst>(&instruction)) {
      access = store->getPointerOperand(); alignment = store->getAlign();
    } else if (auto *atomic = dyn_cast<AtomicRMWInst>(&instruction)) {
      access = atomic->getPointerOperand(); alignment = atomic->getAlign();
    } else if (auto *compare = dyn_cast<AtomicCmpXchgInst>(&instruction)) {
      access = compare->getPointerOperand(); alignment = compare->getAlign();
    } else if (auto *memory = dyn_cast<MemIntrinsic>(&instruction)) {
      // An empty copy/fill makes no access and supplies no alignment fact.
      auto *length = dyn_cast<ConstantInt>(memory->getLength());
      if (!length || length->isZero()) continue;
      access = memory->getDest(); alignment = memory->getDestAlign().valueOrOne();
      if (auto *copy = dyn_cast<MemTransferInst>(memory)) {
        second = copy->getSource(); secondAlignment = copy->getSourceAlign().valueOrOne();
      }
    }
    Align fact(1);
    auto observe = [&](Value *address, Align requiredAlignment) {
      if (!address || requiredAlignment <= fact) return;
      DenseMap<Value *, Align> cache;
      std::function<Align(Value *)> prove = [&](Value *address) -> Align {
        address = address->stripPointerCasts();
        if (auto saved = cache.find(address); saved != cache.end()) return saved->second;
        auto calculate = [&]() -> Align {
          if (address->getType()->getPointerAddressSpace() != addressSpace) return Align(1);
          APInt accessOffset(width, 0);
          if (address->stripAndAccumulateConstantOffsets(layout, accessOffset, true) == base)
            return commonAlignment(requiredAlignment, (offset - accessOffset).getZExtValue());
          if (auto *choice = dyn_cast<SelectInst>(address))
            return std::min(prove(choice->getTrueValue()), prove(choice->getFalseValue()));
          // A variable offset divisible by the required alignment preserves
          // the same residue. Cap the inferred fact at 'required'; a multiple
          // of eight cannot establish sixteen-byte alignment.
          if (requiredAlignment.value() < required) return Align(1);
          Value *current = address;
          APInt constantOffset(width, 0);
          while (auto *gep = dyn_cast<GEPOperator>(current)) {
            MapVector<Value *, APInt> variables;
            APInt part(width, 0);
            if (!gep->collectOffset(layout, width, variables, part)) return Align(1);
            for (const auto &variable : variables) {
              unsigned zeros = variable.second.countTrailingZeros();
              if (zeros < Log2_64(required))
                zeros += computeKnownBits(variable.first, layout, 0, nullptr,
                                          &instruction, &dominators).countMinTrailingZeros();
              if (zeros < Log2_64(required)) return Align(1);
            }
            constantOffset += part;
            current = gep->getPointerOperand()->stripPointerCasts();
            if (current == base)
              return (offset - constantOffset).urem(required) == 0 ? Align(required) : Align(1);
          }
          return Align(1);
        };
        Align result = calculate();
        cache.insert({address, result});
        return result;
      };
      Align proved = prove(address);
      if (proved > fact) fact = proved;
    };
    observe(access, alignment); observe(second, secondAlignment);
    if (fact.value() >= required) {
      established.insert(instruction.getParent());
      establishesAlignment.insert(&instruction);
    }
    if ((dominators.dominates(&instruction, site) ||
         following.contains(&instruction)) && fact > known) known = fact;
    if (known.value() >= required) return known;
  }
  // Follow entry paths that have not established alignment. An access stops
  // such a path; a join is proved only if no unchecked path can reach it.
  // This also handles loops: a backedge access cannot justify an unchecked
  // first iteration, but an established entry fact survives later iterations.
  BasicBlock *entry = &site->getFunction()->getEntryBlock();
  SmallPtrSet<BasicBlock *, 32> unchecked;
  SmallVector<BasicBlock *, 32> work{entry};
  unchecked.insert(entry);
  while (!work.empty()) {
    BasicBlock *block = work.pop_back_val();
    if (established.contains(block)) continue;
    for (BasicBlock *successor : successors(block))
      if (unchecked.insert(successor).second) work.push_back(successor);
  }
  BasicBlock *block = site->getParent();
  if (dominators.isReachableFromEntry(block) && !unchecked.contains(block))
    return Align(required);
  if (guaranteedFollowingAccess(site, establishesAlignment)) return Align(required);
  return known;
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

  IRBuilder<> wordBuilder(call);
  wordBuilder.SetCurrentDebugLocation(call->getDebugLoc());
  if (Value *words = x86_effects::divideWideByWord(wordBuilder,
      call->getArgOperand(0), call->getArgOperand(1),
      call->getArgOperand(2), resultType)) {
    errs() << "U_DIV64_WORD_LIMBS\t" << call->getFunction()->getName() << '\n';
    call->replaceAllUsesWith(words);
    call->eraseFromParent();
    return true;
  }

  // Build a private subprogram instead of changing the caller's CFG while
  // the outer lowering pass is iterating that caller's instructions.
  auto *type = FunctionType::get(Type::getInt64Ty(call->getContext()),
      {Type::getInt64Ty(call->getContext()), Type::getInt64Ty(call->getContext()),
       Type::getInt64Ty(call->getContext()), PointerType::getUnqual(call->getContext())},
      false);
  Function *helper = Function::Create(type, GlobalValue::PrivateLinkage,
                                      "p.lift.div64", call->getModule());
  BasicBlock *before = BasicBlock::Create(call->getContext(), "div.entry", helper);
  BasicBlock *word = BasicBlock::Create(call->getContext(), "div.word", helper);
  BasicBlock *loop = BasicBlock::Create(call->getContext(), "div.loop", helper);
  BasicBlock *after = BasicBlock::Create(call->getContext(), "div.exit", helper);
  IRBuilder<> builder(loop);
  auto helperArgs = helper->arg_begin();
  Value *divisor = &*helperArgs++;
  Value *low = &*helperArgs++;
  Value *high = &*helperArgs++;
  Value *remainderOut = &*helperArgs;
  // A zero high half is an ordinary word divide. Keep the nonzero guard:
  // neither a zero divisor nor a wide dividend may enter this fast path.
  // Both quotient and remainder stay exact, and the complete restoring
  // divider below remains the fallback for every other input.
  IRBuilder<> entryBuilder(before);
  // Guard and arithmetic must observe one coherent choice for undef inputs.
  divisor = entryBuilder.CreateFreeze(divisor);
  low = entryBuilder.CreateFreeze(low);
  high = entryBuilder.CreateFreeze(high);
  entryBuilder.CreateCondBr(entryBuilder.CreateAnd(
      entryBuilder.CreateICmpEQ(high, entryBuilder.getInt64(0)),
      entryBuilder.CreateICmpNE(divisor, entryBuilder.getInt64(0))), word, loop);
  IRBuilder<> wordResult(word);
  Value *wordQuotient = wordResult.CreateUDiv(low, divisor);
  wordResult.CreateStore(wordResult.CreateURem(low, divisor), remainderOut);
  wordResult.CreateRet(wordQuotient);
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

// Query the same decoded scalar memory operand before instruction lowering.
// CMPXCHG's desired operand is the new word only on its successful edge.
// XADD's delta is not a new-word value. Neither is a postcondition.
struct AtomicWriteFootprint {
  Value *memory; unsigned bytes; bool locked;
  Value *conditionalValue = nullptr;
};
static bool liftCmpxchg(CallBase *call, InlineAsm *assembly,
                        std::string *liftedOpcode = nullptr,
                        std::string *requirement = nullptr,
                        AtomicWriteFootprint *footprint = nullptr) {
  if (!isa<CallInst>(call) || call->getNumOperandBundles() ||
      assembly->canThrow() || assembly->getDialect() != InlineAsm::AD_ATT)
    return false;
  std::vector<BoundOperand> operands;
  Value *memory = nullptr, *duplicate = nullptr;
  Value *expected = nullptr, *desired = nullptr;
  unsigned argument = 0, output = 0, accumulatorOutput = ~0U;
  unsigned scalarOutputs = 0, accumulatorResult = ~0U, flagResult = ~0U;
  bool flagOutput = false, memoryClobber = false;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{memory}" &&
           constraint.Codes.front() != "{cc}" &&
           constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}"))
        return false;
      memoryClobber |= constraint.Codes.front() == "{memory}";
      continue;
    }
    if (constraint.isMultipleAlternative || constraint.Codes.size() != 1)
      return false;
    StringRef code = canonicalFlagConstraint(constraint.Codes.front());
    BoundOperand bound;
    if (constraint.Type == InlineAsm::isOutput) {
      if (!constraint.isIndirect && code == "{@ccz}" && !flagOutput) {
        flagOutput = true;
        flagResult = scalarOutputs++;
      } else if (constraint.isIndirect && code == "m" && !memory) {
        if (argument >= call->arg_size()) return false;
        memory = call->getArgOperand(argument++);
        bound.text = "(%r11)";
      } else if (!constraint.isIndirect && code == "{ax}" &&
                 accumulatorOutput == ~0U) {
        accumulatorOutput = output;
        accumulatorResult = scalarOutputs++;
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
      } else if (!constraint.isIndirect && !desired &&
                 (code == "r" || (code == "q" && value->getType()->isIntegerTy(8)))) {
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
      (!expected->getType()->isIntegerTy() && !expected->getType()->isPointerTy()))
    return false;
  bool pointerValue = expected->getType()->isPointerTy();
  const DataLayout &layout = call->getModule()->getDataLayout();
  if (pointerValue && (expected->getType()->getPointerAddressSpace() ||
      layout.getPointerSizeInBits(0) != 64 || layout.isNonIntegralAddressSpace(0)))
    return false;
  unsigned bits = pointerValue ? 64 : expected->getType()->getIntegerBitWidth();
  if (bits != 8 && bits != 16 && bits != 32 && bits != 64) return false;
  if (flagOutput) {
    auto *result = dyn_cast<StructType>(call->getType());
    if (output != 3 || scalarOutputs != 2 || !result ||
        result->getNumElements() != 2 ||
        result->getElementType(flagResult) != Type::getInt8Ty(call->getContext()) ||
        result->getElementType(accumulatorResult) != expected->getType())
      return false;
  } else if (output != 2 || scalarOutputs != 1 ||
             call->getType() != expected->getType()) {
    return false;
  }
  for (BoundOperand &operand : operands) {
    if (operand.reg == "AX") operand.text = bits == 8 ? "%al" : bits == 16 ? "%ax" : bits == 32 ? "%eax" : "%rax";
    if (operand.reg == "NEW") operand.text = bits == 8 ? "%r12b" : bits == 16 ? "%r12w" : bits == 32 ? "%r12d" : "%r12";
  }
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded, true)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  if (!parse(expanded, instructions, registerInfo, instructionInfo, {}, false, true) ||
      instructions.size() != 1)
    return false;
  const MCInst &instruction = instructions.front();
  // LLVM 18 records LOCK as MCInst flag 0x10. Only the prefixed form is
  // remotely atomic; the unlocked form keeps its exact local memory effect.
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
      !instruction.getOperand(5).isReg() ||
      StringRef(registerInfo->getName(instruction.getOperand(5).getReg())) !=
          (bits == 8 ? "R12B" : bits == 16 ? "R12W" : bits == 32 ? "R12D" : "R12"))
    return false;
  bool gs = instruction.getOperand(4).getReg() != 0;
  if (gs && StringRef(registerInfo->getName(instruction.getOperand(4).getReg())) != "GS")
    return false;
  bool local = !instruction.getFlags();
  // Keep pointer operands typed. The integer-only local descriptor and the
  // scalar GS storage binding cannot grant a pointer slot's authority.
  if (pointerValue && (local || gs)) return false;
  if (memory->getType()->getPointerAddressSpace()) return false;
  if (footprint) {
    if (gs || pointerValue || (bits!=32 && bits!=64)) return false;
    *footprint={memory,bits/8,!local,desired};return true;
  }
  if (gs && local) {
    if (requirement)return false;
    auto *old=x86_effects::cpuNativeCompare(*cast<CallInst>(call),memory,bits,expected,desired);
    if (!old)return false;
    IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
    old=builder.CreateTruncOrBitCast(old,expected->getType());
    Value *result=old;
    if (flagOutput) {
      auto *success=builder.CreateZExt(builder.CreateICmpEQ(old,expected),builder.getInt8Ty());
      result=builder.CreateInsertValue(PoisonValue::get(call->getType()),success,flagResult);
      result=builder.CreateInsertValue(result,old,accumulatorResult);
    }
    if (liftedOpcode)*liftedOpcode=instructionInfo->getName(instruction.getOpcode()).str();
    call->replaceAllUsesWith(result);call->eraseFromParent();return true;
  }
  if (bits<32)return false;
  bool nativeLocked = !local &&
      sourceMemoryAlignment(memory, call, bits / 8).value() < bits / 8;
  // Scalar descriptors return scalar words. They cannot convey a pointer
  // slot's authority; typed pointer exchanges still require source alignment.
  if (nativeLocked && pointerValue) {
    if (requirement) *requirement = "pointer exchange requires source alignment and typed pointer storage";
    return false;
  }
  std::string descriptor = local ? "local_cmpxchg" + std::to_string(bits) :
      nativeLocked ? "atomic" + std::to_string(bits) : "";
  unsigned lockedDescriptor = nativeLocked ?
      koperation_data::descriptorId(*call->getModule(),
          bits == 32 ? "atomic32" : "atomic64") : 0;
  unsigned localDescriptor = local ?
      koperation_data::descriptorId(*call->getModule(), descriptor) : 0;
  if ((nativeLocked && !lockedDescriptor) || (local && !localDescriptor)) {
    if (requirement) *requirement = "KOperation binding missing: " + descriptor;
    return false;
  }
  // The unlocked instruction permits unaligned words. Its descriptor checks
  // the actual read/write span without claiming alignment on this pointer.
  // Querying requirements must not construct IR, insert barriers, or erase
  // the source call. Use the same decoded operands as actual lowering.
  if (requirement) return false;
  if (liftedOpcode)
    *liftedOpcode = instructionInfo->getName(instruction.getOpcode()).str();
  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  if (gs) {
    memory = gsCurrentCpuPointer(builder, memory, bits, local ?
        x86_effects::CpuAccess::LocalRmw : x86_effects::CpuAccess::LockedRmw);
    if (!memory) return false;
  }
  auto barrier = [&] {
    if (memoryClobber)
      builder.CreateCall(InlineAsm::get(FunctionType::get(builder.getVoidTy(), false),
                                       "", "~{memory}", true));
  };
  barrier();
  Value *old, *success;
  if (local) {
    old = x86_effects::emitLocalCompare(builder, memory, expected, desired);
    if (!old) return false;
    success = builder.CreateICmpEQ(old, expected);
  } else if (nativeLocked) {
    old = koperation_data::emitAtomicCompare(
        builder, lockedDescriptor, memory, expected, desired);
    success = builder.CreateICmpEQ(old, expected);
  } else {
    auto *pair = builder.CreateAtomicCmpXchg(
        memory, expected, desired, MaybeAlign(bits / 8),
        AtomicOrdering::SequentiallyConsistent,
        AtomicOrdering::SequentiallyConsistent);
    pair->setVolatile(gs || assembly->hasSideEffects());
    old = builder.CreateExtractValue(pair, 0);
    success = builder.CreateExtractValue(pair, 1);
  }
  barrier();
  Value *result = old;
  if (flagOutput) {
    success = builder.CreateZExt(success, builder.getInt8Ty());
    result = builder.CreateInsertValue(PoisonValue::get(call->getType()),
                                       success, flagResult);
    result = builder.CreateInsertValue(result, old, accumulatorResult);
  }
  call->replaceAllUsesWith(result);
  call->eraseFromParent();
  return true;
}

static bool liftXadd(CallBase *call, InlineAsm *assembly,
                     std::string *liftedOpcode = nullptr,
                     std::string *requirement = nullptr,
                     AtomicWriteFootprint *footprint = nullptr) {
  if (!isa<CallInst>(call) || !call->getType()->isIntegerTy() ||
      call->getNumOperandBundles() || assembly->canThrow() ||
      assembly->getDialect() != InlineAsm::AD_ATT) return false;
  unsigned bits = call->getType()->getIntegerBitWidth();
  if (bits != 8 && bits != 16 && bits != 32 && bits != 64) return false;
  StringRef scratch = bits == 8 ? "R12B" : bits == 16 ? "R12W" : bits == 32 ? "R12D" : "R12";
  StringRef scratchText = bits == 8 ? "%r12b" : bits == 16 ? "%r12w" :
                          bits == 32 ? "%r12d" : "%r12";
  std::vector<BoundOperand> operands;
  Value *memory = nullptr, *duplicate = nullptr, *delta = nullptr;
  unsigned argument = 0, outputs = 0;
  bool memoryClobber = false;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{memory}" &&
           constraint.Codes.front() != "{cc}" &&
           constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}"))
        return false;
      memoryClobber |= constraint.Codes.front() == "{memory}";
      continue;
    }
    if (constraint.isMultipleAlternative || constraint.Codes.size() != 1)
      return false;
    StringRef code = canonicalFlagConstraint(constraint.Codes.front());
    BoundOperand bound;
    if (constraint.Type == InlineAsm::isOutput) {
      if (outputs == 0 && !constraint.isIndirect &&
          (code == "r" || (bits == 8 && code == "q"))) {
        bound.reg = "R12";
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
        bound.reg = "R12";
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
  if (!expand(assembly->getAsmString(), operands, expanded, true)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  if (!parse(expanded, instructions, registerInfo, instructionInfo, {}, false, true) ||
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
  bool local = !instruction.getFlags();
  if (gs && StringRef(registerInfo->getName(
          instruction.getOperand(6).getReg())) != "GS")
    return false;
  if (memory->getType()->getPointerAddressSpace()) return false;
  if (footprint) {
    if (gs || (bits!=32 && bits!=64)) return false;
    *footprint={memory,bits/8,!local};return true;
  }
  if (gs && local) {
    if (requirement) return false;
    // Selection must happen at the original GS instruction. Splitting it
    // into this_cpu_ptr plus a later ordinary XADD permits CPU migration.
    // The KOperation itself retains the source memory clobber.
    auto *old = x86_effects::cpuNativeArithmetic(*cast<CallInst>(call), memory,
                                               bits, delta, "xadd", 0);
    if (!old) return false;
    IRBuilder<> builder(call);
    old = builder.CreateTruncOrBitCast(old, call->getType());
    if (liftedOpcode)
      *liftedOpcode = instructionInfo->getName(instruction.getOpcode()).str();
    call->replaceAllUsesWith(old);
    call->eraseFromParent();
    return true;
  }
  // Narrow BPF atomics and ordinary local descriptors have separate rules.
  // This extension binds only the original unlocked GS instruction.
  if (bits < 32) return false;
  // Native XADD permits unaligned words. Ordinary BPF atomics require a
  // source alignment fact. Otherwise the exact opcode descriptor can carry
  // the operation without inventing an LLVM alignment contract; its proof
  // instructions still check the actual pointer with the stock verifier.
  bool nativeLocked = !local &&
      sourceMemoryAlignment(memory, call, bits / 8).value() < bits / 8;
  unsigned lockedDescriptor = nativeLocked ?
      koperation_data::descriptorId(*call->getModule(),
          bits == 64 ? "xadd64" : "atomic32") : 0;
  std::string descriptor = local ? "local_add" + std::to_string(bits) :
      nativeLocked ? (bits == 64 ? "xadd64" : "atomic32") : "";
  unsigned localDescriptor = local ?
      koperation_data::descriptorId(*call->getModule(), descriptor) : 0;
  if ((nativeLocked && !lockedDescriptor) || (local && !localDescriptor)) {
    if (requirement) *requirement = "KOperation binding missing: " + descriptor;
    return false;
  }
  if (requirement) return false;
  if (liftedOpcode)
    *liftedOpcode = instructionInfo->getName(instruction.getOpcode()).str();
  IRBuilder<> builder(call);
  if (gs) {
    memory = gsCurrentCpuPointer(builder, memory, bits,
        local ? x86_effects::CpuAccess::LocalRmw :
                                x86_effects::CpuAccess::LockedRmw);
    if (!memory) return false;
  }
  auto barrier = [&] {
    if (memoryClobber)
      builder.CreateCall(InlineAsm::get(FunctionType::get(builder.getVoidTy(), false),
                                       "", "~{memory}", true));
  };
  barrier();
  Value *old;
  if (local) {
    old = x86_effects::emitLocalAdd(builder, memory, delta);
    if (!old) return false;
  } else if (nativeLocked) {
    old = bits == 32 ? koperation_data::emitAtomicFetchAdd(
        builder, lockedDescriptor, memory, delta) :
        koperation_data::emitKoperation(builder, lockedDescriptor,
            lockedDescriptor, {memory, delta}, bits, true, bits / 8, true);
  } else {
    old = builder.CreateAtomicRMW(
        AtomicRMWInst::Add, memory, delta, MaybeAlign(bits / 8),
        AtomicOrdering::SequentiallyConsistent);
    cast<AtomicRMWInst>(old)->setVolatile(gs || assembly->hasSideEffects());
  }
  barrier();
  call->replaceAllUsesWith(old);
  call->eraseFromParent();
  return true;
}

static bool liftXchg(CallBase *call, InlineAsm *assembly,
                     std::string *liftedOpcode = nullptr,
                     std::string *requirement = nullptr) {
  if (!isa<CallInst>(call) || call->getNumOperandBundles() ||
      assembly->canThrow() || assembly->getDialect() != InlineAsm::AD_ATT)
    return false;
  Type *type = call->getType();
  const DataLayout &layout = call->getModule()->getDataLayout();
  if (type->isPointerTy() && (type->getPointerAddressSpace() ||
      layout.getPointerSizeInBits(0) != 64 || layout.isNonIntegralAddressSpace(0)))
    return false;
  unsigned bits = type->isPointerTy() ? 64 :
      type->isIntegerTy() ? type->getIntegerBitWidth() : 0;
  if (bits != 8 && bits != 16 && bits != 32 && bits != 64) return false;
  std::vector<BoundOperand> operands;
  Value *memory = nullptr, *duplicate = nullptr, *replacement = nullptr;
  unsigned argument = 0, outputs = 0;
  bool memoryClobber = false;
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
      memoryClobber |= constraint.Codes.front() == "{memory}";
      continue;
    }
    if (constraint.isMultipleAlternative || constraint.Codes.size() != 1)
      return false;
    StringRef code = canonicalFlagConstraint(constraint.Codes.front());
    BoundOperand bound;
    if (constraint.Type == InlineAsm::isOutput) {
      if (outputs == 0 && !constraint.isIndirect && code == "r") {
        bound.reg = "R12";
        bound.text = registerText(12, bits);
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
        bound.text = registerText(12, bits);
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
  if (!expand(assembly->getAsmString(), operands, expanded, true)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  if (!parse(expanded, instructions, registerInfo, instructionInfo, {}, false, true) ||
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
          (bits == 8 ? "R12B" : bits == 16 ? "R12W" : bits == 32 ? "R12D" : "R12") ||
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
  // Memory XCHG is implicitly locked, with or without a LOCK prefix.
  // Its native unaligned form cannot acquire an invented IR alignment.
  if (memory->getType()->getPointerAddressSpace()) return false;
  // BPF atomic exchanges have word/doubleword widths only. A subword
  // exchange needs its own exact-width instruction contract even when
  // aligned: widening it would also exchange neighboring source bytes.
  bool narrow = bits < 32;
  bool nativeLocked = narrow ||
      sourceMemoryAlignment(memory, call, bits / 8).value() < bits / 8;
  // Scalar descriptors cannot return the authority of a pointer-valued slot.
  if (nativeLocked && type->isPointerTy()) {
    if (requirement) *requirement = "pointer exchange requires source alignment and typed pointer storage";
    return false;
  }
  std::string descriptorName = narrow ? "locked_xchg" + std::to_string(bits) :
      "atomic" + std::to_string(bits);
  unsigned descriptor = nativeLocked ?
      koperation_data::descriptorId(*call->getModule(), descriptorName) : 0;
  if (nativeLocked && !descriptor) {
    if (requirement) *requirement = "KOperation binding missing: " + descriptorName;
    return false;
  }
  if (requirement) return false;
  if (liftedOpcode)
    *liftedOpcode = instructionInfo->getName(instruction.getOpcode()).str();
  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  auto *barrier = InlineAsm::get(FunctionType::get(builder.getVoidTy(), false),
                                "", "~{memory}", true);
  if (memoryClobber) builder.CreateCall(barrier);
  Value *old;
  if (narrow) {
    // The descriptor supplies u32(u8*/u16*,u32): one implicitly locked XCHG, old value
    // zero-extended, no flag or DF change. No contract means no emission.
    Value *word = koperation_data::emitKoperation(builder, descriptor,
        descriptor, {memory, builder.CreateZExt(replacement, builder.getInt32Ty())},
        32, true, bits / 8, true);
    old = builder.CreateTrunc(word, type);
  } else if (nativeLocked) {
    old = koperation_data::emitAtomicExchange(builder, descriptor,
                                             memory, replacement);
  } else {
    auto *exchange = builder.CreateAtomicRMW(
        AtomicRMWInst::Xchg, memory, replacement, MaybeAlign(bits / 8),
        AtomicOrdering::SequentiallyConsistent);
    exchange->setVolatile(assembly->hasSideEffects());
    old = exchange;
  }
  if (memoryClobber) builder.CreateCall(barrier);
  call->replaceAllUsesWith(old);
  call->eraseFromParent();
  return true;
}

static bool liftMemoryRmw(CallBase *call, InlineAsm *assembly,
                          std::string *liftedOpcode = nullptr,
                          std::string *requirement = nullptr) {
  if (!isa<CallInst>(call) ||
      (!call->getType()->isVoidTy() && !call->getType()->isIntegerTy(8)))
    return false;
  std::vector<BoundOperand> operands;
  Value *memory = nullptr, *duplicate = nullptr, *source = nullptr;
  bool sourceImmediate = false, signFlag = false, zeroFlag = false;
  bool memoryClobber = false;
  SmallVector<unsigned, 2> memoryArguments;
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
      memoryArguments.push_back(argument);
      memory = call->getArgOperand(argument++);
      bound.text = "(%r11)";
    } else if (constraint.Type == InlineAsm::isInput) {
      if (argument >= call->arg_size()) return false;
      Value *value = call->getArgOperand(argument++);
      if (constraint.isIndirect && constraint.Codes.size() == 1 &&
          constraint.Codes.front() == "m" && !duplicate) {
        memoryArguments.push_back(argument - 1);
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
                   (constraint.Codes.front() == "r" ||
                    constraint.Codes.front() == "i" ||
                    constraint.Codes.front() == "e")))) {
        source = value;
        auto *constant = dyn_cast<ConstantInt>(value);
        bool immediateOnly = constraint.Codes.size() == 1 &&
            constraint.Codes.front() != "r";
        if (immediateOnly && (!constant ||
            (constant->getBitWidth() == 64 && !constant->getValue().isSignedIntN(32))))
          return false;
        sourceImmediate = (immediateOnly || constraint.Codes.size() == 2) && constant &&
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
      !memory || !duplicate ||
      argument != call->arg_size() || !memory->getType()->isPointerTy() ||
      !duplicate->getType()->isPointerTy() ||
      memory->stripPointerCasts() != duplicate->stripPointerCasts())
    return false;
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded, true)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registerInfo;
  std::unique_ptr<MCInstrInfo> instructionInfo;
  if (!parse(expanded, instructions, registerInfo, instructionInfo, {}, false, true) ||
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
  auto logicalOpcode = [&](StringRef operation) {
    std::string stem = operation.str() + std::to_string(bits);
    return opcode == stem + "mr" || opcode == stem + "mi8" ||
           opcode == operation.str() + "32mi" || opcode == stem + "mi32";
  };
  bool bitOr = logicalOpcode("OR"), bitAnd = logicalOpcode("AND"),
       bitXor = logicalOpcode("XOR");
  bool logical = bitOr || bitAnd || bitXor;
  bool binary = add || sub || logical;
  constexpr unsigned lockPrefix = 0x10;
  bool locked = instruction.getFlags() == lockPrefix;
  if ((instruction.getFlags() && !locked) || !(increment || decrement || binary) ||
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
  // A LOCK operation is one atomic effect, never a volatile load/store pair.
  bool nativeIncDec = locked && (increment || decrement) &&
      sourceMemoryAlignment(memory, call, bits / 8).value() < bits / 8;
  bool nativeAddSub = locked && (add || sub) &&
      sourceMemoryAlignment(memory, call, bits / 8).value() < bits / 8;
  bool nativeArithmetic = nativeIncDec || nativeAddSub;
  if (locked && !logical && (call->getNumOperandBundles() || assembly->canThrow() ||
      assembly->getDialect() != InlineAsm::AD_ATT)) return false;
  unsigned arithmeticDescriptor = nativeArithmetic ?
      koperation_data::descriptorId(*call->getModule(),
          bits == 32 ? "atomic32" : "atomic64") : 0;
  if (locked && (memory->getType()->getPointerAddressSpace() != 0 ||
      (logical && !memoryClobber) ||
      (!nativeArithmetic &&
       sourceMemoryAlignment(memory, call, bits / 8).value() < bits / 8)))
    return false;
  if (!locked && (logical || memory->getType()->getPointerAddressSpace()))
    return false;
  if (locked)
    for (unsigned index : memoryArguments)
      if (call->getParamElementType(index) != Type::getIntNTy(call->getContext(), bits))
        return false;
  Value *memoryBase = memory->stripPointerCasts();
  while (auto *ge = dyn_cast<GEPOperator>(memoryBase))
    memoryBase = ge->getPointerOperand()->stripPointerCasts();
  if (gs && !nativeArithmetic && isa<GlobalVariable>(memoryBase) && (
      sourceMemoryAlignment(memory, call, bits / 8).value()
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
  std::string descriptor = nativeArithmetic ? "atomic" + std::to_string(bits) :
      !locked ? "local_add" + std::to_string(bits) : "";
  if ((nativeArithmetic && !arithmeticDescriptor) ||
      (!locked && !koperation_data::descriptorId(*call->getModule(), descriptor))) {
    if (requirement) *requirement = "KOperation binding missing: " + descriptor;
    return false;
  }
  if (requirement) return false;
  if (liftedOpcode) *liftedOpcode = opcode.str();
  IRBuilder<> builder(call);
  if (gs) {
    memory = gsCurrentCpuPointer(builder, memory, bits, locked ?
        x86_effects::CpuAccess::LockedRmw : x86_effects::CpuAccess::LocalRmw);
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
  if (nativeIncDec) {
    Value *old = koperation_data::emitAtomicIncDec(builder, arithmeticDescriptor,
                                                  memory, bits, decrement);
    updated = decrement ? builder.CreateSub(old, amount) :
                          builder.CreateAdd(old, amount);
  } else if (nativeAddSub) {
    // SF/ZF depend on the wrapped result, not on ADD versus SUB's carry
    // or overflow behavior. Use the existing atomic fetch-add recipe once;
    // derive the result from its old word, never from a second memory read.
    Value *delta = sub ? builder.CreateNeg(amount) : amount;
    Value *old = koperation_data::emitAtomicFetchAdd(builder,
        arithmeticDescriptor, memory, delta);
    updated = builder.CreateAdd(old, delta);
  } else if (locked) {
    updated = x86_effects::emitLockedArithmetic(builder,
        (decrement || sub) ? AtomicRMWInst::Sub : bitOr ? AtomicRMWInst::Or :
            bitAnd ? AtomicRMWInst::And : bitXor ? AtomicRMWInst::Xor :
            AtomicRMWInst::Add, memory, amount, Align(bits / 8)).newValue;
  } else {
    // An unlocked x86 RMW is still one local instruction. Splitting it
    // into a load/store pair changes interruption behavior; adding LOCK
    // changes remote ordering. U's local XADD effect returns the same old
    // word used to reconstruct this instruction's source flag outputs.
    // XADD permits unaligned words; its normal proof call checks the actual
    // memory span. It needs no invented alignment fact on the source pointer.
    Value *delta = decrement || sub ? builder.CreateNeg(amount) : amount;
    Value *old = x86_effects::emitLocalAdd(builder, memory, delta);
    if (!old) return false;
    updated = builder.CreateAdd(old, delta);
  }
  if (memoryClobber) {
    FunctionType *barrierType = FunctionType::get(builder.getVoidTy(), false);
    builder.CreateCall(InlineAsm::get(barrierType, "", "~{memory}", true));
  }
  if (signFlag || zeroFlag) {
    Value *flag = x86_effects::arithmeticFlag(builder, updated, signFlag);
    call->replaceAllUsesWith(builder.CreateZExt(flag, builder.getInt8Ty()));
  }
  call->eraseFromParent();
  return true;
}

struct MemoryMoveFootprint { Value *memory,*value; unsigned bytes; bool gs; };
static bool liftMemoryMove(CallBase *call, InlineAsm *assembly,
                           std::string *liftedOpcode = nullptr,
                           MemoryMoveFootprint *decoded = nullptr) {
  if (!isa<CallInst>(call)) return false;
  // The source writer analysis uses exactly the instruction decoder used by
  // lowering. A query creates no instruction, binding or pointer capability.
  if (decoded && (assembly->canThrow() || assembly->getDialect()!=InlineAsm::AD_ATT ||
      call->getNumOperandBundles()))return false;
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
               (value->getType()->isPointerTy() || (value->getType()->isIntegerTy() &&
               (value->getType()->getIntegerBitWidth() == 8 ||
                value->getType()->getIntegerBitWidth() == 16 ||
                value->getType()->getIntegerBitWidth() == 32 ||
                value->getType()->getIntegerBitWidth() == 64))) &&
               !constraint.Codes.empty() && constraint.Codes.size() <= 2 &&
               llvm::all_of(constraint.Codes, [](StringRef code) {
                 return code == "r" || code == "q" || code == "i" || code == "e";
               })) {
      source = value;
      if (auto *constant = dyn_cast<ConstantInt>(value))
        immediate = llvm::any_of(constraint.Codes, [&](StringRef code) {
          return acceptsImmediate(code, constant->getValue());
        });
      if (immediate)
        bound.text = "$" + std::to_string(cast<ConstantInt>(value)->getSExtValue());
      else {
        if (!llvm::any_of(constraint.Codes, [](StringRef code) {
              return code == "r" || code == "q";
            }))
          return false;
        bound.text = registerText(12, value->getType()->isPointerTy() ? 64 :
                                      value->getType()->getIntegerBitWidth());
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
  if (source && source->getType()->isPointerTy() && bits!=64)return false;
  if (source && !source->getType()->isPointerTy() && source->getType()->getIntegerBitWidth() != bits &&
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
  if (decoded) {
    if (memory->getType()->getPointerAddressSpace())return false;
    *decoded={memory,encoded.isImm() ?
        static_cast<Value *>(ConstantInt::get(IntegerType::get(call->getContext(),bits),encoded.getImm())) :
        source,bits/8,gs};
    return true;
  }
  if (liftedOpcode) *liftedOpcode = opcode.str();
  IRBuilder<> builder(call);
  if (gs) {
    builder.SetCurrentDebugLocation(call->getDebugLoc());
    bool lowered=encoded.isImm() ?
        x86_effects::cpuNativeImmediateStore(builder,memory,bits,
                                             builder.getIntN(bits,encoded.getImm())) :
        x86_effects::cpuNativeRegisterStore(builder,memory,bits,source);
    if (!lowered)return false;
    if (memoryClobber)
      builder.CreateCall(InlineAsm::get(FunctionType::get(builder.getVoidTy(),false),"","~{memory}",true));
    if (returnsRegister)call->replaceAllUsesWith(source);
    call->eraseFromParent();return true;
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

struct CpuMemoryRead { Value *memory; unsigned bits; bool memoryClobber; };
// Shared by source write analysis and instruction lowering. Decode only; do
// not create IR or derive a pointer capability from the slot layout.
static std::optional<CpuMemoryRead> cpuMemoryRead(CallBase *call, InlineAsm *assembly) {
  if (!isa<CallInst>(call) || assembly->canThrow() ||
      assembly->getDialect() != InlineAsm::AD_ATT ||
      call->getNumOperandBundles() || !call->getType()->isIntegerTy() ||
      call->arg_size() != 1)
    return {};
  unsigned bits = call->getType()->getIntegerBitWidth();
  if (bits != 8 && bits != 16 && bits != 32 && bits != 64)
    return {};
  Value *memory = call->getArgOperand(0);
  if (!memory->getType()->isPointerTy()) return {};
  std::vector<BoundOperand> operands;
  unsigned outputs = 0, inputs = 0;
  bool symbolic = false, memoryClobber = false;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{memory}" &&
           constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}" &&
           constraint.Codes.front() != "{cc}"))
        return {};
      memoryClobber |= constraint.Codes.front() == "{memory}";
      continue;
    }
    if (constraint.isMultipleAlternative || constraint.Codes.size() != 1)
      return {};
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
      } else return {};
    } else {
      return {};
    }
    operands.push_back(std::move(bound));
  }
  if (outputs != 1 || inputs != 1 || operands.size() != 2) return {};
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded)) return {};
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
    return {};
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
    return {};
  return CpuMemoryRead{memory,bits,memoryClobber};
}

static bool liftMemoryLoad(CallBase *call, InlineAsm *assembly,
                           std::string *liftedOpcode = nullptr) {
  auto read=cpuMemoryRead(call,assembly);
  if (!read)return false;
  auto [memory,bits,memoryClobber]=*read;
  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  if (auto *pointer=x86_effects::cpuNativeRead(builder,memory,bits)) {
    if (memoryClobber) {
      // The producer has a memory clobber itself; preserve the source's
      // broader ordering on its outgoing edge as well.
      auto *barrier=InlineAsm::get(FunctionType::get(builder.getVoidTy(),false),"","~{memory}",true);
      builder.CreateCall(barrier);
    }
    if (liftedOpcode)*liftedOpcode="MOV"+std::to_string(bits)+"rm";
    call->replaceAllUsesWith(pointer);call->eraseFromParent();return true;
  }
  return false;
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
        canonicalFlagConstraint(constraint.Codes.front()) == "{@ccc}") {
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
    StringRef code = canonicalFlagConstraint(constraint.Codes.front());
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

// An empty x86 statement has no hardware instruction. Preserve its compiler
// side effects and memory clobber while discarding only unused CPU flag
// clobbers, which have no counterpart in the target IR. No fence is removed.
static bool liftEmptyBarrier(CallBase *call, InlineAsm *assembly) {
  if (!isa<CallInst>(call) || !call->getType()->isVoidTy() ||
      !call->arg_empty() || !assembly->getAsmString().empty()) return false;
  bool memory = false;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type != InlineAsm::isClobber || constraint.Codes.size() != 1)
      return false;
    StringRef code = canonicalFlagConstraint(constraint.Codes.front());
    if (code == "{memory}") memory = true;
    else if (code != "{dirflag}" && code != "{fpsr}" && code != "{flags}" &&
             code != "{cc}") return false;
  }
  call->setCalledOperand(InlineAsm::get(assembly->getFunctionType(), "",
      memory ? "~{memory}" : "", assembly->hasSideEffects(),
      assembly->isAlignStack(), assembly->getDialect(), assembly->canThrow()));
  return true;
}

static bool lift(CallBase *call, InlineAsm *assembly) {
  if (liftEmptyBarrier(call, assembly)) return true;
  if (liftPause(call, assembly)) return true;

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
  std::map<std::string, unsigned> knownBits;
  for (const auto &[reg, value] : registers)
    if (value) {
      initialized.insert(reg);
      knownBits[reg] = value->getType()->getIntegerBitWidth();
    }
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
      if (operand.isReg()) {
        StringRef name = registerInfo->getName(operand.getReg());
        std::string key = registerKey(name);
        // A constraint binds only its declared bits. Reading the full bank
        // before an actual definition needs the common MC register state,
        // including any proved native caller facts; it is not a zero extend.
        unsigned readBits = name.ends_with("D") ? 32 : 64;
        if (!initialized.count(key) || knownBits[key] < readBits) return false;
      }
    }
    std::string destination = registerKey(
        registerInfo->getName(instruction.getOperand(0).getReg()));
    initialized.insert(destination);
    // Supported destinations are 32/64 bits: a decoded 32-bit write really
    // does clear the upper half, unlike an incoming i32 constraint.
    knownBits[destination] = 64;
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
