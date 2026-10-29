// SPDX-License-Identifier: GPL-2.0-only
// KVM differential fixture only: replace already-bound native imports with
// independent map cells. Native allocation identity is tested by the binder;
// this fixture tests executable normalization, not in-place Linux binding.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv)
{
 if(argc!=4)return 2;
 LLVMContext context;SMDiagnostic error;
 auto source=parseIRFile(argv[1],error,context),bound=parseIRFile(argv[2],error,context);
 if(!source||!bound)return 3;
 unsigned count=0;
 for(auto &global:bound->globals())if(global.getSection()==".ksyms") {
  auto *original=source->getGlobalVariable(global.getName(),true);
  auto *shape=dyn_cast<StructType>(global.getValueType());
  if(!original||!original->hasInitializer()||!original->getValueType()->isIntegerTy(1)||
      !shape||shape->getNumElements()!=1||!shape->getElementType(0)->isIntegerTy(8))return 4;
  auto *bit=dyn_cast<ConstantInt>(original->getInitializer());if(!bit)return 4;
  auto *byte=ConstantInt::get(shape->getElementType(0),bit->getZExtValue());
  global.setInitializer(ConstantStruct::get(shape,{byte}));
  global.setSection("");global.setLinkage(GlobalValue::InternalLinkage);++count;
 }
 if(count!=5||verifyModule(*bound,&errs()))return 5;
 std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 6;
 WriteBitcodeToFile(*bound,out);return 0;
}
