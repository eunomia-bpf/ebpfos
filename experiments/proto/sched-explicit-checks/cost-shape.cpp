// SPDX-License-Identifier: GPL-2.0-only
// Isolate exactly the same late rule to each fixture's 'after' body.
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic error;
 auto before=parseIRFile(argv[1],error,c),after=parseIRFile(argv[2],error,c);if(!before||!after)return 3;
 // The pass is generic; this diagnostic restores only the reference bodies.
 for(auto &f:*before)if(!f.isDeclaration()&&f.getName().contains("before")){
  auto *target=after->getFunction(f.getName());if(!target)return 4;
  target->deleteBody();ValueToValueMapTy values;
  auto ai=target->arg_begin();for(auto &arg:f.args())values[&arg]=&*ai++;
  for(auto &g:before->globals())values[&g]=after->getNamedGlobal(g.getName());
  for(auto &callee:*before)values[&callee]=after->getFunction(callee.getName());
  SmallVector<ReturnInst *,8> returns;CloneFunctionInto(target,&f,values,CloneFunctionChangeType::DifferentModule,returns);
 }
 std::error_code ec;raw_fd_ostream out(argv[3],ec,sys::fs::OF_None);WriteBitcodeToFile(*after,out);return bool(ec);
}
