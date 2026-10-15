// SPDX-License-Identifier: GPL-2.0-only
// A bounded scalar view must never authorize stores or an over-wide access.
#include "views.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Module.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Transforms/IPO/GlobalDCE.h>
using namespace llvm;
int main(int argc,char **argv){if(argc!=5)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;auto *old=m->getFunction("__wk_load_component");if(!old)return 4;old->setName("unexecuted_original_root");old->setSection(".text");for(auto &f:*m)if(!f.isDeclaration())f.setLinkage(GlobalValue::InternalLinkage);auto *g=m->getGlobalVariable(argv[2]);if(!g)return 5;IRBuilder<> b(c);auto *root=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"root",*m);root->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",root));StringRef mode=argv[3];if(mode=="store")b.CreateStore(Constant::getNullValue(g->getValueType()),g)->setVolatile(true);else if(mode=="wide"){auto *read=b.CreateLoad(b.getInt64Ty(),g);read->setVolatile(true);}else return 6;b.CreateRet(b.getInt32(0));DIBuilder d(*m,true);auto *file=d.createFile("scalar-view-refusal",".");d.createCompileUnit(dwarf::DW_LANG_C,file,"negative bounds control",false,"",0);auto *s=d.createFunction(file,"root","root",file,1,d.createSubroutineType(d.getOrCreateTypeArray({d.createBasicType("int",32,dwarf::DW_ATE_signed)})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);root->setSubprogram(s);for(auto &bb:*root)for(auto &i:bb)i.setDebugLoc(DILocation::get(c,1,1,s));d.finalize();for(auto n:{"llvm.used","llvm.compiler.used"})if(auto *g=m->getGlobalVariable(n))g->eraseFromParent();ModuleAnalysisManager am;GlobalDCEPass().run(*m,am);if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;}
