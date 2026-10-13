// SPDX-License-Identifier: GPL-2.0-only
#ifndef EBPFOS_IMAGE_NONNULL_ASSEMBLY_H
#define EBPFOS_IMAGE_NONNULL_ASSEMBLY_H
#include "assembly_dependencies.h"
#include "../plan/asm_direction_flag.h"
#include "llvm/ADT/StringMap.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/MC/MCSection.h"

namespace ebpfos {
// These are source call/address uses, not pointer contracts. A target named
// only by assembler cannot be inferred from its ordinary LLVM callers alone.
struct ImageNonnullAssembly {
  std::set<std::string> targets;
  std::set<std::string> unresolvedSources;
  unsigned templates = 0, failedTemplates = 0, unresolvedTransfers = 0;
  unsigned references = 0, moduleDiagnostics = 0, rawCodeTemplates = 0;
  bool moduleCodeBytes = false;
  bool moduleFailed = false;
  bool openExportedScope = false;
  bool opens(const llvm::Function &function) const {
    if (targets.count(function.getName().str()) ||
        (openExportedScope && !function.hasLocalLinkage())) return true;
    // LTO may rename a local IR definition while assembly still names its
    // source symbol. Debug identities close that gap conservatively; same
    // source names in different units may lose inference, never gain it.
    if (auto *scope = function.getSubprogram())
      return targets.count(scope->getLinkageName().str()) || targets.count(scope->getName().str());
    return false;
  }
};
namespace image_nonnull_assembly_detail {
using namespace llvm;
struct References {
  std::set<std::string> names;
  bool failed = false, opaqueExpression = false, rawCode = false;
  unsigned diagnostics = 0;
};
// Read references in instruction operands, data emissions and assignments.
// Parsing expressions also covers aliases, relocations and symbol arithmetic;
// strings in comments/data are never searched for source names.
class ReferenceDecoder {
  Triple triple{"x86_64-pc-linux-gnu"};
  const Target *target = nullptr;
  MCTargetOptions options;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCAsmInfo> assembly;
  std::unique_ptr<MCInstrInfo> opcodes;
  std::unique_ptr<MCSubtargetInfo> subtarget;
  struct Streamer final : MCStreamer {
    References result;
    explicit Streamer(MCContext &context) : MCStreamer(context) {}
    void reference(const MCExpr *expression) {
      if (!expression) return;
      if (auto *symbol = dyn_cast<MCSymbolRefExpr>(expression)) {
        if (!symbol->getSymbol().isTemporary()) result.names.insert(symbol->getSymbol().getName().str());
      } else if (auto *binary = dyn_cast<MCBinaryExpr>(expression)) {
        reference(binary->getLHS()); reference(binary->getRHS());
      } else if (auto *unary = dyn_cast<MCUnaryExpr>(expression)) reference(unary->getSubExpr());
      else if (expression->getKind() == MCExpr::Target) result.opaqueExpression = true;
    }
    bool emitSymbolAttribute(MCSymbol *symbol,MCSymbolAttr) override {
      if (!symbol->isTemporary()) result.names.insert(symbol->getName().str());
      return true;
    }
    void emitCommonSymbol(MCSymbol *symbol,uint64_t,Align) override {
      if (!symbol->isTemporary()) result.names.insert(symbol->getName().str());
    }
    void emitZerofill(MCSection *,MCSymbol *symbol,uint64_t,Align,SMLoc) override {
      if (symbol && !symbol->isTemporary()) result.names.insert(symbol->getName().str());
    }
    void codeBytes() {
      auto *section = getCurrentSectionOnly();
      if (!section || section->getKind().isText()) result.rawCode = true;
    }
    void emitBytes(StringRef bytes) override {if (!bytes.empty()) codeBytes();}
    void emitValueImpl(const MCExpr *expression,unsigned size,SMLoc=SMLoc()) override {
      reference(expression);if (size) codeBytes();
    }
    void emitInstruction(const MCInst &instruction,const MCSubtargetInfo &) override {
      for (const MCOperand &operand : instruction)
        if (operand.isExpr()) reference(operand.getExpr());
    }
    void emitAssignment(MCSymbol *symbol,const MCExpr *expression) override {
      reference(expression);
      if (!symbol->isTemporary()) result.names.insert(symbol->getName().str());
      MCStreamer::emitAssignment(symbol,expression);
    }
    void emitLabel(MCSymbol *symbol,SMLoc location=SMLoc()) override {
      if (!symbol->isTemporary()) result.names.insert(symbol->getName().str());
      MCStreamer::emitLabel(symbol,location);
    }
  };
public:
  ReferenceDecoder() {
    static const bool initialized = [] {
      InitializeAllTargetInfos();InitializeAllTargetMCs();InitializeAllAsmParsers();return true;
    }();
    (void)initialized;
    std::string error;target = TargetRegistry::lookupTarget(triple.str(),error);
    if (!target) report_fatal_error(StringRef(error));
    registers.reset(target->createMCRegInfo(triple.str()));
    assembly.reset(target->createMCAsmInfo(*registers,triple.str(),options));
    opcodes.reset(target->createMCInstrInfo());
    subtarget.reset(target->createMCSubtargetInfo(triple.str(),"x86-64",""));
    if (!registers || !assembly || !opcodes || !subtarget) report_fatal_error("missing assembly reference parser");
  }
  References decode(StringRef text,unsigned dialect,bool includeTemporary=false) {
    SourceMgr source;unsigned diagnostics = 0;
    source.setDiagHandler([](const SMDiagnostic &,void *state) {++*static_cast<unsigned *>(state);},&diagnostics);
    source.AddNewSourceBuffer(MemoryBuffer::getMemBufferCopy(text),SMLoc());
    MCContext context(triple,assembly.get(),registers.get(),subtarget.get(),&source,&options);
    std::unique_ptr<MCObjectFileInfo> object(target->createMCObjectFileInfo(context,false));
    context.setObjectFileInfo(object.get());
    Streamer streamer(context);
    std::unique_ptr<MCAsmParser> parser(createMCAsmParser(source,context,streamer,*assembly));
    std::unique_ptr<MCTargetAsmParser> targetParser(target->createMCAsmParser(*subtarget,*parser,*opcodes,options));
    if (!targetParser) report_fatal_error("missing assembly reference target parser");
    parser->setTargetParser(*targetParser);parser->setAssemblerDialect(dialect);
    streamer.result.failed = parser->Run(false);
    // Some default streamer callbacks (weak aliases and symbol versions)
    // emit nothing. Their parsed symbol operands still live in MCContext.
    // Retention storage additionally needs assembler-local names; callable
    // entry analysis continues to exclude temporary labels by default.
    for(auto &symbol:context.getSymbols())
      if(includeTemporary || !symbol.getValue()->isTemporary())
        streamer.result.names.insert(symbol.getKey().str());
    streamer.result.diagnostics = diagnostics;
    return std::move(streamer.result);
  }
};
} // namespace image_nonnull_assembly_detail

inline ImageNonnullAssembly collectImageNonnullAssembly(llvm::Module &module) {
  using namespace llvm;
  ImageNonnullAssembly result;
  assembly_dependencies::Decoder transfers;
  image_nonnull_assembly_detail::ReferenceDecoder references;
  auto moduleReferences = references.decode(module.getModuleInlineAsm(),0);
  auto moduleTransfers = transfers.decode(module.getModuleInlineAsm(),0);
  for (const auto &transfer : moduleTransfers.transfers)
    if (!transfer.local && !transfer.temporary) {
      if (!transfer.target.empty()) moduleReferences.names.insert(transfer.target);
      else ++result.unresolvedTransfers;
    }
  result.moduleFailed = moduleTransfers.failed || moduleReferences.failed || moduleReferences.opaqueExpression;
  result.moduleDiagnostics = moduleReferences.diagnostics;
  result.moduleCodeBytes = moduleReferences.rawCode;
  result.openExportedScope |= result.moduleFailed || result.unresolvedTransfers || result.moduleCodeBytes;
  if (result.openExportedScope) result.unresolvedSources.insert("<module>");
  result.targets.insert(moduleReferences.names.begin(),moduleReferences.names.end());
  struct Template {std::set<std::string> names; bool failed = false, rawCode = false; unsigned unknown = 0;};
  StringMap<Template> cache;
  for (Function &function : module) for (Instruction &instruction : instructions(function)) {
    auto *call = dyn_cast<CallBase>(&instruction);
    auto *assembly = call ? dyn_cast<InlineAsm>(call->getCalledOperand()) : nullptr;
    if (!assembly || assembly->getAsmString().empty()) continue;
    std::string text;
    if (!asm_lifter::directionAssembly(*call,*assembly,text)) {
      ++result.failedTemplates;result.openExportedScope = true;
      result.unresolvedSources.insert(function.getName().str());continue;
    }
    std::string key = std::to_string(assembly->getDialect()) + ":" + text;
    auto [where,inserted] = cache.try_emplace(key);
    if (inserted) {
      ++result.templates;
      unsigned dialect = assembly->getDialect() == InlineAsm::AD_ATT ? 0 : 1;
      auto calls = transfers.decode(text,dialect);
      auto symbols = references.decode(text,dialect);
      where->second.failed = calls.failed || symbols.failed || symbols.opaqueExpression;
      where->second.names = std::move(symbols.names);
      where->second.rawCode = symbols.rawCode;
      if (symbols.rawCode) ++result.rawCodeTemplates;
      for (const auto &transfer : calls.transfers)
        if (!transfer.local && !transfer.temporary) {
          if (!transfer.target.empty()) where->second.names.insert(transfer.target);
          else ++where->second.unknown;
        }
      if (where->second.failed) ++result.failedTemplates;
      result.unresolvedTransfers += where->second.unknown;
    }
    result.targets.insert(where->second.names.begin(),where->second.names.end());
    result.openExportedScope |= where->second.failed || where->second.unknown || where->second.rawCode;
    if (where->second.failed || where->second.unknown || where->second.rawCode)
      result.unresolvedSources.insert(function.getName().str());
  }
  for (GlobalAlias &alias : module.aliases())
    if (result.targets.count(alias.getName().str()))
      if (auto *function = dyn_cast_or_null<Function>(alias.getAliaseeObject()))
        result.targets.insert(function->getName().str());
  result.references = result.targets.size();
  return result;
}
} // namespace ebpfos
#endif
