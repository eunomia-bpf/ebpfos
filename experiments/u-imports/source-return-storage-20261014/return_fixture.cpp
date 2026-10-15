// SPDX-License-Identifier: GPL-2.0-only
// Private bytes, with the actual sched_rt_entity source layout for two fields.
#include "tools/componentizer/btf_debug_types.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
 assert(argc==3);LLVMContext c;Module m("private-return-layout-control",c);
 m.setTargetTriple("bpf");m.setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 m.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
 ebpfos::ImageTypes types(argv[1],m.getDataLayout());auto ids=types.image.find(BTF_KIND_STRUCT,"sched_rt_entity");assert(ids.size()==1);
 unsigned id=ids[0],size=types.image.type(id)->size;
 auto offset=[&](StringRef name){auto *t=types.image.type(id);for(unsigned n=0;n<btf_vlen(t);++n)if(name==btf__name_by_offset(types.image.data,btf_members(t)[n].name_off)){assert(!btf_member_bitfield_size(t,n)&&btf_member_bit_offset(t,n)%8==0);return btf_member_bit_offset(t,n)/8;}llvm_unreachable("field");};
 unsigned a=offset("on_rq"),b=offset("on_list"),guard=offset("time_slice"),back=offset("back");assert(a+2==b&&b+2<=size&&back+8<=size);
 DIBuilder d(m);auto *file=d.createFile("rt-width-control.c","/");auto *unit=d.createCompileUnit(dwarf::DW_LANG_C11,file,"return control",true,"",0);
 ebpfos::DebugTypes imported(types,d,file,true);auto *record=imported.get(id);assert(record&&imported.supported);
 auto *u16=d.createBasicType("unsigned short",16,dwarf::DW_ATE_unsigned),*u32=d.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned),*u64=d.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
 auto *pointer=d.createPointerType(record,64);auto *wordPointer=d.createPointerType(u64,64);
 auto *helper=Function::Create(FunctionType::get(PointerType::getUnqual(c),{PointerType::getUnqual(c),Type::getInt16Ty(c),Type::getInt16Ty(c)},false),GlobalValue::InternalLinkage,"retain_pair",m);helper->addFnAttr(Attribute::NoInline);
 auto *scope=d.createFunction(file,"retain_pair","retain_pair",file,1,d.createSubroutineType(d.getOrCreateTypeArray({pointer,pointer,u16,u16})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition|DISubprogram::SPFlagLocalToUnit);scope->replaceUnit(unit);helper->setSubprogram(scope);
 d.createParameterVariable(scope,"p",1,file,1,pointer,true);d.createParameterVariable(scope,"a",2,file,1,u16,true);d.createParameterVariable(scope,"b",3,file,1,u16,true);
 auto *factory=Function::Create(FunctionType::get(PointerType::getUnqual(c),{PointerType::getUnqual(c),Type::getInt16Ty(c)},false),GlobalValue::InternalLinkage,"private_factory",m);factory->addFnAttr(Attribute::NoInline);
 auto *factoryScope=d.createFunction(file,"private_factory","private_factory",file,1,d.createSubroutineType(d.getOrCreateTypeArray({pointer,pointer,u16})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition|DISubprogram::SPFlagLocalToUnit);factoryScope->replaceUnit(unit);factory->setSubprogram(factoryScope);d.createParameterVariable(factoryScope,"p",1,file,1,pointer,true);d.createParameterVariable(factoryScope,"a",2,file,1,u16,true);
 IRBuilder<> allocate(BasicBlock::Create(c,"entry",factory));allocate.SetCurrentDebugLocation(DILocation::get(c,1,0,factoryScope));
 allocate.CreateRet(allocate.CreateSelect(allocate.CreateICmpEQ(allocate.CreateAnd(factory->getArg(1),allocate.getInt16(1)),allocate.getInt16(0)),factory->getArg(0),ConstantPointerNull::get(PointerType::getUnqual(c))));
 IRBuilder<> body(BasicBlock::Create(c,"entry",helper));body.SetCurrentDebugLocation(DILocation::get(c,1,0,scope));
 auto *p=body.CreateCall(factory,{helper->getArg(0),helper->getArg(1)});
 auto *values=BasicBlock::Create(c,"values",helper),*done=BasicBlock::Create(c,"done",helper);
 body.CreateCondBr(body.CreateICmpNE(p,ConstantPointerNull::get(PointerType::getUnqual(c))),values,done);
 body.SetInsertPoint(values);
 body.CreateAlignedStore(helper->getArg(1),body.CreateGEP(body.getInt8Ty(),p,body.getInt64(a)),Align(2));
 body.CreateAlignedStore(helper->getArg(2),body.CreateGEP(body.getInt8Ty(),p,body.getInt64(b)),Align(2));body.CreateBr(done);
 body.SetInsertPoint(done);body.CreateRet(p);
 std::vector<uint8_t> pattern(size,0xa5);
 auto *data=new GlobalVariable(m,ArrayType::get(Type::getInt8Ty(c),size),false,GlobalValue::InternalLinkage,ConstantDataArray::get(c,pattern),"private_rt");data->setAlignment(Align(8));
 auto *byte=d.createBasicType("unsigned char",8,dwarf::DW_ATE_unsigned);auto *array=d.createArrayType(size*8,64,byte,d.getOrCreateArray({d.getOrCreateSubrange(0,size)}));data->addDebugInfo(d.createGlobalVariableExpression(unit,"private_rt","private_rt",file,1,array,true));
 auto *entry=Function::Create(FunctionType::get(Type::getInt32Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"scalar_entry",m);entry->setSection("syscall");auto *entryScope=d.createFunction(file,"scalar_entry","scalar_entry",file,1,d.createSubroutineType(d.getOrCreateTypeArray({u32,wordPointer})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);entryScope->replaceUnit(unit);entry->setSubprogram(entryScope);d.createParameterVariable(entryScope,"input",1,file,1,wordPointer,true);
 IRBuilder<> run(BasicBlock::Create(c,"entry",entry));run.SetCurrentDebugLocation(DILocation::get(c,1,0,entryScope));
 auto cell=[&](unsigned n){return run.CreateGEP(run.getInt64Ty(),entry->getArg(0),run.getInt64(n));};
 auto *left=run.CreateTrunc(run.CreateLoad(run.getInt64Ty(),cell(0)),run.getInt16Ty()),*right=run.CreateTrunc(run.CreateLoad(run.getInt64Ty(),cell(1)),run.getInt16Ty());run.CreateAlignedStore(run.getInt16(0xa5a5),run.CreateGEP(run.getInt8Ty(),data,run.getInt64(a)),Align(2));run.CreateAlignedStore(run.getInt16(0xa5a5),run.CreateGEP(run.getInt8Ty(),data,run.getInt64(b)),Align(2));auto *returned=run.CreateCall(helper,{data,left,right});
 auto read=[&](unsigned bytes,Type *type){return run.CreateAlignedLoad(type,run.CreateGEP(run.getInt8Ty(),data,run.getInt64(bytes)),Align(2));};
 auto *pair=read(a,run.getInt32Ty()),*before=read(guard,run.getInt32Ty()),*after=read(back,run.getInt64Ty());
 run.CreateStore(run.CreateZExt(pair,run.getInt64Ty()),cell(22));run.CreateStore(run.CreateZExt(before,run.getInt64Ty()),cell(23));run.CreateStore(after,cell(24));run.CreateStore(run.CreateZExt(run.CreateICmpNE(returned,ConstantPointerNull::get(PointerType::getUnqual(c))),run.getInt64Ty()),cell(25));run.CreateRet(pair);
 auto *license=new GlobalVariable(m,ArrayType::get(Type::getInt8Ty(c),4),true,GlobalValue::ExternalLinkage,ConstantDataArray::getString(c,"GPL"),"rt_width_license");license->setSection("license");d.finalize();assert(!verifyModule(m,&errs()));std::error_code ec;raw_fd_ostream out(argv[2],ec);assert(!ec);WriteBitcodeToFile(m,out);
}
