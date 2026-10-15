// SPDX-License-Identifier: GPL-2.0-only
// Generate bounds-only diagnostics over actual scheduler class objects.
#include "kernel_linker_arrays.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;LLVMContext context;SMDiagnostic error;
 auto module=parseIRFile(argv[1],error,context);if(!module)return 3;
 auto *start=module->getGlobalVariable("__sched_class_highest"),*end=module->getGlobalVariable("__sched_class_lowest");
 DIType *pointer=nullptr;
 for(auto &f:*module)for(auto &b:f)for(auto &p:b.phis())if(p.getType()->isPointerTy()) {
  SmallVector<DbgVariableIntrinsic*,4> uses;findDbgUsers(uses,&p);
  if(p.getIncomingValue(0)!=start && p.getIncomingValue(1)!=start)continue;
  if(!uses.empty())pointer=uses.front()->getVariable()->getType();
 }
 if(!pointer || !start || !end)return 4;
 auto *element=cast<ArrayType>(start->getValueType())->getElementType();
 bool outside=StringRef(argv[2])=="outside";std::string name=outside?"kernel_class_table_overrun":"kernel_class_table_present";
 auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(context),false),GlobalValue::ExternalLinkage,name,*module);
 DIBuilder debug(*module,true);auto *file=debug.createFile("linker-array-diagnostic.c","/");
 auto *cu=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"diagnostic only",true,"",0);
 auto *word=debug.createBasicType("long unsigned int",64,dwarf::DW_ATE_unsigned);
 auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({word}));
 auto *sp=debug.createFunction(file,name,name,file,1,signature,1,DINode::FlagZero,DISubprogram::SPFlagDefinition);sp->replaceUnit(cu);f->setSubprogram(sp);
 auto *local=debug.createAutoVariable(sp,"c",file,1,pointer);
 auto *entry=BasicBlock::Create(context,"entry",f),*loop=BasicBlock::Create(context,"loop",f),*latch=BasicBlock::Create(context,"latch",f),*exit=BasicBlock::Create(context,"exit",f);
 IRBuilder<> b(entry);b.CreateCondBr(b.CreateICmpULT(start,end),loop,exit);
 b.SetInsertPoint(loop);auto *p=b.CreatePHI(start->getType(),2,"c"),*sum=b.CreatePHI(b.getInt64Ty(),2,"sum");p->addIncoming(start,entry);sum->addIncoming(b.getInt64(0),entry);
 debug.insertDbgValueIntrinsic(p,local,debug.createExpression(),DILocation::get(context,1,1,sp),loop);
 Value *value;
 if(outside) {
  auto *address=b.CreateGEP(b.getInt8Ty(),p,b.getInt64(module->getDataLayout().getTypeAllocSize(element)));
  auto *read=b.CreateLoad(b.getInt8Ty(),address);read->setVolatile(true);value=b.CreateZExt(read,b.getInt64Ty());
 } else {
  auto *address=b.CreateStructGEP(element,p,14);auto *read=b.CreateLoad(b.getPtrTy(),address);
  value=b.CreateZExt(b.CreateICmpNE(read,ConstantPointerNull::get(b.getPtrTy())),b.getInt64Ty());
 }
 auto *total=b.CreateAdd(sum,value);b.CreateBr(latch);b.SetInsertPoint(latch);auto *next=b.CreateGEP(element,p,b.getInt64(1));p->addIncoming(next,latch);sum->addIncoming(total,latch);b.CreateCondBr(b.CreateICmpULT(next,end),loop,exit);
 b.SetInsertPoint(exit);auto *result=b.CreatePHI(b.getInt64Ty(),2);result->addIncoming(b.getInt64(0),entry);result->addIncoming(total,latch);b.CreateRet(result);debug.finalize();
 std::error_code ec;raw_fd_ostream out(argv[3],ec,sys::fs::OF_None);if(ec)return 5;WriteBitcodeToFile(*module,out);return 0;
}
