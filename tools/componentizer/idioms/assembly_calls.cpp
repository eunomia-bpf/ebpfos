// SPDX-License-Identifier: GPL-2.0-only
// Read-only MC dependency inventory, not an assembly lifter or code generator.
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/MC/MCAsmInfo.h"
#include "llvm/MC/MCContext.h"
#include "llvm/MC/MCExpr.h"
#include "llvm/MC/MCInst.h"
#include "llvm/MC/MCInstrInfo.h"
#include "llvm/MC/MCObjectFileInfo.h"
#include "llvm/MC/MCParser/MCAsmParser.h"
#include "llvm/MC/MCParser/MCTargetAsmParser.h"
#include "llvm/MC/MCRegisterInfo.h"
#include "llvm/MC/MCStreamer.h"
#include "llvm/MC/MCSubtargetInfo.h"
#include "llvm/MC/MCSymbol.h"
#include "llvm/MC/TargetRegistry.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/TargetSelect.h"
#include "llvm/TargetParser/Triple.h"
#include <map>
#include <memory>
#include <set>
using namespace llvm;
namespace {
struct Transfer { std::string kind, opcode, target, expression; bool temporary=false; };
struct Streamer final : MCStreamer {
  const MCInstrInfo &opcodes;
  std::vector<Transfer> transfers;
  std::set<std::string> labels;
  unsigned instructions=0, dataEmissions=0;
  Streamer(MCContext &context,const MCInstrInfo &info):MCStreamer(context),opcodes(info) {}
  bool emitSymbolAttribute(MCSymbol *,MCSymbolAttr) override {return true;}
  void emitCommonSymbol(MCSymbol *,uint64_t,Align) override {++dataEmissions;}
  void emitZerofill(MCSection *,MCSymbol *,uint64_t,Align,SMLoc) override {++dataEmissions;}
  void emitBytes(StringRef) override {++dataEmissions;}
  void emitValueImpl(const MCExpr *,unsigned,SMLoc=SMLoc()) override {++dataEmissions;}
  void emitLabel(MCSymbol *symbol,SMLoc loc=SMLoc()) override {
    labels.insert(symbol->getName().str()); MCStreamer::emitLabel(symbol,loc);
  }
  void emitInstruction(const MCInst &instruction,const MCSubtargetInfo &) override {
    ++instructions;
    const auto &description=opcodes.get(instruction.getOpcode());
    if (!description.isCall() && !description.isBranch()) return;
    Transfer call{description.isCall()?"call":description.isConditionalBranch()?"conditional_branch":"unconditional_branch",
                  opcodes.getName(instruction.getOpcode()).str(),"","",false};
    // Only a single symbol expression is a named dependency. Registers,
    // memory operands, immediate addresses and arithmetic expressions remain
    // unresolved. Numeric/local labels are identified after parsing.
    bool symbolic=instruction.getNumOperands() && instruction.getOperand(0).isExpr();
    if (description.isCall()) symbolic &= instruction.getNumOperands()==1;
    else for (unsigned i=1;i<instruction.getNumOperands();++i)
      symbolic &= instruction.getOperand(i).isImm();
    if (symbolic) {
      const MCExpr *expression=instruction.getOperand(0).getExpr();
      raw_string_ostream text(call.expression); expression->print(text,nullptr);
      if (auto *symbol=dyn_cast<MCSymbolRefExpr>(expression)) {
        StringRef name=symbol->getSymbol().getName();
        call.temporary=symbol->getSymbol().isTemporary();
        if (!name.contains('$') && !name.contains('{') && !name.contains('}'))
          call.target=name.str();
      }
    }
    transfers.push_back(std::move(call));
  }
};

class Decoder {
  Triple triple{"x86_64-pc-linux-gnu"};
  const Target *target;
  MCTargetOptions options;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCAsmInfo> assembly;
  std::unique_ptr<MCInstrInfo> opcodes;
  std::unique_ptr<MCSubtargetInfo> subtarget;
public:
  Decoder() {
    InitializeAllTargetInfos(); InitializeAllTargetMCs(); InitializeAllAsmParsers();
    std::string error; target=TargetRegistry::lookupTarget(triple.str(),error);
    if (!target) report_fatal_error("missing x86 MC target");
    registers.reset(target->createMCRegInfo(triple.str()));
    assembly.reset(target->createMCAsmInfo(*registers,triple.str(),options));
    opcodes.reset(target->createMCInstrInfo());
    subtarget.reset(target->createMCSubtargetInfo(triple.str(),"x86-64",""));
    if (!assembly || !opcodes || !subtarget) report_fatal_error("missing x86 MC facilities");
  }
  json::Object decode(StringRef text,unsigned dialect,bool inlineTemplate) {
    SourceMgr source;
    unsigned diagnostics=0;
    source.setDiagHandler([](const SMDiagnostic &,void *count) {
      ++*static_cast<unsigned *>(count);
    },&diagnostics);
    source.AddNewSourceBuffer(MemoryBuffer::getMemBufferCopy(text),SMLoc());
    MCContext context(triple,assembly.get(),registers.get(),subtarget.get(),&source,&options);
    std::unique_ptr<MCObjectFileInfo> object(target->createMCObjectFileInfo(context,false));
    context.setObjectFileInfo(object.get());
    Streamer streamer(context,*opcodes);
    std::unique_ptr<MCAsmParser> parser(createMCAsmParser(source,context,streamer,*assembly));
    std::unique_ptr<MCTargetAsmParser> targetParser(target->createMCAsmParser(*subtarget,*parser,*opcodes,options));
    if (!targetParser) report_fatal_error("missing x86 assembler parser");
    parser->setTargetParser(*targetParser); parser->setAssemblerDialect(dialect);
    bool failed=parser->Run(false);
    json::Array calls,branches;
    for (const auto &call:streamer.transfers) {
      json::Object item{{"kind",call.kind},{"opcode",call.opcode},{"symbol",call.target},
          {"expression",call.expression},{"local_label",streamer.labels.count(call.target)!=0},
          {"temporary_symbol",call.temporary}};
      (call.kind=="call"?calls:branches).push_back(std::move(item));
    }
    // Raw LLVM operand templates are not expanded, bound or fabricated here.
    // Even a syntactically accepted template cannot certify complete decoding.
    // The dollar marker is conservative: escaped literal dollars also flag
    // the block. It is not a count of proven operand substitutions.
    return json::Object{{"mc_parse_failed",failed},{"diagnostics",diagnostics},
      {"unexpanded_template",inlineTemplate && text.contains('$')},
      {"instruction_count",streamer.instructions},{"data_emissions",streamer.dataEmissions},
      {"calls",std::move(calls)},{"branches",std::move(branches)}};
  }
};
} // namespace

int main(int argc,char **argv) {
  if (argc!=3) {errs()<<"usage: assembly-calls ORIGINAL.bc OUTPUT.json\n";return 2;}
  LLVMContext context; SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if (!module) {error.print(argv[0],errs());return 1;}
  if (Triple(module->getTargetTriple()).getArch()!=Triple::x86_64) {
    errs()<<"assembly-call census currently requires x86_64 IR\n";return 1;
  }
  Decoder decoder;
  std::map<std::pair<std::string,unsigned>,json::Object> cache;
  json::Array sites;
  for (Function &function:*module) {
    unsigned ordinal=0;
    for (Instruction &instruction:instructions(function)) {
      ++ordinal;
      auto *call=dyn_cast<CallBase>(&instruction);
      if (!call || !call->isInlineAsm()) continue;
      auto *assembly=cast<InlineAsm>(call->getCalledOperand());
      auto key=std::make_pair(assembly->getAsmString(),unsigned(assembly->getDialect()));
      auto found=cache.find(key);
      if (found==cache.end()) found=cache.emplace(key,decoder.decode(key.first,key.second,true)).first;
      json::Object site=found->second;
      site["function"]=function.getName().str();site["instruction"]=ordinal;
      site["assembly"]=assembly->getAsmString();site["constraints"]=assembly->getConstraintString();
      sites.push_back(std::move(site));
    }
  }
  json::Object result{{"schema",1},{"measurement_only",true},{"inline_sites",std::move(sites)},
    {"module_assembly",decoder.decode(module->getModuleInlineAsm(),0,false)}};
  std::error_code io;raw_fd_ostream output(argv[2],io);
  if (io) {errs()<<io.message();return 1;}
  output<<formatv("{0:2}\n",json::Value(std::move(result)));
  return 0;
}
