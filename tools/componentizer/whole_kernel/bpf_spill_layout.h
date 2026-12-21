// SPDX-License-Identifier: GPL-2.0-only
// Pack isolated four-byte BPF scalar spills after wide frame objects.
#pragma once
#include "llvm/CodeGen/MachineFrameInfo.h"
#include "llvm/CodeGen/MachineFunctionPass.h"
#include "llvm/CodeGen/PseudoSourceValue.h"
#include "llvm/CodeGen/TargetInstrInfo.h"
#include "llvm/CodeGen/TargetRegisterInfo.h"
#include "llvm/Target/TargetMachine.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
namespace {
struct NaturalSpillAlignment : MachineFunctionPass {
 static char ID;
 NaturalSpillAlignment():MachineFunctionPass(ID){}
 bool runOnMachineFunction(MachineFunction &function) override {
  if(!Triple(function.getTarget().getTargetTriple()).isBPF())return false;
  auto &frame=function.getFrameInfo();
  const auto &instructions=*function.getSubtarget().getInstrInfo();
  const auto &registers=*function.getSubtarget().getRegisterInfo();
  SmallVector<int,16> selected;
  unsigned changed=0;
  for(int index=0;index<frame.getObjectIndexEnd();++index) {
   if(frame.isDeadObjectIndex(index) || !frame.isSpillSlotObjectIndex(index) ||
       frame.getObjectSize(index)!=4 || frame.getObjectAlign(index)!=Align(8) ||
       frame.getStackID(index)!=0 || frame.getStackProtectorIndex()==index ||
       llvm::any_of(frame.getCalleeSavedInfo(),[&](const CalleeSavedInfo &saved){return saved.getFrameIdx()==index;}))continue;
   bool valid=true,used=false;
   for(auto &block:function)for(auto &instruction:block)for(auto &operand:instruction.operands()) {
    if(!operand.isFI() || operand.getIndex()!=index || instruction.isDebugInstr())continue;
    used=true;
    // LLVM18's public stack-slot callbacks omit the ALU32 forms. Inspect
    // the decoded BPF instruction descriptors, never assembly text.
    auto opcode=instructions.getName(instruction.getOpcode());
    valid &= (opcode=="LDW32" || opcode=="STW32") && instruction.getNumExplicitOperands()==3 &&
        instruction.getOperand(0).isReg() && instruction.getOperand(0).getReg().isPhysical() &&
        instruction.getOperand(1).isFI() && instruction.getOperand(1).getIndex()==index &&
        instruction.getOperand(2).isImm() && instruction.getOperand(2).getImm()==0 &&
        !instruction.isBundled();
    for(auto *memory:instruction.memoperands()) {
     auto *slot=dyn_cast_or_null<FixedStackPseudoSourceValue>(memory->getPseudoValue());
     valid &= slot && slot->getFrameIndex()==index && memory->getOffset()==0 &&
         memory->getSize()==4 && memory->isUnordered();
    }
    if(instruction.getOperand(0).isReg() && instruction.getOperand(0).getReg().isPhysical()) {
     auto *kind=registers.getMinimalPhysRegClass(instruction.getOperand(0).getReg());
     valid &= kind && registers.getRegSizeInBits(*kind)==32;
    }
   }
   if(valid && used && !frame.getObjectAllocation(index))selected.push_back(index);
  }
  // The verifier tracks a scalar spill only at an eight-byte-aligned
  // offset. Keep each narrow slot at that offset so a reloaded value
  // keeps its narrowed bounds.
  for(int old:selected) {
   int replacement=frame.CreateSpillStackObject(4,Align(8));
   for(auto &block:function)for(auto &instruction:block) {
    bool replaced=false;
    for(auto &operand:instruction.operands())
     if(operand.isFI() && operand.getIndex()==old) {operand.setIndex(replacement);replaced=true;}
    if(replaced && !instruction.memoperands_empty()) {
     SmallVector<MachineMemOperand *,2> memory;
     for(auto *access:instruction.memoperands())
      memory.push_back(function.getMachineMemOperand(
          MachinePointerInfo::getFixedStack(function,replacement),access->getFlags(),
          access->getSize(),Align(8),access->getAAInfo(),access->getRanges(),
          access->getSyncScopeID(),access->getSuccessOrdering(),access->getFailureOrdering()));
     instruction.setMemRefs(function,memory);
    }
   }
   frame.RemoveStackObject(old);++changed;
  }
  if(changed)outs()<<"bpf_natural_spills "<<function.getName()<<" slots="<<changed<<'\n';
  return changed;
 }
 StringRef getPassName() const override{return "BPF natural scalar spill alignment";}
 void getAnalysisUsage(AnalysisUsage &usage) const override {usage.setPreservesCFG();MachineFunctionPass::getAnalysisUsage(usage);}
};
char NaturalSpillAlignment::ID=0;
static RegisterPass<NaturalSpillAlignment> X("bpf-natural-spill-alignment","BPF natural scalar spill alignment",false,false);
}
