// SPDX-License-Identifier: GPL-2.0-only
// Overlay a C-compiled policy at an explicit root, retaining its source ABI.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Linker/Linker.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/SourceMgr.h>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=6)return 2;LLVMContext c;SMDiagnostic error;
 auto m=parseIRFile(argv[1],error,c),p=parseIRFile(argv[2],error,c);
 if(!m||!p){error.print(argv[0],errs());return 3;}
 if(Linker::linkModules(*m,std::move(p)))return 4;
 auto *root=m->getFunction(argv[3]),*policy=m->getFunction(argv[4]);
 if(!root||root->isDeclaration()||!policy||policy->isDeclaration()||root->getFunctionType()!=policy->getFunctionType())return 5;
 auto *debug=root->getSubprogram();root->deleteBody();
 root->setSubprogram(debug);
 auto *entry=BasicBlock::Create(c,"agent.policy",root);IRBuilder<> b(entry);
 if(debug)b.SetCurrentDebugLocation(DILocation::get(c,debug->getLine(),0,debug));
 SmallVector<Value*,8> args;for(auto &a:root->args())args.push_back(&a);
 auto *call=b.CreateCall(policy,args);b.CreateRet(call);
 policy->setLinkage(GlobalValue::InternalLinkage);
 policy->addFnAttr(Attribute::AlwaysInline);
 if(verifyModule(*m,&errs()))return 6;
 std::error_code ec;raw_fd_ostream out(argv[5],ec,sys::fs::OF_None);
 if(ec)return 7;WriteBitcodeToFile(*m,out);return 0;
}
