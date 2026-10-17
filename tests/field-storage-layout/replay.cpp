// SPDX-License-Identifier: GPL-2.0-only
// Retain an actual Linux scalar-field reader/writer on private replay storage.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;
 auto *body=m->getFunction(argv[2]);auto *object=m->getGlobalVariable(argv[3],true);
 if(!body||body->isDeclaration()||body->arg_size()!=2||!body->getReturnType()->isVoidTy()||!object)return 4;
 for(Argument &a:body->args())if(!a.getType()->isPointerTy())return 5;
 // These replacements belong only to the differential replay. Production
 // objects remain typed kernel symbols and independently verified globals.
 auto *array=ArrayType::get(Type::getInt8Ty(c),8192);
 auto *storage=new GlobalVariable(*m,array,false,GlobalValue::ExternalLinkage,ConstantAggregateZero::get(array),"fixture_storage");storage->setAlignment(Align(8));
 object->replaceAllUsesWith(storage);object->eraseFromParent();body->setLinkage(GlobalValue::InternalLinkage);
 auto *entry=Function::Create(FunctionType::get(Type::getInt32Ty(c),{PointerType::get(c,0)},false),GlobalValue::ExternalLinkage,"fixture_run",*m);entry->setSection("syscall");
 IRBuilder<> b(BasicBlock::Create(c,"entry",entry));auto *call=b.CreateCall(body,{b.CreateConstGEP1_64(b.getInt8Ty(),storage,1024),b.CreateConstGEP1_64(b.getInt8Ty(),storage,768)});call->setCallingConv(body->getCallingConv());b.CreateRet(b.getInt32(0));
 // Inline only the private replay call. Ordinary constant folding can then
 // prove these fixed object addresses non-NULL and discard unreachable traps.
 InlineFunctionInfo info;if(!InlineFunction(*call,info).isSuccess())return 8;
 if(body->use_empty())body->eraseFromParent();
 auto *license=new GlobalVariable(*m,ArrayType::get(b.getInt8Ty(),4),false,GlobalValue::ExternalLinkage,ConstantDataArray::getString(c,"GPL"),"fixture_license");license->setSection("license");
 if(verifyModule(*m,&errs()))return 6;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 7;WriteBitcodeToFile(*m,out);
}
