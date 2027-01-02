// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "asm_lifter.h"
#include "llvm/MC/MCDisassembler/MCDisassembler.h"
#include "llvm/MC/MCInstrAnalysis.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Object/ObjectFile.h"
#include "llvm/Support/Endian.h"
#include <fstream>
#include <sstream>

namespace asm_lifter {
// Own the MCContext for the whole decoding/lifting operation. MCInst operands
// must never outlive it, including operands supplied by symbolization.
class ObjectDecoder {
  Triple triple{"x86_64-pc-linux-gnu"};
  MCTargetOptions options;
  const Target *target = nullptr;
  std::unique_ptr<MCAsmInfo> assembly;
  std::unique_ptr<MCSubtargetInfo> subtarget;
  std::unique_ptr<MCContext> context;
  std::unique_ptr<MCDisassembler> disassembler;
public:
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  std::unique_ptr<MCInstrAnalysis> analysis;
  unsigned repeatPrefix=0;
  unsigned operandSizePrefix=0;
  // A stripped linked image can retain its exact function extents in the
  // linker map. The batch supplies only source functions in executable
  // sections; relocatable objects continue to use their own ELF symbols.
  std::function<std::string(const object::ObjectFile &,object::SectionRef,uint64_t)> linkedEntry;
  std::function<bool(StringRef,unsigned,uint64_t)> bindRuntimeCapture;
  ObjectDecoder() {
    InitializeAllTargetInfos(); InitializeAllTargetMCs();
    InitializeAllDisassemblers();
    std::string error;
    target = TargetRegistry::lookupTarget(triple.str(), error);
    if (!target) report_fatal_error(StringRef(error));
    registers.reset(target->createMCRegInfo(triple.str()));
    assembly.reset(target->createMCAsmInfo(*registers, triple.str(), options));
    subtarget.reset(target->createMCSubtargetInfo(triple.str(), "x86-64", ""));
    opcodes.reset(target->createMCInstrInfo());
    analysis.reset(target->createMCInstrAnalysis(opcodes.get()));
    context = std::make_unique<MCContext>(triple, assembly.get(), registers.get(),
                                         subtarget.get(), nullptr, &options);
    disassembler.reset(target->createMCDisassembler(*subtarget, *context));
    if (!disassembler || !analysis) report_fatal_error("missing x86 decoder");
    // Ask MC for its target-specific REP flag rather than copying a private
    // LLVM enum value. The same decoder interprets the actual instructions.
    const uint8_t repMovs[]={0xf3,0xa4};MCInst prototype;uint64_t size=0;
    if (!decode(repMovs,0,prototype,size) || opcodes->getName(prototype.getOpcode())!="MOVSB" || !prototype.getFlags())
      report_fatal_error("missing x86 REP decoding");
    repeatPrefix=prototype.getFlags();
    const uint8_t wordMove[]={0x66,0xb8,0x00,0x00};
    if (!decode(wordMove,0,prototype,size) || opcodes->getName(prototype.getOpcode())!="MOV16ri" || !prototype.getFlags())
      report_fatal_error("missing x86 operand-size decoding");
    operandSizePrefix=prototype.getFlags();
  }
  bool decode(ArrayRef<uint8_t> bytes, uint64_t address, MCInst &inst,
              uint64_t &size) {
    return disassembler->getInstruction(inst, size, bytes, address, nulls()) ==
           MCDisassembler::Success && size;
  }
};

struct ObjectSymbol { std::string name; uint64_t address=0, size=0; };
// LLD map input is useful for a stripped bzImage ELF. Symbol table input is
// preferred for ordinary relocatable objects. Never infer an extent by the
// next symbol: aliases, labels and padding are not function bodies.
inline std::map<std::string, ObjectSymbol> readLinkerSymbols(StringRef path) {
  std::ifstream file(path.str());
  if (!file) report_fatal_error("cannot read linker map");
  std::map<std::string, ObjectSymbol> result;
  std::string line;
  while (std::getline(file, line)) {
    std::istringstream row(line);
    std::string vma,lma,size,align,name,extra;
    if (!(row >> vma >> lma >> size >> align >> name) || row >> extra) continue;
    uint64_t address=0, length=0;
    if (StringRef(vma).getAsInteger(16,address) ||
        StringRef(size).getAsInteger(16,length) || !length) continue;
    result[name] = {name,address,length};
  }
  return result;
}

struct SectionRecord {
  std::string section;
  uint64_t address=0, target=0, key=0;
  uint32_t value=0;
  unsigned originalLength=0, replacementLength=0;
};
// These are the x86-64 Linux layouts from alternative.h, extable.h and
// jump_label.h, not text patterns in assembler templates. Resolved ELF
// records are relative to each field, not the start of their record.
inline std::vector<SectionRecord> readSectionRecords(
    const object::ObjectFile &file) {
  std::vector<SectionRecord> result;
  for (auto section : file.sections()) {
    StringRef name = cantFail(section.getName());
    unsigned stride = name == ".altinstructions" ? 14 :
        name == "__ex_table" ? 12 : name == "__jump_table" ? 16 : 0;
    if (!stride) continue;
    if (file.isRelocatableObject()) continue; // needs relocation resolution
    StringRef contents = cantFail(section.getContents());
    if (contents.size() % stride) report_fatal_error("partial Linux section record");
    for (size_t offset=0; offset<contents.size(); offset+=stride) {
      const auto *bytes = reinterpret_cast<const uint8_t *>(contents.data()+offset);
      uint64_t place = section.getAddress()+offset;
      SectionRecord record;
      record.section = name.str();
      record.address = place + int32_t(support::endian::read32le(bytes));
      record.target = place+4 + int32_t(support::endian::read32le(bytes+4));
      if (stride == 16)
        record.key = place+8 + support::endian::read64le(bytes+8);
      else record.value = support::endian::read32le(bytes+8);
      if (stride == 14) {
        record.originalLength=bytes[12]; record.replacementLength=bytes[13];
      }
      result.push_back(record);
    }
  }
  return result;
}

inline Expected<ArrayRef<uint8_t>> symbolBytes(const object::ObjectFile &file,
                                               const ObjectSymbol &symbol) {
  for (auto section : file.sections()) {
    if (symbol.address < section.getAddress()) continue;
    uint64_t offset = symbol.address-section.getAddress();
    if (offset >= section.getSize() || symbol.size > section.getSize()-offset) continue;
    auto data = section.getContents();
    if (!data) return data.takeError();
    // NOBITS has an address range but no executable contents.
    if (data->size() < offset+symbol.size) continue;
    return ArrayRef<uint8_t>(reinterpret_cast<const uint8_t *>(data->data()+offset), symbol.size);
  }
  return createStringError(inconvertibleErrorCode(), "symbol has no file bytes: %s",
                           symbol.name.c_str());
}
} // namespace asm_lifter
