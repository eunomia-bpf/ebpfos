// SPDX-License-Identifier: GPL-2.0-only
// Host compiler report of actual natural loops after each transformation.
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 LLVMContext c;SMDiagnostic d;auto m=parseIRFile(argv[1],d,c);
 if(!m)return 3;auto *f=m->getFunction("_find_next_bit");if(!f)return 4;
 DominatorTree dt(*f);LoopInfo li(dt);unsigned instructions=0,calls=0;
 for(auto &bb:*f)for(auto &i:bb){++instructions;if(isa<CallInst>(i)&&!isa<DbgInfoIntrinsic>(i))++calls;}
 outs()<<"function,blocks,ir_instructions,natural_loops,calls\n"<<f->getName()<<','<<f->size()<<','<<instructions<<','<<li.getLoopsInPreorder().size()<<','<<calls<<'\n';
}
