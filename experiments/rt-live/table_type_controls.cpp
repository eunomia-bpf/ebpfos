// SPDX-License-Identifier: GPL-2.0-only
// Host-only negative inputs for the table-interface retention rule.
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/DebugInfo.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Module.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/raw_ostream.h>
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 3;
 StripDebugInfo(*m);auto *f=m->getFunction(argv[2]);if(!f||f->arg_size()!=1||!f->getArg(0)->use_empty())return 4;
 StringRef kind=argv[3];
 if(kind=="used-pointer"){IRBuilder<> b(&*f->getEntryBlock().getFirstInsertionPt());b.CreateLoad(b.getInt8Ty(),f->getArg(0),"control.read")->setVolatile(true);}
 else if(kind=="fastcc")f->setCallingConv(CallingConv::Fast);
 else if(kind=="byval")f->getArg(0)->addAttr(Attribute::getWithByValType(c,Type::getInt8Ty(c)));
 else if(kind=="return-width"){
  std::string name=f->getName().str();f->setName(name+".control-old");auto *n=Function::Create(FunctionType::get(Type::getInt32Ty(c),{PointerType::get(c,0)},false),f->getLinkage(),name,*m);
  auto *bb=BasicBlock::Create(c,"entry",n);IRBuilder<> b(bb);b.CreateRet(b.getInt32(0));f->replaceAllUsesWith(n);f->eraseFromParent();
 }else return 5;
 std::error_code ec;raw_fd_ostream out(argv[4],ec,sys::fs::OF_None);if(ec)return 6;WriteBitcodeToFile(*m,out);return 0;
}
