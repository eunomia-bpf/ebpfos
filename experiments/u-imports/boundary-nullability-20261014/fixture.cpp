// SPDX-License-Identifier: GPL-2.0-only
// Preserve the canonical task description; emit the guarded C source shape.
#include "btf_image.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=5)return 1;LLVMContext c;SMDiagnostic error;
 auto taskModule=parseIRFile(argv[1],error,c),native=parseIRFile(argv[2],error,c);
 if(!taskModule||!native)return 2;
 auto *task=dyn_cast<DIDerivedType>(taskModule->getFunction("embedded_read")->getSubprogram()->getType()->getTypeArray()[1]);
 auto *record=dyn_cast<DICompositeType>(task->getBaseType());DIDerivedType *priority=nullptr;
 for(auto *node:record->getElements())if(auto *field=dyn_cast<DIDerivedType>(node);field&&field->getName()=="prio")priority=field;
 ebpfos::BTF image(argv[3]);auto ids=image.find(BTF_KIND_FUNC,"task_dump_owner");auto *old=native->getFunction("task_dump_owner");
 if(!priority||ids.size()!=1||!old||old->arg_size()!=4)return 3;
 Module m("guarded-object-source",c);m.setTargetTriple("bpf");m.setDataLayout(native->getDataLayout());m.addModuleFlag(Module::Warning,"Debug Info Version",3);m.addModuleFlag(Module::Warning,"Dwarf Version",4);
 DIBuilder debug(m);auto *file=debug.createFile("guarded-object-source.c",".");auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"LLVM source contract diagnostic",false,"",0);
 auto *u32=debug.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);auto *ptr=PointerType::getUnqual(c);auto *i32=Type::getInt32Ty(c);
 auto *consumer=Function::Create(old->getFunctionType(),GlobalValue::ExternalLinkage,"task_dump_owner",m);consumer->setAttributes(old->getAttributes());consumer->setSubprogram(old->getSubprogram());consumer->setSection(".ksyms");
 consumer->setMetadata("ebpfos.native.entry",MDNode::get(c,{MDString::get(c,"task_dump_owner"),MDString::get(c,"task_dump_owner"),ConstantAsMetadata::get(ConstantInt::get(i32,ids[0])),ConstantAsMetadata::get(ConstantInt::get(i32,image.type(ids[0])->type))}));
 auto *f=Function::Create(FunctionType::get(i32,{ptr,i32},false),GlobalValue::ExternalLinkage,"guarded_owner",m);f->addFnAttr(Attribute::NoInline);
 auto *scope=debug.createFunction(file,"guarded_owner","guarded_owner",file,1,debug.createSubroutineType(debug.getOrCreateTypeArray({u32,task,u32})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);scope->replaceUnit(unit);f->setSubprogram(scope);
 auto *entry=BasicBlock::Create(c,"entry",f),*owner=BasicBlock::Create(c,"owner",f),*read=BasicBlock::Create(c,"read",f);
 IRBuilder<> b(entry);auto *loc=DILocation::get(c,1,0,scope);b.SetCurrentDebugLocation(loc);
 auto *uid=b.CreateAlloca(i32),*gid=b.CreateAlloca(i32);
 for(unsigned n=0;n<2;n++){auto *v=debug.createParameterVariable(scope,n?"input":"task",n+1,file,1,n?static_cast<DIType*>(u32):task,true);debug.insertDbgValueIntrinsic(f->getArg(n),v,debug.createExpression(),loc,entry);}
 b.CreateCondBr(b.CreateICmpNE(b.CreateAnd(f->getArg(1),b.getInt32(1)),b.getInt32(0)),owner,read);
 b.SetInsertPoint(owner);b.CreateStore(b.getInt32(0),uid);b.CreateStore(b.getInt32(0),gid);auto *call=b.CreateCall(consumer,{f->getArg(0),b.getInt16(0),uid,gid});call->setMetadata("ebpfos.native.entry",consumer->getMetadata("ebpfos.native.entry"));b.CreateRet(b.CreateXor(f->getArg(1),b.CreateXor(b.CreateLoad(i32,uid),b.CreateLoad(i32,gid))));
 b.SetInsertPoint(read);auto *address=b.CreateConstGEP1_64(b.getInt8Ty(),f->getArg(0),priority->getOffsetInBits()/8);b.CreateRet(b.CreateXor(f->getArg(1),b.CreateLoad(i32,address)));
 auto *member=debug.createMemberType(file,"input",file,1,32,32,0,DINode::FlagZero,u32);auto *result=debug.createMemberType(file,"result",file,1,32,32,32,DINode::FlagZero,u32);auto *ctx=debug.createStructType(file,"FixtureContext",file,1,64,32,DINode::FlagZero,nullptr,debug.getOrCreateArray({member,result}));
 auto *program=Function::Create(FunctionType::get(i32,{ptr},false),GlobalValue::ExternalLinkage,"guarded_entry",m);program->setSection("syscall");auto *ps=debug.createFunction(file,"guarded_entry","guarded_entry",file,1,debug.createSubroutineType(debug.getOrCreateTypeArray({u32,debug.createPointerType(ctx,64)})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);ps->replaceUnit(unit);program->setSubprogram(ps);
 debug.createParameterVariable(ps,"ctx",1,file,1,dyn_cast<DIType>(ps->getType()->getTypeArray()[1]),true);
 auto *tuple=StructType::get(c,{i32,ptr});
 auto *producer=Function::Create(FunctionType::get(tuple,{i32},false),GlobalValue::InternalLinkage,"pointer_record",m);
 IRBuilder<> q(BasicBlock::Create(c,"entry",producer));auto *helper=ConstantExpr::getIntToPtr(q.getInt64(158),ptr);auto *current=q.CreateCall(FunctionType::get(ptr,{},false),helper,{});
 auto *selected=q.CreateSelect(q.CreateICmpEQ(q.CreateAnd(producer->getArg(0),q.getInt32(2)),q.getInt32(0)),current,ConstantPointerNull::get(ptr));
 Value *returned=UndefValue::get(tuple);returned=q.CreateInsertValue(returned,producer->getArg(0),{0});returned=q.CreateInsertValue(returned,selected,{1});q.CreateRet(returned);
 auto *mainEntry=BasicBlock::Create(c,"entry",program),*mainLive=BasicBlock::Create(c,"live",program),*mainNull=BasicBlock::Create(c,"null",program);
 IRBuilder<> p(mainEntry);p.SetCurrentDebugLocation(DILocation::get(c,1,0,ps));auto *input=p.CreateLoad(i32,program->getArg(0));auto *recordCall=p.CreateCall(producer,{input});auto *taskValue=p.CreateExtractValue(recordCall,{1});
 p.CreateCondBr(p.CreateICmpEQ(taskValue,ConstantPointerNull::get(ptr)),mainNull,mainLive);
 p.SetInsertPoint(mainNull);p.CreateRet(p.CreateXor(input,p.getInt32(0x5eed)));
 p.SetInsertPoint(mainLive);p.CreateRet(p.CreateCall(f,{taskValue,input}));
 auto *license=new GlobalVariable(m,ArrayType::get(p.getInt8Ty(),4),true,GlobalValue::ExternalLinkage,ConstantDataArray::getString(c,"GPL"),"_license");license->setSection("license");debug.finalize();if(verifyModule(m,&errs()))return 4;std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 5;WriteBitcodeToFile(m,output);return 0;
}
