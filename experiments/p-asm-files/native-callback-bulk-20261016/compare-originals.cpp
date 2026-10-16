// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic analysis copies only: retain every original referenced global.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/FunctionComparator.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc<4)return 2;LLVMContext c;SMDiagnostic error;
 auto before=parseIRFile(argv[1],error,c),after=parseIRFile(argv[2],error,c);
 if(!before||!after)return 3;
 ValueToValueMapTy globals;
 for(auto &value:before->global_values()) {
  auto *next=after->getNamedValue(value.getName());if(!next)return 4;
  globals[&value]=next;
 }
 outs()<<"function,same_instructions_and_attributes\n";
 bool valid=true;
 for(int i=3;i<argc;++i) {
  auto *a=before->getFunction(argv[i]),*z=after->getFunction(argv[i]);
  if(!a||!z||a->isDeclaration()||z->isDeclaration())return 5;
  auto *copy=Function::Create(a->getFunctionType(),GlobalValue::PrivateLinkage,"audit.copy",*after);
  copy->copyAttributesFrom(a);ValueToValueMapTy map;for(auto v:globals)map[v.first]=v.second;
  auto next=copy->arg_begin();for(auto &arg:a->args())map[&arg]=&*next++;
  SmallVector<ReturnInst *,8> returns;CloneFunctionInto(copy,a,map,CloneFunctionChangeType::DifferentModule,returns);
  GlobalNumberState numbers;bool same=FunctionComparator(copy,z,&numbers).compare()==0;
  outs()<<argv[i]<<','<<same<<'\n';valid&=same;copy->eraseFromParent();
 }
 return valid?0:1;
}
