// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/asm_lifter.h"
#include "../plan/runtime_capture.h"
#include "llvm/MC/MCAsmBackend.h"
#include "llvm/MC/MCCodeEmitter.h"
#include "llvm/MC/MCObjectWriter.h"
#include "llvm/MC/MCDisassembler/MCDisassembler.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/IR/InstIterator.h"

namespace runtime_constants {
using namespace llvm;

// Linux runtime-const patches an immediate once, before text becomes read-only.
// Decode its instruction and PC-relative patch record together. A template's
// initial immediate is a placeholder, never the value of the running image.
static bool lower(CallInst *call) {
  auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand());
  if (!assembly || assembly->hasSideEffects() ||
      (!call->getType()->isIntegerTy(32) && !call->getType()->isIntegerTy(64) &&
       !call->getType()->isPointerTy())) return false;
  // A quick filter avoids invoking MC for unrelated assembly; meaning is
  // established below by the assembled section, relocation and instruction.
  if (!StringRef(assembly->getAsmString()).contains("runtime_")) return false;
  bool shift = call->arg_size() == 1 && call->getType()->isIntegerTy() &&
      call->getArgOperand(0)->getType() == call->getType();
  bool pointer = call->arg_size() == 2 &&
      (call->getType()->isIntegerTy(64) || call->getType()->isPointerTy());
  if (!shift && !pointer) return false;
  auto constraints = assembly->ParseConstraints();
  if (constraints.size() != (shift ? 5 : 6)) return false;
  std::vector<asm_lifter::BoundOperand> operands;
  unsigned input = 0;
  for (unsigned i = 0; i < constraints.size(); ++i) {
    const auto &constraint = constraints[i];
    if (constraint.isIndirect || constraint.isMultipleAlternative ||
        constraint.isEarlyClobber || constraint.isCommutative ||
        constraint.Codes.size() != 1) return false;
    StringRef code = constraint.Codes.front();
    if (i == 0) {
      if (constraint.Type != InlineAsm::isOutput || code != "r") return false;
      operands.push_back({asm_lifter::registerText(10,
          call->getType()->isIntegerTy(32) ? 32 : 64), "R10", nullptr});
    } else if (constraint.Type == InlineAsm::isInput) {
      if (input >= call->arg_size() || code != (shift ? "0" : "i")) return false;
      Value *value = call->getArgOperand(input++);
      if (shift) operands.push_back(operands.front());
      else {
        auto *constant = dyn_cast<ConstantInt>(value);
        if (!constant || !constant->getType()->isIntegerTy(64)) return false;
        operands.push_back({"$" + std::to_string(constant->getSExtValue()), "", value});
      }
    } else {
      unsigned clobber = i - (shift ? 2 : 3);
      const char *names[] = {"{dirflag}", "{fpsr}", "{flags}"};
      if (constraint.Type != InlineAsm::isClobber || clobber >= 3 ||
          code != names[clobber]) return false;
    }
  }
  if (input != call->arg_size()) return false;
  std::string expanded;
  if (!asm_lifter::expand(assembly->getAsmString(), operands, expanded, true)) return false;
  static const bool initialized = [] {
    InitializeAllTargetInfos(); InitializeAllTargetMCs();
    InitializeAllAsmParsers(); InitializeAllDisassemblers(); return true;
  }();
  (void)initialized;
  Triple triple("x86_64-pc-linux-gnu");
  std::string error;
  const Target *target = TargetRegistry::lookupTarget(triple.str(), error);
  if (!target) return false;
  MCTargetOptions options;
  std::unique_ptr<MCRegisterInfo> registers(target->createMCRegInfo(triple.str()));
  std::unique_ptr<MCAsmInfo> info(target->createMCAsmInfo(*registers, triple.str(), options));
  std::unique_ptr<MCInstrInfo> opcodes(target->createMCInstrInfo());
  std::unique_ptr<MCSubtargetInfo> subtarget(target->createMCSubtargetInfo(triple.str(), "x86-64", ""));
  SourceMgr source;
  source.setDiagHandler([](const SMDiagnostic &, void *) {});
  source.AddNewSourceBuffer(MemoryBuffer::getMemBufferCopy(expanded), SMLoc());
  MCContext context(triple, info.get(), registers.get(), subtarget.get(), &source, &options);
  std::unique_ptr<MCObjectFileInfo> objectInfo(target->createMCObjectFileInfo(context, false));
  context.setObjectFileInfo(objectInfo.get());
  SmallVector<char> bytes;
  raw_svector_ostream output(bytes);
  std::unique_ptr<MCAsmBackend> backend(target->createMCAsmBackend(*subtarget, *registers, options));
  auto writer = backend->createObjectWriter(output);
  std::unique_ptr<MCCodeEmitter> emitter(target->createMCCodeEmitter(*opcodes, context));
  std::unique_ptr<MCStreamer> streamer(target->createMCObjectStreamer(triple, context,
      std::move(backend), std::move(writer), std::move(emitter), *subtarget, false, false, false));
  std::unique_ptr<MCAsmParser> parser(createMCAsmParser(source, context, *streamer, *info));
  std::unique_ptr<MCTargetAsmParser> targetParser(target->createMCAsmParser(
      *subtarget, *parser, *opcodes, options));
  parser->setTargetParser(*targetParser);
  if (parser->Run(false)) return false;
  auto object = object::ObjectFile::createObjectFile(MemoryBufferRef(
      StringRef(bytes.data(), bytes.size()), "runtime constant"));
  if (!object) { consumeError(object.takeError()); return false; }
  auto text = (*object)->section_end(), patch = text;
  std::string symbol;
  for (auto section = (*object)->section_begin(); section != (*object)->section_end(); ++section) {
    auto name = section->getName();
    if (!name) { consumeError(name.takeError()); return false; }
    if (*name == ".text") text = section;
    else if (name->starts_with(shift ? "runtime_shift_" : "runtime_ptr_")) {
      if (patch != (*object)->section_end()) return false;
      patch = section;
      symbol = name->drop_front(shift ? 14 : 12).str();
      auto elf = object::ELFSectionRef(*section);
      if (section->getSize() != 4 || elf.getFlags() != ELF::SHF_ALLOC ||
          elf.getType() != ELF::SHT_PROGBITS)
        return false;
    } else if (section->getSize()) {
      unsigned kind = object::ELFSectionRef(*section).getType();
      if (!((name->starts_with(".rela") && kind == ELF::SHT_RELA) ||
            (*name == ".symtab" && kind == ELF::SHT_SYMTAB) ||
            (*name == ".strtab" && kind == ELF::SHT_STRTAB))) return false;
    }
  }
  if (text == (*object)->section_end() || patch == (*object)->section_end()) return false;
  auto contents = text->getContents();
  if (!contents) { consumeError(contents.takeError()); return false; }
  unsigned width = shift ? 1 : 8;
  if (contents->size() <= width) return false;
  unsigned relocations = 0;
  for (const auto &section : (*object)->sections()) {
    auto relocated = section.getRelocatedSection();
    if (!relocated) { consumeError(relocated.takeError()); return false; }
    for (const auto &relocation : section.relocations()) {
      if (*relocated != patch || ++relocations != 1 || relocation.getOffset() ||
          relocation.getType() != ELF::R_X86_64_PC32 ||
          relocation.getSymbol() == (*object)->symbol_end()) return false;
      auto symbolSection = relocation.getSymbol()->getSection();
      auto symbolAddress = relocation.getSymbol()->getAddress();
      auto addend = object::ELFRelocationRef(relocation).getAddend();
      if (!symbolSection) { consumeError(symbolSection.takeError()); return false; }
      if (!symbolAddress) { consumeError(symbolAddress.takeError()); return false; }
      if (!addend) { consumeError(addend.takeError()); return false; }
      if (*symbolSection != text || *symbolAddress ||
          *addend != int64_t(contents->size() - width)) return false;
    }
  }
  if (relocations != 1) return false;
  std::unique_ptr<MCDisassembler> decoder(target->createMCDisassembler(*subtarget, context));
  MCInst instruction;
  uint64_t length = 0;
  ArrayRef<uint8_t> code(reinterpret_cast<const uint8_t *>(contents->data()), contents->size());
  if (decoder->getInstruction(instruction, length, code, 0, nulls()) != MCDisassembler::Success ||
      length != code.size() || instruction.getFlags()) return false;
  if (shift) {
    if (opcodes->getName(instruction.getOpcode()) != "SHR32ri" ||
        instruction.getNumOperands() != 3 || !instruction.getOperand(0).isReg() ||
        !instruction.getOperand(1).isReg() || !instruction.getOperand(2).isImm() ||
        StringRef(registers->getName(instruction.getOperand(0).getReg())) != "R10D" ||
        instruction.getOperand(0).getReg() != instruction.getOperand(1).getReg()) return false;
  } else if (opcodes->getName(instruction.getOpcode()) != "MOV64ri" ||
             instruction.getNumOperands() != 2 || !instruction.getOperand(0).isReg() ||
             !instruction.getOperand(1).isImm() ||
             StringRef(registers->getName(instruction.getOperand(0).getReg())) != "R10") return false;
  GlobalVariable *global = call->getModule()->getGlobalVariable(symbol, true);
  // Prefer the boot capture. Without a source initializer binding, the prior
  // global-read fallback remains limited to Linux's read-only-after-init ABI.
  if (!global ||
      global->getAddressSpace() ||
      (shift ? !global->getValueType()->isIntegerTy() :
       !(global->getValueType()->isPointerTy() || global->getValueType()->isIntegerTy(64)))) return false;
  GlobalVariable *captured=runtime_capture::bind(*call->getModule(),
      (shift?"runtime_shift_":"runtime_ptr_")+symbol,shift?8:64,
      instruction.getOperand(shift?2:1).getImm());
  if (!captured && call->getModule()->getNamedValue("__ebpfos_captured_"+
      (shift?std::string("runtime_shift_"):std::string("runtime_ptr_"))+symbol)) return false;
  if (!captured && !global->getSection().contains(".ro_after_init")) return false;
  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  call->getFunction()->setMemoryEffects(call->getFunction()->getMemoryEffects() |
                                      MemoryEffects::readOnly());
  Value *value = builder.CreateLoad(captured?captured->getValueType():global->getValueType(),
      captured?captured:global, "runtime.constant");
  if (shift) {
    value = builder.CreateAnd(builder.CreateZExtOrTrunc(value, builder.getInt32Ty()), builder.getInt32(31));
    Value *inputValue = builder.CreateZExtOrTrunc(call->getArgOperand(0), builder.getInt32Ty());
    value = builder.CreateLShr(inputValue, value);
    value = builder.CreateZExtOrTrunc(value, call->getType());
  } else if (value->getType() != call->getType()) {
    value = call->getType()->isPointerTy() ? builder.CreateIntToPtr(value, call->getType()) :
                                           builder.CreatePtrToInt(value, call->getType());
  }
  errs() << "module_runtime_constant\t" << call->getFunction()->getName() << '\t'
         << (shift ? "shift" : "pointer") << '\t' << symbol << '\n';
  call->replaceAllUsesWith(value);
  call->eraseFromParent();
  return true;
}

static unsigned lower(Module &module) {
  unsigned captures=runtime_capture::lowerInitializers(module);
  SmallVector<CallInst *> calls;
  for (Function &function : module)
    for (Instruction &inst : instructions(function))
      if (auto *call = dyn_cast<CallInst>(&inst))
        if (isa<InlineAsm>(call->getCalledOperand())) calls.push_back(call);
  unsigned count = 0;
  std::set<Function *> readers;
  for (CallInst *call : calls) {
    Function *function = call->getFunction();
    if (lower(call)) { ++count; readers.insert(function); }
  }
  if (count) {
    // Previously pure assembly now reads a native global. Widen restrictive
    // call-site and caller effects as well; leave inference to later passes.
    // This also covers aliases and indirect calls whose target is unknown.
    bool changed;
    do {
      changed = false;
      bool indirectReader = llvm::any_of(readers, [](Function *function) {
        return function->hasAddressTaken();
      });
      for (Function &function : module)
        for (Instruction &inst : instructions(function))
          if (auto *call = dyn_cast<CallBase>(&inst)) {
            if (isa<InlineAsm>(call->getCalledOperand())) continue;
            auto *callee = dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
            if (callee && callee->isIntrinsic()) continue;
            if ((callee && readers.count(callee)) || (!callee && indirectReader)) {
              call->setMemoryEffects(call->getMemoryEffects() | MemoryEffects::readOnly());
              auto before = function.getMemoryEffects();
              auto after = before | MemoryEffects::readOnly();
              if (before != after) function.setMemoryEffects(after);
              changed |= readers.insert(&function).second;
            }
          }
    } while (changed);
  }
  return count+captures;
}
} // namespace runtime_constants
