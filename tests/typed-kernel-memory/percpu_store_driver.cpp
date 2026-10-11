// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic caller only: retain the independently checked source global.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  LLVMContext c;SMDiagnostic d;auto m=parseIRFile(argv[1],d,c);
  if(!m)return 3;
  auto *entry=m->getFunction("__wk_load_test"),*root=m->getFunction("store_test");
  if(!entry||!root||root->isDeclaration()||root->hasLocalLinkage())return 4;
  auto *scope=entry->getSubprogram();entry->deleteBody();entry->setSubprogram(scope);
  IRBuilder<> b(BasicBlock::Create(c,"entry",entry));
  b.SetCurrentDebugLocation(DILocation::get(c,1,0,scope));
  auto *storage=b.CreateAlloca(ArrayType::get(b.getInt8Ty(),64));storage->setAlignment(Align(8));
  auto *context=entry->getArg(0);
  // Read-only input and writable output in the existing L1 call-frame ABI.
  for(unsigned off=0;off<64;off+=8) {
    auto *word=b.CreateAlignedLoad(b.getInt64Ty(),b.CreateGEP(b.getInt8Ty(),context,b.getInt64(40+off)),Align(8));
    b.CreateAlignedStore(word,b.CreateGEP(b.getInt8Ty(),storage,b.getInt64(off)),Align(8));
  }
  auto *answer=b.CreateCall(root,{storage});answer->addFnAttr(Attribute::NoBuiltin);
  for(unsigned off=0;off<64;off+=8) {
    auto *word=b.CreateAlignedLoad(b.getInt64Ty(),b.CreateGEP(b.getInt8Ty(),storage,b.getInt64(off)),Align(8));
    b.CreateAlignedStore(word,b.CreateGEP(b.getInt8Ty(),context,b.getInt64(176+off)),Align(8));
  }
  b.CreateRet(answer);
  // These unused private diagnostic slots came from the map-based caller,
  // never the source function. Neither is accessed by the retained body.
  for(auto it=m->global_begin();it!=m->global_end();) {
    auto &global=*it++;
    if(global.use_empty()&&(global.getName()=="__wk_arg_0"||global.getName()=="this_cpu_off"))global.eraseFromParent();
  }
  if(verifyModule(*m,&errs()))return 5;
  std::error_code ec;raw_fd_ostream out(argv[2],ec,sys::fs::OF_None);
  if(ec)return 6;WriteBitcodeToFile(*m,out);return 0;
}
