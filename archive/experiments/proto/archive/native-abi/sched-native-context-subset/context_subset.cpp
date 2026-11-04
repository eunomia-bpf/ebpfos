// SPDX-License-Identifier: GPL-2.0-only
// Ordinary member selection: exclude complete closures needing unavailable
// instruction registrations. Never change a retained source function.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Module.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IR/Constants.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Transforms/IPO/GlobalDCE.h>
#include <llvm/Transforms/IPO/StripDeadPrototypes.h>
#include <llvm/Transforms/IPO/StripSymbols.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <fstream>
#include <set>
#include <functional>
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m){error.print(argv[0],errs());return 3;}
 auto *root=m->getFunction("__wk_load_component");if(!root||root->isDeclaration())return 4;
 auto blocked=[&](Function *start){std::set<Value*> seen;bool rejected=false;std::function<void(Value*)> visit=[&](Value *value){
  if(!seen.insert(value).second||rejected)return;
  if(auto *f=dyn_cast<Function>(value)){
   if(f->hasFnAttribute("ebpfos.koperation.func")){rejected=true;return;}
   if(f->isDeclaration())return;
   for(auto &i:instructions(f)){if(isa<DbgInfoIntrinsic>(i))continue;
    if(i.getMetadata("ebpfos.koperation.func")){rejected=true;return;}
    if(auto *call=dyn_cast<CallBase>(&i))if(call->isInlineAsm()){rejected=true;return;}
    for(Value *operand:i.operands())visit(operand);
   }
  }else if(auto *g=dyn_cast<GlobalVariable>(value)){if(g->hasInitializer())visit(g->getInitializer());}
  else if(auto *constant=dyn_cast<Constant>(value))for(Value *operand:constant->operands())visit(operand);
 };visit(start);return rejected;};
 std::ifstream list(argv[2]);std::ofstream report(argv[4]);report<<"source_id,function,selected,reason\n";
 std::set<Function*> keep,excluded;std::string id,name;
 while(list>>id>>name){auto *f=m->getFunction(name);if(!f||f->isDeclaration())return 5;bool omit=blocked(f);(omit?excluded:keep).insert(f);report<<id<<','<<name<<','<<!omit<<','<<(omit?"instruction_dependency":"no_instruction_dependency")<<'\n';}
 if(keep.empty()||excluded.empty())return 6;
 SmallVector<CallInst*,64> remove;
 for(auto &i:instructions(root))if(auto *call=dyn_cast<CallInst>(&i))if(excluded.count(call->getCalledFunction()))remove.push_back(call);
 if(remove.size()!=excluded.size())return 7;
 for(auto *call:remove){if(!call->getType()->isVoidTy())call->replaceAllUsesWith(Constant::getNullValue(call->getType()));call->eraseFromParent();}
 for(auto n:{"llvm.used","llvm.compiler.used"})if(auto *used=m->getGlobalVariable(n))used->eraseFromParent();
 for(auto &f:*m)if(!f.isDeclaration() && &f!=root&&!keep.count(&f))f.setLinkage(GlobalValue::InternalLinkage);
 for(auto &g:m->globals())if(!g.isDeclaration()&&g.getSection()!="license")g.setLinkage(GlobalValue::InternalLinkage);
 ModuleAnalysisManager analysis;GlobalDCEPass().run(*m,analysis);StripDeadPrototypesPass().run(*m,analysis);StripDeadDebugInfoPass().run(*m,analysis);
 for(auto &f:*m)if(!f.isDeclaration()&&blocked(&f))return 8;
 if(verifyModule(*m,&errs()))return 9;std::error_code ec;raw_fd_ostream output(argv[3],ec);if(ec)return 10;WriteBitcodeToFile(*m,output);outs()<<"selected_originals,"<<keep.size()<<"\nexcluded_originals,"<<excluded.size()<<'\n';return 0;
}
