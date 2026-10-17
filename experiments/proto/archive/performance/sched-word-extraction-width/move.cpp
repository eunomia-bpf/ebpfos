// SPDX-License-Identifier: GPL-2.0-only
#include <llvm/CodeGen/MachineFunctionPass.h>
#include <llvm/CodeGen/MachineInstrBuilder.h>
#include <llvm/CodeGen/MachineRegisterInfo.h>
#include <llvm/CodeGen/TargetInstrInfo.h>
#include <llvm/CodeGen/TargetRegisterInfo.h>
#include <llvm/CodeGen/TargetSubtargetInfo.h>
#include <llvm/Pass.h>
#include <llvm/Support/raw_ostream.h>
using namespace llvm;
namespace {
class WordMove final:public MachineFunctionPass {
public:
 static char ID;
 WordMove():MachineFunctionPass(ID){}
 bool runOnMachineFunction(MachineFunction &f) override {
  auto &mri=f.getRegInfo();auto &tii=*f.getSubtarget().getInstrInfo();auto &tri=*f.getSubtarget().getRegisterInfo();
  if(!mri.isSSA()||!f.getSubtarget().checkFeatures("+alu32"))return false;
  unsigned left=0,right=0,move32=0,extend=0,sub32=0;
  for(unsigned i=0;i<tii.getNumOpcodes();++i){auto n=tii.getName(i);if(n=="SLL_ri")left=i;else if(n=="SRL_ri")right=i;else if(n=="MOV_rr_32")move32=i;else if(n=="MOV_32_64")extend=i;}
  for(unsigned i=1;i<tri.getNumSubRegIndices();++i)if(StringRef(tri.getSubRegIndexName(i))=="sub_32")sub32=i;
  const TargetRegisterClass *word=nullptr,*narrow=nullptr;
  for(auto *rc:tri.regclasses()){auto name=StringRef(tri.getRegClassName(rc));if(name=="GPR")word=rc;else if(name=="GPR32")narrow=rc;}
  if(!left||!right||!move32||!extend||!sub32||!word||!narrow)return false;
  unsigned count=0;
  for(auto &bb:f)for(auto it=bb.begin();it!=bb.end();){auto &r=*it++;
   if(r.getOpcode()!=right||r.getNumExplicitOperands()!=3||!r.getOperand(2).isImm()||r.getOperand(2).getImm()!=32)continue;
   Register dst=r.getOperand(0).getReg(),mid=r.getOperand(1).getReg();
   if(!dst.isVirtual()||!mid.isVirtual()||r.getOperand(0).getSubReg()||r.getOperand(1).getSubReg()||mri.getRegClass(dst)!=word||!mri.hasOneNonDBGUse(mid))continue;
   auto *l=mri.getVRegDef(mid);if(!l||l->getParent()!=&bb||l->getOpcode()!=left||l->getNumExplicitOperands()!=3||!l->getOperand(2).isImm()||l->getOperand(2).getImm()!=32||l->getOperand(1).getSubReg())continue;
   Register src=l->getOperand(1).getReg();if(!src.isVirtual()||mri.getRegClass(src)!=word||mri.getRegClass(mid)!=word)continue;
   Register low=mri.createVirtualRegister(narrow),moved=mri.createVirtualRegister(narrow);
   BuildMI(bb,r,r.getDebugLoc(),tii.get(TargetOpcode::COPY),low).addReg(src,0,sub32);
   // This is a real MOV32, not a coalescible COPY: it clears upper bits.
   BuildMI(bb,r,r.getDebugLoc(),tii.get(move32),moved).addReg(low);
   BuildMI(bb,r,r.getDebugLoc(),tii.get(extend),dst).addReg(moved);
   mri.clearKillFlags(src);mri.markUsesInDebugValueAsUndef(mid);r.eraseFromParent();l->eraseFromParent();++count;
  }
  if(count)errs()<<f.getName()<<','<<count<<'\n';return count;
 }
 void getAnalysisUsage(AnalysisUsage &au)const override {au.setPreservesCFG();MachineFunctionPass::getAnalysisUsage(au);}
};
char WordMove::ID;
RegisterPass<WordMove> registration("proto-word-extract-move","Exact low-word extraction with ordinary BPF MOV32",false,false);
}
