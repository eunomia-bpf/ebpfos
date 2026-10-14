// SPDX-License-Identifier: GPL-2.0-only
// Read-only diagnostic exports, not replacements for Linux functions.
#include "tools/componentizer/btf_image_types.h"
#include "tools/componentizer/btf_object_layout.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
static DICompositeType *record(Function &function,unsigned index) {
 auto *type=cast<DIType>(function.getSubprogram()->getType()->getTypeArray()[index+1]);
 while(auto *derived=dyn_cast<DIDerivedType>(type))type=derived->getBaseType();
 return cast<DICompositeType>(type);
}
static unsigned offset(ebpfos::BTF &image,unsigned id,StringRef name) {
 auto *type=image.type(image.strip(id));assert(type && btf_is_struct(type));
 for(unsigned n=0;n<btf_vlen(type);++n)if(name==btf__name_by_offset(image.data,btf_members(type)[n].name_off)) {
  assert(!btf_member_bitfield_size(type,n) && btf_member_bit_offset(type,n)%8==0);
  return btf_member_bit_offset(type,n)/8;
 }
 llvm_unreachable("missing native field");
}
int main(int argc,char **argv) {
 assert(argc==5);LLVMContext context;SMDiagnostic diagnostic;
 auto pid=parseIRFile(argv[2],diagnostic,context),rq=parseIRFile(argv[3],diagnostic,context);assert(pid&&rq);
 auto *namespaceType=record(*pid->getFunction("find_task_by_pid_ns"),1);
 auto *queueType=record(*rq->getFunction("wakeup_preempt_idle"),0);
 Module module("native-storage-control",context);module.setTargetTriple("bpf");
 module.setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
 ebpfos::ImageTypes image(argv[1],module.getDataLayout());
 auto namespaces=image.image.find(BTF_KIND_STRUCT,"pid_namespace"),queues=image.image.find(BTF_KIND_STRUCT,"rq");
 assert(namespaces.size()==1 && queues.size()==1);
 unsigned ns=namespaces[0],queue=queues[0];
 assert(ebpfos::objectParameterLayout(image,ns,namespaceType));
 assert(ebpfos::objectParameterLayout(image,queue,queueType));
 DIBuilder debug(module);auto *file=debug.createFile("native-storage-control.c","/");
 auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"storage control",true,"",0);
 auto *word=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
 auto *dataType=ArrayType::get(Type::getInt64Ty(context),9);
 auto *data=new GlobalVariable(module,dataType,false,GlobalValue::ExternalLinkage,
     ConstantAggregateZero::get(dataType),"storage_record");data->setAlignment(Align(8));
 auto *array=debug.createArrayType(576,64,word,debug.getOrCreateArray({debug.getOrCreateSubrange(0,9)}));
 data->addDebugInfo(debug.createGlobalVariableExpression(unit,"storage_record","storage_record",file,1,array,false));
 auto *function=Function::Create(FunctionType::get(Type::getVoidTy(context),
     {PointerType::getUnqual(context),PointerType::getUnqual(context)},false),GlobalValue::ExternalLinkage,"storage_read",module);
 auto *np=debug.createPointerType(namespaceType,64),*qp=debug.createPointerType(queueType,64);
 auto *scope=debug.createFunction(file,"storage_read","storage_read",file,1,
     debug.createSubroutineType(debug.getOrCreateTypeArray({nullptr,np,qp})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
 scope->replaceUnit(unit);function->setSubprogram(scope);
 // Two ordinary checked test-export contracts. These are not source field
 // annotations; the kernel must verify both concrete callers against them.
 auto tags=debug.getOrCreateArray({MDTuple::get(context,{
     MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:trusted")})});
 debug.createParameterVariable(scope,"namespace",1,file,1,np,true,DINode::FlagZero,tags);
 debug.createParameterVariable(scope,"queue",2,file,1,qp,true,DINode::FlagZero,tags);
 IRBuilder<> body(BasicBlock::Create(context,"entry",function));
 body.SetCurrentDebugLocation(DILocation::get(context,1,0,scope));
 auto field=[&](Value *base,unsigned bytes) {
  auto *value=body.CreateLoad(body.getInt32Ty(),body.CreateGEP(body.getInt8Ty(),base,body.getInt64(bytes)));
  value->setAlignment(Align(4));value->setVolatile(true);return body.CreateZExt(value,body.getInt64Ty());
 };
 auto cell=[&](unsigned n){return body.CreateConstGEP2_64(dataType,data,0,n);};
 auto *index=body.CreateLoad(body.getInt64Ty(),cell(8));index->setVolatile(true);
 auto *input=body.CreateMul(index,body.getInt64(0x9e3779b97f4a7c15ULL));
 body.CreateStore(body.CreateAdd(index,body.getInt64(1)),cell(8));
 body.CreateStore(input,cell(1));
 auto *level=field(function->getArg(0),offset(image.image,ns,"level"));
 auto *nativeNs=image.image.type(image.image.strip(ns));unsigned common=0;
 for(unsigned n=0;n<btf_vlen(nativeNs);++n)if(StringRef("ns")==btf__name_by_offset(image.image.data,btf_members(nativeNs)[n].name_off))common=btf_members(nativeNs)[n].type;
 assert(common);auto *inum=field(function->getArg(0),offset(image.image,ns,"ns")+offset(image.image,common,"inum"));
 auto *cpu=field(function->getArg(1),offset(image.image,queue,"cpu"));
 auto *helper=ConstantExpr::getIntToPtr(body.getInt64(8),body.getPtrTy());
 auto *where=body.CreateCall(FunctionType::get(body.getInt64Ty(),{},false),helper,{});
 auto *result=body.CreateXor(body.CreateXor(input,inum),body.CreateXor(body.CreateShl(level,32),body.CreateShl(cpu,48)));
 for(auto pair:{std::pair<unsigned,Value *>{2,level},{3,inum},{4,cpu},{5,where},{6,result}})body.CreateStore(pair.second,cell(pair.first));
 body.CreateRetVoid();debug.finalize();assert(!verifyModule(module,&errs()));
 std::error_code error;raw_fd_ostream out(argv[4],error);assert(!error);WriteBitcodeToFile(module,out);
}
