// SPDX-License-Identifier: GPL-2.0-only
#include "bpf_spill_layout.h"
#include "llvm/CodeGen/MachineInstrBuilder.h"
#include "llvm/CodeGen/MachineModuleInfo.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/MC/TargetRegistry.h"
#include "llvm/Support/TargetSelect.h"
#include <cassert>
#include <memory>
using namespace llvm;
unsigned opcode(const TargetInstrInfo &info,StringRef name) {
 for(unsigned i=0;i<info.getNumOpcodes();++i)if(info.getName(i)==name)return i;
 llvm_unreachable("missing test target instruction");
}
int main() {
 InitializeAllTargetInfos();InitializeAllTargets();InitializeAllTargetMCs();
 std::string error;auto *target=TargetRegistry::lookupTarget("bpf",error);assert(target);
 TargetOptions options;std::unique_ptr<TargetMachine> tm(target->createTargetMachine("bpf","v4","",options,std::nullopt,std::nullopt));
 const char *cases[]={"scalar","wide","source-local","natural","overaligned","offset","other-opcode","memory-metadata","address-observer","unused","callee-save","stack-protector","other-stack","mixed"};
 std::puts("case,changed,narrow_slots");
 for(StringRef name:cases) {
  LLVMContext context;Module module("spills",context);module.setDataLayout(tm->createDataLayout());module.setTargetTriple("bpf");
  auto *function=Function::Create(FunctionType::get(Type::getVoidTy(context),false),GlobalValue::ExternalLinkage,"control",module);
  IRBuilder<> ir(BasicBlock::Create(context,"entry",function));ir.CreateRetVoid();
  MachineModuleInfo info(static_cast<LLVMTargetMachine *>(tm.get()));auto &machine=info.getOrCreateMachineFunction(*function);
  auto *block=machine.CreateMachineBasicBlock();machine.push_back(block);auto &frame=machine.getFrameInfo();
  const auto &instructions=*machine.getSubtarget().getInstrInfo();const auto &registers=*machine.getSubtarget().getRegisterInfo();
  unsigned word=0;for(unsigned i=1;i<registers.getNumRegs();++i)if(StringRef(registers.getName(i))=="W1")word=i;assert(word);
  unsigned size=name=="wide"?8:4;Align alignment(name=="natural"?4:name=="overaligned"?16:8);
  int slot=name=="source-local"?frame.CreateStackObject(size,alignment,false):frame.CreateSpillStackObject(size,alignment);
  if(name=="other-stack")frame.setStackID(slot,1);
  if(name=="stack-protector")frame.setStackProtectorIndex(slot);
  if(name=="callee-save"){CalleeSavedInfo saved(word);saved.setFrameIdx(slot);frame.getCalleeSavedInfo().push_back(saved);}
  auto add=[&](int index,StringRef op="STW32",int offset=0) {
   auto built=BuildMI(*block,block->end(),DebugLoc(),instructions.get(opcode(instructions,op)));
   built.addReg(word,op=="LDW32"?RegState::Define:0).addFrameIndex(index).addImm(offset);
   return built;
  };
  if(name!="unused") {
   auto built=add(slot,name=="other-opcode"?"STH32":"STW32",name=="offset"?4:0);
   if(name=="memory-metadata")built.addMemOperand(machine.getMachineMemOperand(MachinePointerInfo::getFixedStack(machine,slot),MachineMemOperand::MOStore,4,alignment));
   if(name=="address-observer")BuildMI(*block,block->end(),DebugLoc(),instructions.get(TargetOpcode::COPY)).addReg(word,RegState::Define).addFrameIndex(slot);
   add(slot,"LDW32");
  }
  int wide=-1;
  if(name=="mixed"){wide=frame.CreateSpillStackObject(8,Align(8));add(wide);for(unsigned i=0;i<15;++i)add(frame.CreateSpillStackObject(4,Align(8)));}
  SmallVector<unsigned,32> opcodes,regs;SmallVector<int64_t,32> immediates;
  for(auto &instruction:*block){opcodes.push_back(instruction.getOpcode());for(auto &operand:instruction.operands()){if(operand.isReg())regs.push_back(operand.getReg());if(operand.isImm())immediates.push_back(operand.getImm());}}
  NaturalSpillAlignment pass;bool changed=pass.runOnMachineFunction(machine);bool expected=name=="scalar" || name=="mixed";assert(changed==expected);
  if(expected){assert(frame.isDeadObjectIndex(slot));if(wide>=0)assert(!frame.isDeadObjectIndex(wide) && frame.getObjectAlign(wide)==Align(8) && frame.getObjectSize(wide)==8);}
  else assert(!frame.isDeadObjectIndex(slot) && frame.getObjectAlign(slot)==alignment && frame.getObjectSize(slot)==size);
  unsigned at=0,reg=0,imm=0,narrow=0;
  for(auto &instruction:*block){assert(instruction.getOpcode()==opcodes[at++]);for(auto &operand:instruction.operands()){if(operand.isReg())assert(operand.getReg()==regs[reg++]);if(operand.isImm())assert(operand.getImm()==immediates[imm++]);if(operand.isFI())assert(!frame.isDeadObjectIndex(operand.getIndex()));}}
  for(int i=0;i<frame.getObjectIndexEnd();++i)if(!frame.isDeadObjectIndex(i) && frame.isSpillSlotObjectIndex(i) && frame.getObjectSize(i)==4 && frame.getObjectAlign(i)==Align(4))++narrow;
  assert(!pass.runOnMachineFunction(machine));std::printf("%s,%d,%u\n",name.str().c_str(),changed,narrow);
 }
}
