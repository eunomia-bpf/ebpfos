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
class LateWordMove final:public MachineFunctionPass {
public:
 static char ID;LateWordMove():MachineFunctionPass(ID){}
 bool runOnMachineFunction(MachineFunction &f)override{
  auto &tii=*f.getSubtarget().getInstrInfo();auto &tri=*f.getSubtarget().getRegisterInfo();if(!f.getSubtarget().checkFeatures("+alu32"))return false;
  unsigned left=0,right=0,move=0,sub=0;
  for(unsigned i=0;i<tii.getNumOpcodes();++i){auto n=tii.getName(i);if(n=="SLL_ri")left=i;else if(n=="SRL_ri")right=i;else if(n=="MOV_rr_32")move=i;}
  for(unsigned i=1;i<tri.getNumSubRegIndices();++i)if(StringRef(tri.getSubRegIndexName(i))=="sub_32")sub=i;
  if(!left||!right||!move||!sub)return false;unsigned count=0;
  for(auto &bb:f)for(auto it=bb.begin();it!=bb.end();){auto &r=*it++;
   if(r.getOpcode()!=right||r.getNumExplicitOperands()!=3||!r.getOperand(2).isImm()||r.getOperand(2).getImm()!=32)continue;
   auto prev=r.getIterator();if(prev==bb.begin())continue;--prev;auto &l=*prev;
   if(l.getOpcode()!=left||l.getNumExplicitOperands()!=3||!l.getOperand(2).isImm()||l.getOperand(2).getImm()!=32)continue;
   Register dst=r.getOperand(0).getReg(),mid=r.getOperand(1).getReg(),src=l.getOperand(1).getReg();
   if(!dst.isPhysical()||!src.isPhysical()||dst!=mid||dst!=l.getOperand(0).getReg())continue;
   if(r.getOperand(0).getSubReg()||r.getOperand(1).getSubReg()||l.getOperand(0).getSubReg()||l.getOperand(1).getSubReg())continue;
   auto dw=tri.getSubReg(dst,sub),sw=tri.getSubReg(src,sub);if(!dw||!sw)continue;
   // One real low-word write also defines the full zero-extended register.
   BuildMI(bb,r,r.getDebugLoc(),tii.get(move),dw).addReg(sw).addReg(dst,RegState::ImplicitDefine);
   r.eraseFromParent();l.eraseFromParent();++count;
  }
  if(count)errs()<<f.getName()<<','<<count<<'\n';return count;
 }
 void getAnalysisUsage(AnalysisUsage &au)const override{au.setPreservesCFG();MachineFunctionPass::getAnalysisUsage(au);}
};
char LateWordMove::ID;RegisterPass<LateWordMove> registration("proto-late-word-move","Select ordinary MOV32 after register allocation",false,false);
}
