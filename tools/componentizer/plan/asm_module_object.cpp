// SPDX-License-Identifier: GPL-2.0-only
// Assemble original module-level assembly, without compiling or rewriting C.
#include "asm_module_symbols.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/MC/MCAsmBackend.h"
#include "llvm/MC/MCCodeEmitter.h"
#include "llvm/MC/MCObjectWriter.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
int main(int argc,char **argv) {
  if (argc!=4) {errs()<<"usage: asm-module-object INPUT.bc OUTPUT.o REPORT.json\n";return 2;}
  LLVMContext ir;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,ir);
  if (!module) {diagnostic.print(argv[0],errs());return 1;}
  StringRef text=module->getModuleInlineAsm();
  auto definitions=asm_lifter::readModuleSymbols(text);
  if (definitions.parseFailed) {errs()<<"module assembly parse failed\n";return 1;}
  Triple triple("x86_64-pc-linux-gnu");MCTargetOptions options;std::string error;
  auto *target=TargetRegistry::lookupTarget(triple.str(),error);
  if (!target) {errs()<<error;return 1;}
  std::unique_ptr<MCRegisterInfo> registers(target->createMCRegInfo(triple.str()));
  std::unique_ptr<MCAsmInfo> assembly(target->createMCAsmInfo(*registers,triple.str(),options));
  std::unique_ptr<MCSubtargetInfo> subtarget(target->createMCSubtargetInfo(triple.str(),"x86-64",""));
  std::unique_ptr<MCInstrInfo> opcodes(target->createMCInstrInfo());
  SourceMgr source;source.AddNewSourceBuffer(MemoryBuffer::getMemBufferCopy(text,"module-assembly"),SMLoc());
  MCContext context(triple,assembly.get(),registers.get(),subtarget.get(),&source,&options);
  auto objectInfo=std::unique_ptr<MCObjectFileInfo>(target->createMCObjectFileInfo(context,false));
  context.setObjectFileInfo(objectInfo.get());
  std::error_code io;raw_fd_ostream output(argv[2],io);
  if (io) {errs()<<io.message();return 1;}
  auto backend=std::unique_ptr<MCAsmBackend>(target->createMCAsmBackend(*subtarget,*registers,options));
  auto writer=backend->createObjectWriter(output);
  auto emitter=std::unique_ptr<MCCodeEmitter>(target->createMCCodeEmitter(*opcodes,context));
  std::unique_ptr<MCStreamer> streamer(target->createMCObjectStreamer(triple,context,
      std::move(backend),std::move(writer),std::move(emitter),*subtarget,false,false,false));
  std::unique_ptr<MCAsmParser> parser(createMCAsmParser(source,context,*streamer,*assembly));
  std::unique_ptr<MCTargetAsmParser> targetParser(target->createMCAsmParser(*subtarget,*parser,*opcodes,options));
  parser->setTargetParser(*targetParser);
  if (parser->Run(false)) return 1;
  json::Array labels;for (auto &label:definitions.labels) labels.push_back(label);
  json::Object aliases;for (auto &alias:definitions.aliases) aliases[alias.first]=alias.second;
  raw_fd_ostream report(argv[3],io);if (io) {errs()<<io.message();return 1;}
  report<<formatv("{0:2}\n",json::Value(json::Object{{"source",module->getSourceFileName()},
      {"input",argv[1]},{"labels",std::move(labels)},{"aliases",std::move(aliases)}}));
}
