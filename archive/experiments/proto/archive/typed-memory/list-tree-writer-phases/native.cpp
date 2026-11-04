// SPDX-License-Identifier: GPL-2.0-only
// Extract a few unchanged native bodies and their actual direct callees.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/IPO/GlobalDCE.h"
#include "llvm/IR/PassManager.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include <set>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=3)return 2;LLVMContext c;SMDiagnostic e;
  auto m=getLazyIRFileModule(argv[1],e,c,true);if(!m){e.print(argv[0],errs());return 3;}
  std::set<Function*> keep;SmallVector<Function*> todo;
  for(auto name:{"list_sort","rb_insert_color","rb_erase"}) {
    auto *f=m->getFunction(name);if(!f)return 4;todo.push_back(f);
  }
  while(!todo.empty()) {
    auto *f=todo.pop_back_val();if(!keep.insert(f).second)continue;
    if(auto error=f->materialize()){logAllUnhandledErrors(std::move(error),errs());return 5;}
    for(auto &i:instructions(f))if(auto *call=dyn_cast<CallBase>(&i))
      if(auto *callee=call->getCalledFunction();callee && !callee->isDeclaration() && !callee->isIntrinsic())todo.push_back(callee);
  }
  ValueToValueMapTy map;auto selected=CloneModule(*m,map,[&](const GlobalValue *v){return isa<Function>(v) && keep.count(const_cast<Function*>(cast<Function>(v)));});
  // Discard unrelated image assembly, globals and exports in this native test.
  selected->setModuleInlineAsm("");
  for(auto &f:*selected)if(f.isDeclaration())f.setLinkage(GlobalValue::ExternalLinkage);
  for(auto &g:selected->globals())g.setLinkage(GlobalValue::ExternalLinkage);
  for(auto &alias:make_early_inc_range(selected->aliases())) {
    if(!alias.use_empty()){errs()<<"selected body uses an alias: "<<alias.getName()<<'\n';return 7;}
    alias.eraseFromParent();
  }
  StripDebugInfo(*selected);
  ModuleAnalysisManager am;GlobalDCEPass().run(*selected,am);
  for(auto &f:*selected)if(!f.isDeclaration())outs()<<f.getName()<<'\n';
  if(verifyModule(*selected,&errs()))return 6;
  std::error_code ec;raw_fd_ostream out(argv[2],ec);if(ec)return 7;WriteBitcodeToFile(*selected,out);
}
