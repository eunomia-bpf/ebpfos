// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "asm_object.h"
#include "../sections/native_sections.h"
#include "llvm/MC/MCObjectFileInfo.h"
#include "llvm/MC/MCSectionELF.h"
#include "llvm/MC/MCParser/MCAsmParser.h"
#include "llvm/MC/MCParser/MCTargetAsmParser.h"
#include "llvm/MC/MCStreamer.h"
#include "llvm/Support/SourceMgr.h"

namespace asm_lifter {
// Read module-level assembler definitions structurally. An assignment is not
// a function prototype, and a weak alias can be overridden by the link.
struct ModuleSymbols {
  std::map<std::string,std::string> aliases;
  std::set<std::string> labels,weak;
  std::set<std::string> bindings;
  std::set<std::string> references;
  bool parseFailed=false;
  unsigned diagnostics=0;
};
inline ModuleSymbols readModuleSymbols(StringRef text) {
  struct Streamer final : MCStreamer {
    ModuleSymbols result;
    explicit Streamer(MCContext &context):MCStreamer(context) {}
    void visitUsedSymbol(const MCSymbol &symbol) override {
      if (!symbol.getName().empty()) result.references.insert(symbol.getName().str());
    }
    bool emitSymbolAttribute(MCSymbol *symbol,MCSymbolAttr attr) override {
      result.bindings.insert(symbol->getName().str());
      if (attr==MCSA_Weak || attr==MCSA_WeakReference)
        result.weak.insert(symbol->getName().str());
      return true;
    }
    void emitCommonSymbol(MCSymbol *symbol,uint64_t,Align) override {result.bindings.insert(symbol->getName().str());}
    void emitZerofill(MCSection *,MCSymbol *symbol,uint64_t,Align,SMLoc) override {
      if(symbol)result.bindings.insert(symbol->getName().str());
    }
    void emitWeakReference(MCSymbol *alias,const MCSymbol *symbol) override {
      result.bindings.insert(alias->getName().str());
      result.bindings.insert(symbol->getName().str());
      result.weak.insert(alias->getName().str());
    }
    void emitELFSymverDirective(const MCSymbol *,StringRef,bool) override {
      // Versioned binding cannot be compared as an unversioned C import.
      result.parseFailed=true;
    }
    void emitBytes(StringRef) override {}
    void emitValueImpl(const MCExpr *value,unsigned,SMLoc=SMLoc()) override {
      // Linux consumes export records while linking/loading; their addresses
      // register symbols, rather than dispatching calls from this component.
      auto *section=dyn_cast_or_null<MCSectionELF>(getCurrentSectionOnly());
      if (!section || !ebpfos::isExportRecordSection(section->getName())) visitUsedExpr(*value);
    }
    void emitInstruction(const MCInst &instruction,const MCSubtargetInfo &) override {
      for(const auto &operand:instruction)if(operand.isExpr())visitUsedExpr(*operand.getExpr());
    }
    void emitLabel(MCSymbol *symbol,SMLoc loc=SMLoc()) override {
      if (!symbol->getName().empty()) result.labels.insert(symbol->getName().str());
      result.bindings.insert(symbol->getName().str());
      MCStreamer::emitLabel(symbol,loc);
    }
    void emitAssignment(MCSymbol *symbol,const MCExpr *value) override {
      visitUsedExpr(*value);
      result.bindings.insert(symbol->getName().str());
      result.aliases.erase(symbol->getName().str());
      if (auto *target=dyn_cast<MCSymbolRefExpr>(value))
        if (target->getKind()==MCSymbolRefExpr::VK_None)
          result.aliases[symbol->getName().str()]=target->getSymbol().getName().str();
      MCStreamer::emitAssignment(symbol,value);
    }
  };
  InitializeAllTargetInfos();InitializeAllTargetMCs();InitializeAllAsmParsers();
  Triple triple("x86_64-pc-linux-gnu");MCTargetOptions options;std::string error;
  auto *target=TargetRegistry::lookupTarget(triple.str(),error);
  if (!target) report_fatal_error(StringRef(error));
  std::unique_ptr<MCRegisterInfo> registers(target->createMCRegInfo(triple.str()));
  std::unique_ptr<MCAsmInfo> assembly(target->createMCAsmInfo(*registers,triple.str(),options));
  std::unique_ptr<MCSubtargetInfo> subtarget(target->createMCSubtargetInfo(triple.str(),"x86-64",""));
  std::unique_ptr<MCInstrInfo> opcodes(target->createMCInstrInfo());
  SourceMgr source;unsigned diagnostics=0;
  source.setDiagHandler([](const SMDiagnostic &,void *state) {
    ++*static_cast<unsigned *>(state);
  },&diagnostics);
  source.AddNewSourceBuffer(MemoryBuffer::getMemBufferCopy(text,"module-assembly"),SMLoc());
  MCContext context(triple,assembly.get(),registers.get(),subtarget.get(),&source,&options);
  auto objectInfo=std::unique_ptr<MCObjectFileInfo>(target->createMCObjectFileInfo(context,false));
  context.setObjectFileInfo(objectInfo.get());
  Streamer streamer(context);
  std::unique_ptr<MCAsmParser> parser(createMCAsmParser(source,context,streamer,*assembly));
  std::unique_ptr<MCTargetAsmParser> targetParser(target->createMCAsmParser(
      *subtarget,*parser,*opcodes,options));
  if (!targetParser) report_fatal_error("missing module assembly parser");
  parser->setTargetParser(*targetParser);
  streamer.result.parseFailed|=parser->Run(false);
  streamer.result.diagnostics=diagnostics;
  return std::move(streamer.result);
}
}
