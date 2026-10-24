// SPDX-License-Identifier: GPL-2.0-only
#include "tools/componentizer/idioms/checked_pointer_reads.h"
#include "tools/componentizer/idioms/readonly_argument_contracts.h"
#ifdef CANDIDATE
#include "tools/componentizer/idioms/scalar_data_results.h"
#endif
#include "llvm/IR/DIBuilder.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module)return 3;
  for(Function &function:*module) {
    if((function.getName().starts_with("reader_") || function.getName().starts_with("wrapper_")) &&
        function.arg_size() && function.getArg(0)->getType()->isPointerTy())
      function.addParamAttr(0,Attribute::get(context,"ebpfos.address.value","read-result"));
  }
  module->getFunction("reader_word")->addParamAttr(1,Attribute::get(context,"ebpfos.address.word"));
  // Physical integer transport must keep its logical pointer result contract.
  module->getFunction("reader_packed")->setMetadata("ebpfos.source.value-abi",
      MDNode::get(context,{module->getFunction("reader_pointer")->getSubprogram()->getType()}));
#ifdef CANDIDATE
  // A body changed after an earlier preparation must lose its old descriptor.
  module->getFunction("reader_address")->addFnAttr(ebpfos::ScalarDataResultAttribute,"data");
  ebpfos::retainScalarDataResults(*module);
  if(module->getFunction("reader_address")->hasFnAttribute(ebpfos::ScalarDataResultAttribute))return 4;
  if(ebpfos::retainScalarDataResults(*module))return 5;
  for(Function &function:*module)if(function.getName().starts_with("reader_"))
    outs()<<"result:"<<function.getName()<<'\t'<<ebpfos::scalarDataResult(function)<<'\n';
#endif
  DIBuilder debug(*module,false);
  for(Function &function:*module)if(function.getName().starts_with("reader_")) {
    auto *old=function.getSubprogram();
    auto *scope=debug.createFunction(old->getFile(),function.getName(),function.getName(),
        old->getFile(),old->getLine(),old->getType(),old->getScopeLine(),
        old->getFlags(),DISubprogram::SPFlagZero);
    function.deleteBody();function.setLinkage(GlobalValue::ExternalLinkage);function.setSubprogram(scope);
    function.setMemoryEffects(MemoryEffects::unknown());
    for(Argument &argument:function.args())for(Attribute::AttrKind kind:
        {Attribute::NoCapture,Attribute::ReadOnly,Attribute::ReadNone})argument.removeAttr(kind);
  }
  debug.finalize();
  for(Function &function:*module)if(function.getName().starts_with("wrapper_")) {
    for(Instruction &instruction:instructions(function))if(auto *call=dyn_cast<CallBase>(&instruction)) {
      call->setMemoryEffects(MemoryEffects::unknown());
      for(unsigned index=0;index<call->arg_size();++index)for(Attribute::AttrKind kind:
          {Attribute::NoCapture,Attribute::ReadOnly,Attribute::ReadNone})call->removeParamAttr(index,kind);
    }
    outs()<<function.getName()<<'\t'<<ebpfos::readonly_arguments::scalarMemoryReads(*function.getArg(0))<<'\n';
  }
  return verifyModule(*module,&errs())?6:0;
}
