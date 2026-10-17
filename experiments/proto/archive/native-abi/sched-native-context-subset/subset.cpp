// SPDX-License-Identifier: GPL-2.0-only
// Select original pure bodies for RT's allowed fallback, without ABI adapters.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Transforms/IPO/GlobalDCE.h>
#include <llvm/Transforms/IPO/StripDeadPrototypes.h>
#include <llvm/Transforms/IPO/StripSymbols.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <fstream>
#include <set>
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);
 if(!m){error.print(argv[0],errs());return 3;}
 std::ifstream list(argv[2]);std::string id,name;std::set<Function*> selected;
 while(list>>id>>name){
  auto *f=m->getFunction(name);if(!f||f->isDeclaration()||f->isVarArg()||f->arg_size()>5)return 4;
  for(auto &argument:f->args())if(!argument.getType()->isIntegerTy())return 4;
  for(auto &instruction:instructions(f)){
   if(isa<DbgInfoIntrinsic>(instruction))continue;
   bool arithmetic=false;if(auto *intrinsic=dyn_cast<IntrinsicInst>(&instruction))arithmetic=intrinsic->getIntrinsicID()==Intrinsic::umin||intrinsic->getIntrinsicID()==Intrinsic::umax;
   if(instruction.mayReadOrWriteMemory()||(isa<CallBase>(instruction)&&!arithmetic)||isa<AllocaInst>(instruction))return 5;
  }
  if(!selected.insert(f).second)return 6;
 }
 if(selected.empty())return 6;
 // Ordinary component selection. Every retained source definition stays
 // independently checked; unselected source bodies and their dependencies
 // are not part of this fallback object. No loop or source check is changed.
 for(auto n:{"llvm.used","llvm.compiler.used"})if(auto *used=m->getGlobalVariable(n))used->eraseFromParent();
 for(auto &f:*m)if(!f.isDeclaration()&&!selected.count(&f))f.setLinkage(GlobalValue::InternalLinkage);
 for(auto &g:m->globals())if(!g.isDeclaration()&&g.getSection()!="license")g.setLinkage(GlobalValue::InternalLinkage);
 IRBuilder<> b(c);auto *root=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"__wk_native_scalar_subset",*m);root->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",root));
 Value *sum=b.getInt32(0);
 for(auto *f:selected){SmallVector<Value*,5> args;for(auto &a:f->args())args.push_back(ConstantInt::get(a.getType(),0));auto *call=b.CreateCall(f,args);call->setCallingConv(f->getCallingConv());if(f->getReturnType()->isIntegerTy())sum=b.CreateXor(sum,b.CreateZExtOrTrunc(call,b.getInt32Ty()));}
 b.CreateRet(sum);
 DIBuilder d(*m,true);auto *file=d.createFile("native-scalar-subset",".");d.createCompileUnit(dwarf::DW_LANG_C,file,"Original scheduler subset diagnostic root",false,"",0);
 auto *u32=d.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);auto *ptr=d.createPointerType(u32,64);auto *sp=d.createFunction(file,root->getName(),root->getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray({u32,ptr})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);root->setSubprogram(sp);d.createParameterVariable(sp,"context",1,file,1,ptr,true);d.finalize();for(auto &bb:*root)for(auto &i:bb)i.setDebugLoc(DILocation::get(c,1,1,sp));
 ModuleAnalysisManager analysis;GlobalDCEPass().run(*m,analysis);StripDeadPrototypesPass().run(*m,analysis);StripDeadDebugInfoPass().run(*m,analysis);
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);outs()<<"selected_originals,"<<selected.size()<<'\n';return 0;
}
