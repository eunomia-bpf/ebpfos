// SPDX-License-Identifier: GPL-2.0-only
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Module.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/IR/Constants.h>
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=2)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;
 outs()<<"function,instructions,loads,stores,checked_read_calls,conditional_branches,helper_count\n";
 for(auto &f:*m){if(!f.getName().contains("cpupri_find")||f.isDeclaration())continue;unsigned inst=0,loads=0,stores=0,reads=0,branches=0;uint64_t count=0;
  for(auto &i:instructions(f)){inst++;loads+=isa<LoadInst>(i);stores+=isa<StoreInst>(i);if(auto *b=dyn_cast<BranchInst>(&i))branches+=b->isConditional();if(auto *call=dyn_cast<CallInst>(&i)){if(auto *to=call->getCalledFunction())reads+=to->hasFnAttribute("ebpfos.checked.read");auto *ce=dyn_cast<ConstantExpr>(call->getCalledOperand());if(ce&&ce->getOpcode()==Instruction::IntToPtr)if(auto *id=dyn_cast<ConstantInt>(ce->getOperand(0)))if(id->equalsInt(181))if(auto *n=dyn_cast<ConstantInt>(call->getArgOperand(0)))count=n->getZExtValue();}}
  outs()<<f.getName()<<','<<inst<<','<<loads<<','<<stores<<','<<reads<<','<<branches<<','<<count<<'\n';
 }return 0;
}
