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
class SeparatedWordMove final:public MachineFunctionPass {
public:
 static char ID;SeparatedWordMove():MachineFunctionPass(ID){}
 bool runOnMachineFunction(MachineFunction &f)override{
  auto &tii=*f.getSubtarget().getInstrInfo();auto &tri=*f.getSubtarget().getRegisterInfo();if(!f.getSubtarget().checkFeatures("+alu32"))return false;
  unsigned left=0,right=0,move=0,sub=0;
  for(unsigned i=0;i<tii.getNumOpcodes();++i){auto n=tii.getName(i);if(n=="SLL_ri")left=i;else if(n=="SRL_ri")right=i;else if(n=="MOV_rr_32")move=i;}
  for(unsigned i=1;i<tri.getNumSubRegIndices();++i)if(StringRef(tri.getSubRegIndexName(i))=="sub_32")sub=i;
  if(!left||!right||!move||!sub)return false;unsigned count=0;
  for(auto &bb:f)for(auto it=bb.begin();it!=bb.end();){auto &r=*it++;
   if(r.getOpcode()!=right||r.getNumExplicitOperands()!=3||!r.getOperand(2).isImm()||r.getOperand(2).getImm()!=32)continue;
   Register projected=r.getOperand(0).getReg();
   if(!projected.isPhysical()||projected!=r.getOperand(1).getReg())continue;
   auto prev=r.getIterator();MachineInstr *definition=nullptr;unsigned crossed=0;
   while(prev!=bb.begin()){
    --prev;auto &candidate=*prev;
    if(candidate.modifiesRegister(projected,&tri)){
     if(candidate.getOpcode()==left&&candidate.getNumExplicitOperands()==3&&candidate.getOperand(2).isImm()&&candidate.getOperand(2).getImm()==32)definition=&candidate;
     break;
    }
    // The intermediate value must remain unobserved. In particular, a COPY
    // that reads it, a subregister use or a call register mask stops the scan.
    if(candidate.readsRegister(projected,&tri)||candidate.isCall()||candidate.isTerminator()||candidate.isInlineAsm()||candidate.hasUnmodeledSideEffects()||candidate.isDebugInstr()){
     errs()<<"barrier,"<<f.getName()<<','<<tii.getName(candidate.getOpcode())<<','<<candidate.readsRegister(projected,&tri)<<','<<candidate.hasUnmodeledSideEffects()<<'\n';break;
    }
    ++crossed;
   }
   if(!definition)continue;auto &l=*definition;
   Register dst=r.getOperand(0).getReg(),mid=r.getOperand(1).getReg(),src=l.getOperand(1).getReg();
   if(!dst.isPhysical()||!src.isPhysical()||dst!=mid||dst!=l.getOperand(0).getReg())continue;
   if(r.getOperand(0).getSubReg()||r.getOperand(1).getSubReg()||l.getOperand(0).getSubReg()||l.getOperand(1).getSubReg())continue;
   auto dw=tri.getSubReg(dst,sub),sw=tri.getSubReg(src,sub);if(!dw||!sw)continue;
   // One real low-word write also defines the full zero-extended register.
   BuildMI(bb,r,r.getDebugLoc(),tii.get(move),dw).addReg(sw).addReg(dst,RegState::ImplicitDefine);
   errs()<<"separation,"<<f.getName()<<','<<dst.id()<<','<<crossed<<'\n';
   r.eraseFromParent();l.eraseFromParent();++count;
  }
  if(count)errs()<<f.getName()<<','<<count<<'\n';return count;
 }
 void getAnalysisUsage(AnalysisUsage &au)const override{au.setPreservesCFG();MachineFunctionPass::getAnalysisUsage(au);}
};
char SeparatedWordMove::ID;RegisterPass<SeparatedWordMove> registration("proto-separated-word-move","Select separated ordinary MOV32 after register allocation",false,false);
}
