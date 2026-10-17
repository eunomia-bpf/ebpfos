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
static void decodeInstructions(StringRef path) {
 InitializeNativeTarget();InitializeNativeTargetDisassembler();Triple triple("x86_64-pc-linux-gnu");std::string error;auto *target=TargetRegistry::lookupTarget(triple.str(),error);if(!target)report_fatal_error(StringRef(error));MCTargetOptions options;
 std::unique_ptr<MCRegisterInfo> regs(target->createMCRegInfo(triple.str()));std::unique_ptr<MCAsmInfo> assembly(target->createMCAsmInfo(*regs,triple.str(),options));std::unique_ptr<MCSubtargetInfo> sub(target->createMCSubtargetInfo(triple.str(),"x86-64",""));std::unique_ptr<MCInstrInfo> info(target->createMCInstrInfo());MCContext context(triple,assembly.get(),regs.get(),sub.get(),nullptr,&options);std::unique_ptr<MCDisassembler> decoder(target->createMCDisassembler(*sub,context));auto binary=cantFail(object::ObjectFile::createObjectFile(path));unsigned tsc=0,gs32=0,gs64=0;
 outs()<<"instruction,operand_bits,segment,count\n";
 for(auto section:binary.getBinary()->sections())if(section.isText()) {
  auto content=cantFail(section.getContents());ArrayRef<uint8_t> bytes((const uint8_t *)content.data(),content.size());uint64_t offset=0;
  while(offset<bytes.size()) {
   MCInst inst;uint64_t size=0;if(decoder->getInstruction(inst,size,bytes.drop_front(offset),offset,nulls())!=MCDisassembler::Success || !size)report_fatal_error("Selected object decode failed");offset+=size;auto name=info->getName(inst.getOpcode());
   if(name=="RDTSC")tsc++;
   if((name=="MOV32rm" || name=="MOV64rm") && inst.getNumOperands()==6 && inst.getOperand(5).isReg() && StringRef(regs->getName(inst.getOperand(5).getReg()))=="GS") {if(name=="MOV32rm")gs32++;else gs64++;}
  }
 }
 outs()<<"RDTSC,64,none,"<<tsc<<"\nMOV32rm,32,GS,"<<gs32<<"\nMOV64rm,64,GS,"<<gs64<<"\n";
 if(tsc!=1 || gs32!=4 || gs64!=1)report_fatal_error("Unexpected source clock instruction set");
}
