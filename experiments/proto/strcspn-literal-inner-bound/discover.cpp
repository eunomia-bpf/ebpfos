// SPDX-License-Identifier: GPL-2.0-only
// Read actual calls and immutable byte-array initializers; emit metadata only.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Module.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/ADT/StringExtras.h"
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=2)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("strcspn");if(!source || source->isDeclaration())return 4;
 for(auto &f:*m)for(auto &bb:f)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i);call && call->getCalledFunction()==source){
  int64_t offset=0;auto *g=dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(call->getArgOperand(1),offset,m->getDataLayout()));
  if(!g || !g->isConstant() || !g->hasInitializer() || offset<0)continue;auto *data=dyn_cast<ConstantDataSequential>(g->getInitializer());
  if(!data || !data->isString())continue;auto bytes=data->getAsString();if(uint64_t(offset)>=bytes.size())continue;auto end=bytes.find('\0',offset);if(end==StringRef::npos)continue;
  outs()<<"literal,"<<toHex(bytes.substr(offset,end-offset+1))<<","<<g->getName()<<","<<offset<<","<<f.getName()<<"\n";
 }
}
