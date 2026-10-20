// SPDX-License-Identifier: GPL-2.0-only
// Select a fixture entry and normalize its source storage for isolated tests.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Module.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IR/Constants.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],errs());return 3;}
 auto *entry=module->getFunction(argv[2]);
 if(!entry || entry->isDeclaration() || entry->arg_size()!=1 ||
    !entry->getReturnType()->isIntegerTy(32) || !entry->getArg(0)->getType()->isPointerTy())return 4;
 entry->setSection("syscall");
 // Unit extraction can discard an unreferenced source license. Isolated GPL
 // fixtures need the same load metadata as the ordinary measurement driver.
 bool licensed=false;
 for(GlobalVariable &global:module->globals())licensed|=global.getSection()=="license";
 if(!licensed) {
  auto *text=ConstantDataArray::getString(context,"GPL");
  auto *license=new GlobalVariable(*module,text->getType(),true,
      GlobalValue::ExternalLinkage,text,"__fixture_license");
  license->setSection("license");
 }
 // Keep the fixture input in its own ordinary map; normalize source storage
 // sections just as the whole-image measurement driver does.
 for (GlobalVariable &global:module->globals())
  if (!global.isDeclaration() && !global.hasAppendingLinkage() && global.hasSection() &&
      global.getSection()!="license" && global.getSection()!=".bss.wkio")
   global.setSection("");
 if(verifyModule(*module,&errs()))return 5;
 std::error_code ec;raw_fd_ostream output(argv[3],ec,sys::fs::OF_None);if(ec)return 6;
 WriteBitcodeToFile(*module,output);return 0;
}
