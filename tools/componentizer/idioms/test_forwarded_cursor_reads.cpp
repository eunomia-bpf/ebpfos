// SPDX-License-Identifier: GPL-2.0-only
#include "checked_pointer_reads.h"
#include "readonly_argument_contracts.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char**argv) {
  if(argc!=2)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module)return 3;
  DIBuilder debug(*module,false);
  for(Function &function:*module) {
    auto name=function.getName();
    if(!name.starts_with("prepared_") && !name.starts_with("forward_") && name!="stale_body")continue;
    function.addParamAttr(0,Attribute::get(context,"ebpfos.address.value","read-result"));
    if(name=="prepared_view") {
      auto *model=module->getFunction("view_model")->getSubprogram();
      auto *scope=debug.createFunction(model->getFile(),name,name,model->getFile(),1,
          model->getType(),1,DINode::FlagPrototyped,DISubprogram::SPFlagZero);
      function.setSubprogram(scope);
    }
  }
  debug.finalize();
  for(Function &function:*module) {
    if(!function.isDeclaration() && function.getName().starts_with("forward_")) {
      outs()<<function.getName()<<'\t'<<ebpfos::readonly_arguments::scalarMemoryReads(*function.getArg(0))<<'\n';
      continue;
    }
    if(function.isDeclaration() || !function.getName().starts_with("test_"))continue;
    LoadInst *root=nullptr;
    for(Instruction &instruction:instructions(function))
      if(auto *load=dyn_cast<LoadInst>(&instruction);load && load->getType()->isPointerTy()) {root=load;break;}
    if(!root)return 4;
    SmallVector<LoadInst*,8> reads;
    bool closed=ebpfos::chainReads(*root,function,reads);
    outs()<<function.getName()<<'\t'<<closed<<'\t'<<reads.size()<<'\n';
  }
#ifdef CANDIDATE
  auto *original=module->getFunction("forward_scalar")->getFunctionType();
  ebpfos::readonly_arguments::retainPreparedPrimitiveReadContracts(*module);
  if(ebpfos::readonly_arguments::retainPreparedPrimitiveReadContracts(*module))return 6;
  if(module->getFunction("forward_scalar")->getFunctionType()!=original)return 7;
  for(Function &function:*module)if(function.getName().starts_with("forward_")) {
    unsigned untrusted=0;
    for(DINode *node:function.getSubprogram()->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))
      if(variable->getArg()==1 && !variable->getAnnotations().empty())for(const MDOperand &entry:variable->getAnnotations()->operands()) {
        auto *pair=dyn_cast<MDTuple>(entry.get());
        auto *tag=pair && pair->getNumOperands()==2 ? dyn_cast<MDString>(pair->getOperand(1)):nullptr;
        untrusted+=tag && tag->getString()=="arg:untrusted";
      }
    outs()<<"contract:"<<function.getName()<<'\t'<<untrusted<<'\n';
  }
#endif
  return verifyModule(*module,&errs())?5:0;
}
