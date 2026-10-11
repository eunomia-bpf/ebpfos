// SPDX-License-Identifier: GPL-2.0-only
// Native symbol isolation or caller-context linkage; no source-loop changes.
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);
 if(!m){err.print(argv[0],errs());return 3;}
 auto *f=m->getFunction("strcspn");if(!f || f->arg_size()!=1)return 4;
 if(StringRef(argv[2])=="native") f->setName("saved_strcspn");
 else if(StringRef(argv[2])=="static") {
  f->setLinkage(GlobalValue::InternalLinkage);
  auto *sp=f->getSubprogram();if(!sp)return 5;
  auto *local=DISubprogram::getDistinct(c,sp->getScope(),sp->getName(),sp->getLinkageName(),
    sp->getFile(),sp->getLine(),sp->getType(),sp->getScopeLine(),sp->getContainingType(),
    sp->getVirtualIndex(),sp->getThisAdjustment(),sp->getFlags(),sp->getSPFlags()|DISubprogram::SPFlagLocalToUnit,
    sp->getUnit(),sp->getTemplateParams(),sp->getDeclaration(),nullptr,sp->getThrownTypes(),sp->getAnnotations(),sp->getTargetFuncName());
  ValueToValueMapTy map;map.MD()[sp].reset(local);
  for(auto *unit:m->getNamedMetadata("llvm.dbg.cu")->operands())map.MD()[unit].reset(unit);
  local->replaceRetainedNodes(cast<MDTuple>(MapMetadata(sp->getRetainedNodes().get(),map,RF_IgnoreMissingLocals)));
  RemapFunction(*f,map,RF_IgnoreMissingLocals);f->setSubprogram(local);
 } else if(StringRef(argv[2])!="global")return 6;
 if(verifyModule(*m,&errs()))return 7;
 std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);
}
