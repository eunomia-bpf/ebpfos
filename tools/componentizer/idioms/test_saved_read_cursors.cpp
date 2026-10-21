// SPDX-License-Identifier: GPL-2.0-only
#include "address_value_arguments.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <vector>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module)return 3;
  std::vector<std::string> names;
  for(Function &function:*module) {
    if(function.isDeclaration())continue;
    auto &argument=*function.getArg(0);
    SmallPtrSet<LoadInst *,32> reads;bool returned=false;
    bool address=ebpfos::readAddressArgument(argument,reads,nullptr,nullptr,&returned);
    SmallVector<LoadInst *,8> chain;bool indexed=false;
    bool graph=ebpfos::readGraphSourceArgument(argument) &&
        ebpfos::chainReads(argument,function,chain,true,true,&indexed);
    outs()<<function.getName()<<'\t'<<address<<'\t'<<graph<<'\t'<<indexed<<'\n';
    names.push_back(function.getName().str());
    function.addParamAttr(0,Attribute::get(context,"ebpfos.required.memory.extent","1"));
  }
  ebpfos::lowerAddressValueArguments(*module);
  for(auto &name:names) {
    auto *function=module->getFunction(name);
    outs()<<"physical:"<<name<<'\t'<<function->getArg(0)->getType()->isIntegerTy(64)<<'\n';
    if(function->getArg(0)->getType()->isIntegerTy(64) &&
        function->getAttributes().hasParamAttr(0,"ebpfos.required.memory.extent"))return 4;
  }
  return verifyModule(*module,&errs()) ? 5 : 0;
}
