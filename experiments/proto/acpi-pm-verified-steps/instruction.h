// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Object/ObjectFile.h"
#include "llvm/MC/MCAsmInfo.h"
#include "llvm/MC/MCContext.h"
#include "llvm/MC/MCInst.h"
#include "llvm/MC/MCInstrInfo.h"
#include "llvm/MC/MCRegisterInfo.h"
#include "llvm/MC/MCSubtargetInfo.h"
#include "llvm/MC/MCDisassembler/MCDisassembler.h"
#include "llvm/MC/TargetRegistry.h"
#include "llvm/Support/TargetSelect.h"
// Decode the selected source's native object, not its assembly template text.
static void decodePorts(StringRef path) {
 InitializeNativeTarget();InitializeNativeTargetDisassembler();
 Triple triple("x86_64-pc-linux-gnu");std::string error;auto *target=TargetRegistry::lookupTarget(triple.str(),error);if(!target)report_fatal_error(StringRef(error));MCTargetOptions options;
 std::unique_ptr<MCRegisterInfo> regs(target->createMCRegInfo(triple.str()));
 std::unique_ptr<MCAsmInfo> assembly(target->createMCAsmInfo(*regs,triple.str(),options));
 std::unique_ptr<MCSubtargetInfo> sub(target->createMCSubtargetInfo(triple.str(),"x86-64",""));
 std::unique_ptr<MCInstrInfo> info(target->createMCInstrInfo());MCContext context(triple,assembly.get(),regs.get(),sub.get(),nullptr,&options);
 std::unique_ptr<MCDisassembler> decoder(target->createMCDisassembler(*sub,context));auto binary=cantFail(object::ObjectFile::createObjectFile(path));unsigned count=0;
 outs()<<"port_site,opcode,uses,defines\n";
 for(auto section:binary.getBinary()->sections())if(section.isText()) {
  auto content=cantFail(section.getContents());ArrayRef<uint8_t> bytes((const uint8_t *)content.data(),content.size());uint64_t offset=0;
  while(offset<bytes.size()) {
   MCInst inst;uint64_t size=0;if(decoder->getInstruction(inst,size,bytes.drop_front(offset),offset,nulls())!=MCDisassembler::Success || !size)report_fatal_error("Source object decode failed");offset+=size;
   auto name=info->getName(inst.getOpcode());if(name.starts_with("IN") && info->get(inst.getOpcode()).mayLoad())report_fatal_error("Unexpected memory input instruction");
   if(name=="IN32rr") {
    auto &desc=info->get(inst.getOpcode());std::string uses,defs;for(auto r:desc.implicit_uses())uses+=regs->getName(r);for(auto r:desc.implicit_defs())defs+=regs->getName(r);
    if(uses!="DX" || defs!="EAX")report_fatal_error("Unexpected IN32 register effects");outs()<<count++<<","<<name<<","<<uses<<","<<defs<<"\n";
   }
  }
 }
 if(count!=3)report_fatal_error("Selected object must contain three IN32rr sites");
}
