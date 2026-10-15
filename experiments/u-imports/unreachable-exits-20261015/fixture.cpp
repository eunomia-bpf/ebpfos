// SPDX-License-Identifier: GPL-2.0-only
// Defined inputs take the returning branch; the other edge is source UB.
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=2)return 1;LLVMContext c;Module m("source-unreachable-exit",c);
  m.setTargetTriple("bpf");m.setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
  m.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  DIBuilder d(m);auto *file=d.createFile("source-unreachable.c","/");
  auto *unit=d.createCompileUnit(dwarf::DW_LANG_C11,file,"source exit control",true,"",0);
  auto *word=d.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
  auto *integer=d.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);
  auto *pointer=d.createPointerType(word,64);
  auto describe=[&](Function *f,ArrayRef<Metadata *> types,bool local) {
    auto flags=DISubprogram::SPFlagDefinition;
    if(local)flags|=DISubprogram::SPFlagLocalToUnit;
    auto *s=d.createFunction(file,f->getName(),f->getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray(types)),1,DINode::FlagPrototyped,flags);s->replaceUnit(unit);f->setSubprogram(s);
    for(unsigned i=0;i<f->arg_size();++i)d.createParameterVariable(s,"input",i+1,file,1,cast<DIType>(types[i+1]),true);
    return s;
  };
  auto *end=Function::Create(FunctionType::get(Type::getVoidTy(c),{Type::getInt64Ty(c)},false),GlobalValue::InternalLinkage,"undefined_end",m);
  end->addFnAttr(Attribute::NoReturn);end->addFnAttr(Attribute::NoInline);
  auto *s=describe(end,{nullptr,word},true);IRBuilder<> dead(BasicBlock::Create(c,"entry",end));dead.SetCurrentDebugLocation(DILocation::get(c,1,0,s));
  auto *clock=ConstantExpr::getIntToPtr(dead.getInt64(5),dead.getPtrTy());dead.CreateCall(FunctionType::get(dead.getInt64Ty(),false),clock,{});dead.CreateUnreachable();
  auto *work=Function::Create(FunctionType::get(Type::getInt64Ty(c),{Type::getInt64Ty(c),Type::getInt64Ty(c)},false),GlobalValue::InternalLinkage,"source_work",m);work->addFnAttr(Attribute::NoInline);
  s=describe(work,{word,word,word},true);IRBuilder<> body(BasicBlock::Create(c,"entry",work));body.SetCurrentDebugLocation(DILocation::get(c,1,0,s));
  auto *good=BasicBlock::Create(c,"defined",work),*bad=BasicBlock::Create(c,"undefined",work);
  body.CreateCondBr(body.CreateICmpEQ(work->getArg(0),body.getInt64(0x8000000000000001ULL)),bad,good);
  body.SetInsertPoint(good);auto *value=body.CreateAdd(body.CreateXor(work->getArg(0),work->getArg(1)),body.CreateLShr(work->getArg(0),13));body.CreateRet(value);
  body.SetInsertPoint(bad);auto *call=body.CreateCall(end,{work->getArg(0)});call->addFnAttr(Attribute::NoReturn);body.CreateUnreachable();
  auto *entry=Function::Create(FunctionType::get(Type::getInt32Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"scalar_entry",m);entry->setSection("syscall");s=describe(entry,{integer,pointer},false);
  IRBuilder<> run(BasicBlock::Create(c,"entry",entry));run.SetCurrentDebugLocation(DILocation::get(c,1,0,s));auto cell=[&](unsigned i){return run.CreateGEP(run.getInt64Ty(),entry->getArg(0),run.getInt64(i));};
  auto *a=run.CreateLoad(run.getInt64Ty(),cell(0)),*b=run.CreateLoad(run.getInt64Ty(),cell(1));auto *result=run.CreateCall(work,{a,b});
  run.CreateStore(result,cell(22));run.CreateStore(run.CreateXor(a,run.getInt64(0xa5a5a5a5a5a5a5a5ULL)),cell(23));run.CreateStore(run.CreateAdd(a,b),cell(24));run.CreateStore(run.getInt64(0),cell(25));run.CreateRet(run.CreateTrunc(result,run.getInt32Ty()));
  auto *license=new GlobalVariable(m,ArrayType::get(Type::getInt8Ty(c),4),true,GlobalValue::ExternalLinkage,ConstantDataArray::getString(c,"GPL"),"unreachable_license");license->setSection("license");d.finalize();if(verifyModule(m,&errs()))return 2;
  std::error_code error;raw_fd_ostream out(argv[1],error);if(error)return 3;WriteBitcodeToFile(m,out);
}
