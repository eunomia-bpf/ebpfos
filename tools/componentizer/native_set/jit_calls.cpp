// SPDX-License-Identifier: GPL-2.0-only
// Decode the real loaded x86 JIT image; byte scanning is not instruction decoding.
#include "llvm/TargetParser/Triple.h"
#include "llvm/MC/MCAsmInfo.h"
#include "llvm/MC/MCContext.h"
#include "llvm/MC/MCDisassembler/MCDisassembler.h"
#include "llvm/MC/MCInstrInfo.h"
#include "llvm/MC/MCRegisterInfo.h"
#include "llvm/MC/MCSubtargetInfo.h"
#include "llvm/MC/TargetRegistry.h"
#include "llvm/Support/TargetSelect.h"
#include "llvm/Support/raw_ostream.h"
#include <fstream>
#include <map>
#include <memory>
#include <sstream>
#include <vector>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=4){errs()<<"usage: jit-calls PREFIX.jit PREFIX.functions.csv KALLSYMS\n";return 2;}
  std::ifstream binary(argv[1],std::ios::binary),functions(argv[2]),symbols(argv[3]);
  if(!binary || !functions || !symbols)return 2;
  std::vector<uint8_t> bytes((std::istreambuf_iterator<char>(binary)),{});
  std::map<uint64_t,std::string> names;std::string line;
  while(std::getline(symbols,line)){std::istringstream row(line);uint64_t a;char kind;std::string name;
    if(row>>std::hex>>a>>kind>>name)if(a && (kind=='t'||kind=='T'))names.emplace(a,name);
  }
  if(names.empty()){errs()<<"no visible executable kernel symbols\n";return 3;}
  InitializeAllTargetInfos();InitializeAllTargetMCs();InitializeAllDisassemblers();
  std::string error;auto *target=TargetRegistry::lookupTarget("x86_64-pc-linux",error);if(!target)return 3;
  MCTargetOptions options;
  std::unique_ptr<MCRegisterInfo> registers(target->createMCRegInfo("x86_64-pc-linux"));
  std::unique_ptr<MCAsmInfo> assembly(target->createMCAsmInfo(*registers,"x86_64-pc-linux",options));
  std::unique_ptr<MCSubtargetInfo> subtarget(target->createMCSubtargetInfo("x86_64-pc-linux","generic",""));
  std::unique_ptr<MCInstrInfo> instructions(target->createMCInstrInfo());
  MCContext context(Triple("x86_64-pc-linux"),assembly.get(),registers.get(),subtarget.get());
  std::unique_ptr<MCDisassembler> decoder(target->createMCDisassembler(*subtarget,context));
  outs()<<"program,function_address,offset,bytes,kind,target,symbol\n";
  std::getline(functions,line);uint64_t expected=0;
  while(std::getline(functions,line)) {
    for(auto &c:line)if(c==',')c=' ';std::istringstream row(line);
    uint64_t id,offset,address,length;if(!(row>>id>>offset>>address>>length) || !address ||
        offset!=expected || length>bytes.size()-expected)return 4;
    expected+=length;
    for(uint64_t pc=0;pc<length;) {
      MCInst instruction;uint64_t size=0;
      if(decoder->getInstruction(instruction,size,ArrayRef<uint8_t>(bytes).slice(offset+pc,length-pc),address+pc,nulls())!=MCDisassembler::Success || !size)return 5;
      auto &description=instructions->get(instruction.getOpcode());
      if(description.isCall()) {
        uint64_t destination=0;StringRef kind="indirect";
        if(instructions->getName(instruction.getOpcode())=="CALL64pcrel32" && instruction.getNumOperands()==1 && instruction.getOperand(0).isImm()) {
          destination=address+pc+size+instruction.getOperand(0).getImm();kind="direct";
        }
        auto found=names.find(destination);
        outs()<<id<<','<<address<<','<<pc<<','<<size<<','<<kind<<','<<destination<<','<<(found==names.end()?"":found->second)<<'\n';
      }
      pc+=size;
    }
  }
  return expected==bytes.size()?0:4;
}
