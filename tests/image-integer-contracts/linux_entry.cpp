// SPDX-License-Identifier: GPL-2.0-only
// Replay one retained integer-only Linux body on private input/output storage.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic error;
 auto m=parseIRFile(argv[1],error,c);if(!m){error.print(argv[0],errs());return 3;}
 auto *source=m->getFunction(argv[2]);
 if(!source||source->isDeclaration()||source->arg_size()!=3||!source->getReturnType()->isIntegerTy(32))return 4;
 for(Argument &argument:source->args())
  if(!argument.getType()->isIntegerTy(32)&&!argument.getType()->isIntegerTy(64))return 5;
 auto *array=ArrayType::get(Type::getInt8Ty(c),1024);
 auto *storage=new GlobalVariable(*m,array,false,GlobalValue::ExternalLinkage,
     ConstantAggregateZero::get(array),"fixture_storage");storage->setAlignment(Align(8));
 auto *entry=Function::Create(FunctionType::get(Type::getInt32Ty(c),{PointerType::get(c,0)},false),
     GlobalValue::ExternalLinkage,"fixture_run",*m);entry->setSection("syscall");
 IRBuilder<> b(BasicBlock::Create(c,"entry",entry));SmallVector<Value *,3> inputs;
 for(Argument &argument:source->args())
  inputs.push_back(b.CreateLoad(argument.getType(),b.CreateConstGEP1_64(b.getInt8Ty(),storage,argument.getArgNo()*8)));
 auto *call=b.CreateCall(source,inputs);call->setCallingConv(source->getCallingConv());
 b.CreateStore(call,b.CreateConstGEP1_64(b.getInt8Ty(),storage,72));b.CreateRet(b.getInt32(0));
 bool licensed=false;for(GlobalVariable &global:m->globals())licensed|=global.getSection()=="license";
 if(!licensed) {
  auto *license=new GlobalVariable(*m,ArrayType::get(b.getInt8Ty(),4),false,
      GlobalValue::ExternalLinkage,ConstantDataArray::getString(c,"GPL"),"fixture_license");license->setSection("license");
 }
 if(verifyModule(*m,&errs()))return 6;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 7;
 WriteBitcodeToFile(*m,out);
}
