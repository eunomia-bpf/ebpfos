// SPDX-License-Identifier: GPL-2.0-only
// Private-buffer body fixture; never an original kernel entry or ABI proof.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic error;
 auto m=parseIRFile(argv[1],error,c);if(!m){error.print(argv[0],errs());return 3;}
 auto *source=m->getFunction(argv[2]);
 if(!source||source->isDeclaration()||source->arg_size()!=1||
    !source->getArg(0)->getType()->isPointerTy()||!source->getReturnType()->isVoidTy())return 4;
 for(auto &i:instructions(source))if(auto *g=dyn_cast<GetElementPtrInst>(&i))
  if(g->getPointerOperand()==source->getArg(0)&&
     m->getDataLayout().getTypeAllocSize(g->getSourceElementType())>1024)return 5;
 auto *array=ArrayType::get(Type::getInt8Ty(c),1024);
 auto *storage=new GlobalVariable(*m,array,false,GlobalValue::ExternalLinkage,
    ConstantAggregateZero::get(array),"fixture_storage");storage->setAlignment(Align(8));
 auto *type=FunctionType::get(Type::getInt32Ty(c),{PointerType::get(c,0)},false);
 auto *entry=Function::Create(type,GlobalValue::ExternalLinkage,"fixture_run",*m);
 entry->setSection("syscall");IRBuilder<> b(BasicBlock::Create(c,"entry",entry));
 auto *call=b.CreateCall(source,{storage});call->setCallingConv(source->getCallingConv());b.CreateRet(b.getInt32(0));
 InlineFunctionInfo info;if(!InlineFunction(*call,info).isSuccess())return 6;
 if(!source->use_empty())return 7;source->eraseFromParent();
 auto *license=new GlobalVariable(*m,ArrayType::get(b.getInt8Ty(),4),false,
     GlobalValue::ExternalLinkage,ConstantDataArray::getString(c,"GPL"),"fixture_license");license->setSection("license");
 if(verifyModule(*m,&errs()))return 8;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 9;
 WriteBitcodeToFile(*m,out);
}
