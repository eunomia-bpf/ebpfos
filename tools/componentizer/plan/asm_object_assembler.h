// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_lifter.h"
#include "llvm/MC/MCAsmBackend.h"
#include "llvm/MC/MCCodeEmitter.h"
#include "llvm/MC/MCObjectWriter.h"
#include "llvm/Object/ObjectFile.h"

namespace asm_lifter {
// Assemble a complete LLVM inline template, including Linux metadata, in
// memory. The resulting bytes/relocations, not template spelling, establish
// the instructions executed around a literal call.
inline Expected<object::OwningBinary<object::ObjectFile>> assembleTemplate(StringRef text) {
  InitializeAllTargetInfos();InitializeAllTargetMCs();InitializeAllAsmParsers();
  Triple triple("x86_64-pc-linux-gnu");MCTargetOptions options;std::string error;
  auto *target=TargetRegistry::lookupTarget(triple.str(),error);
  if (!target) return createStringError(inconvertibleErrorCode(),error);
  std::unique_ptr<MCRegisterInfo> registers(target->createMCRegInfo(triple.str()));
  std::unique_ptr<MCAsmInfo> assembly(target->createMCAsmInfo(*registers,triple.str(),options));
  std::unique_ptr<MCSubtargetInfo> subtarget(target->createMCSubtargetInfo(triple.str(),"x86-64",""));
  std::unique_ptr<MCInstrInfo> opcodes(target->createMCInstrInfo());
  SourceMgr source;source.setDiagHandler([](const SMDiagnostic &,void *) {});
  source.AddNewSourceBuffer(MemoryBuffer::getMemBufferCopy(text,"caller-template"),SMLoc());
  MCContext context(triple,assembly.get(),registers.get(),subtarget.get(),&source,&options);
  auto objectInfo=std::unique_ptr<MCObjectFileInfo>(target->createMCObjectFileInfo(context,false));
  context.setObjectFileInfo(objectInfo.get());
  SmallVector<char,256> bytes;raw_svector_ostream output(bytes);
  auto backend=std::unique_ptr<MCAsmBackend>(target->createMCAsmBackend(*subtarget,*registers,options));
  auto writer=backend->createObjectWriter(output);
  auto emitter=std::unique_ptr<MCCodeEmitter>(target->createMCCodeEmitter(*opcodes,context));
  std::unique_ptr<MCStreamer> streamer(target->createMCObjectStreamer(triple,context,
      std::move(backend),std::move(writer),std::move(emitter),*subtarget,false,false,false));
  std::unique_ptr<MCAsmParser> parser(createMCAsmParser(source,context,*streamer,*assembly));
  std::unique_ptr<MCTargetAsmParser> targetParser(target->createMCAsmParser(*subtarget,*parser,*opcodes,options));
  parser->setTargetParser(*targetParser);
  if (parser->Run(false)) return createStringError(inconvertibleErrorCode(),"caller template did not assemble");
  auto buffer=MemoryBuffer::getMemBufferCopy(StringRef(bytes.data(),bytes.size()),"caller-template.o");
  auto object=object::ObjectFile::createObjectFile(buffer->getMemBufferRef());
  if (!object) return object.takeError();
  return object::OwningBinary<object::ObjectFile>(std::move(*object),std::move(buffer));
}
} // namespace asm_lifter
