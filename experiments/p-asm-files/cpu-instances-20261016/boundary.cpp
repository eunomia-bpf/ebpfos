// SPDX-License-Identifier: GPL-2.0-only
// One class PoC: original runqueue producer -> direct native lock/unlock.
// All types and the embedded lock displacement come from the running image.
#include "tools/componentizer/native_set/cpu_instance_names.h"
#include "tools/componentizer/btf_debug_types.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  LLVMContext context;Module module("cpu-instance-boundary",context);
  module.setTargetTriple("bpf");module.setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
  ebpfos::ImageTypes types(argv[1],module.getDataLayout());auto &image=types.image;
  DIBuilder debug(module);auto *file=debug.createFile("cpu-instance-boundary.c","/");
  auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"BTF boundary family",true,"",0);
  ebpfos::DebugTypes descriptions(types,debug,file,true);
  auto *ptr=PointerType::get(context,0);auto *u32=Type::getInt32Ty(context);auto *word=Type::getInt64Ty(context);
  auto bind=[&](StringRef name,Type *result,ArrayRef<Type *> arguments) {
    auto ids=image.find(BTF_KIND_FUNC,name);if(ids.size()!=1)report_fatal_error("missing unique native PoC function");
    auto *proto=image.type(image.type(ids[0])->type);
    if(!btf_is_func_proto(proto) || btf_vlen(proto)!=arguments.size())report_fatal_error("native PoC prototype arity");
    auto *signature=dyn_cast_or_null<DISubroutineType>(descriptions.get(image.type(ids[0])->type));
    if(!signature || !descriptions.supported)report_fatal_error("native PoC source description");
    auto *native=Function::Create(FunctionType::get(result,arguments,false),GlobalValue::ExternalLinkage,name,module);
    native->addFnAttr(Attribute::NoUnwind);
    native->setSection(".ksyms");native->setSubprogram(debug.createFunction(file,name,name,file,1,signature,1,DINode::FlagPrototyped));
    return std::make_pair(native,proto);
  };
  auto [getter,getProto]=bind(ebpfos::native_set::cpuInstanceName("runqueues"),ptr,{u32});
  auto [lock,lockProto]=bind("_raw_spin_lock_irqsave",word,{ptr});
  auto [unlock,unlockProto]=bind("_raw_spin_unlock_irqrestore",Type::getVoidTy(context),{ptr,word});
  auto pointee=[&](unsigned id) {
    auto *p=image.type(image.strip(id,false));
    if(!p || !btf_is_ptr(p))report_fatal_error("native PoC pointer argument");
    return image.strip(p->type,false);
  };
  unsigned rq=pointee(getProto->type),raw=pointee(btf_params(lockProto)[0].type);
  if(pointee(btf_params(unlockProto)[0].type)!=raw)report_fatal_error("native lock/unlock identity");
  auto *record=image.type(rq);SmallVector<unsigned,4> offsets;
  if(!record || !btf_is_struct(record))return 3;
  for(unsigned i=0;i<btf_vlen(record);++i)
    if(image.strip(btf_members(record)[i].type,false)==raw &&
        !btf_member_bitfield_size(record,i) && !(btf_member_bit_offset(record,i)%8))
      offsets.push_back(btf_member_bit_offset(record,i)/8);
  if(offsets.size()!=1)report_fatal_error("native PoC requires one embedded lock");
  auto *entry=Function::Create(FunctionType::get(word,{ptr},false),GlobalValue::ExternalLinkage,"boundary",module);
  entry->addFnAttr(Attribute::NoUnwind);
  entry->setSection("syscall");auto *u64=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
  auto *scope=debug.createFunction(file,"boundary","boundary",file,1,
      debug.createSubroutineType(debug.getOrCreateTypeArray({u64,debug.createPointerType(u64,64)})),1,
      DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  scope->replaceUnit(unit);entry->setSubprogram(scope);
  auto *parameter=debug.createParameterVariable(scope,"context",1,file,1,
      cast<DIType>(scope->getType()->getTypeArray()[1]),true);
  auto *start=BasicBlock::Create(context,"entry",entry),*valid=BasicBlock::Create(context,"valid",entry),*invalid=BasicBlock::Create(context,"invalid",entry);
  IRBuilder<> b(start);b.SetCurrentDebugLocation(DILocation::get(context,1,0,scope));
  debug.insertDbgValueIntrinsic(entry->getArg(0),parameter,debug.createExpression(),
      DILocation::get(context,1,0,scope),start);
  auto *cpu=b.CreateTrunc(b.CreateLoad(word,entry->getArg(0)),u32);
  auto *selected=b.CreateCall(getter,{cpu});
  b.CreateCondBr(b.CreateICmpEQ(selected,ConstantPointerNull::get(ptr)),invalid,valid);
  b.SetInsertPoint(invalid);b.CreateRet(b.getInt64(1));b.SetInsertPoint(valid);
  auto *address=b.CreateGEP(b.getInt8Ty(),selected,b.getInt64(offsets[0]));
  auto *flags=b.CreateCall(lock,{address});b.CreateCall(unlock,{address,flags});b.CreateRet(b.getInt64(0));
  auto *license=new GlobalVariable(module,ArrayType::get(b.getInt8Ty(),4),true,GlobalValue::ExternalLinkage,
      ConstantDataArray::getString(context,"GPL"),"_license");license->setSection("license");
  module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);debug.finalize();
  if(verifyModule(module,&errs()))return 4;
  std::error_code ec;raw_fd_ostream output(argv[2],ec);if(ec)return 5;WriteBitcodeToFile(module,output);
  outs()<<json::Value(json::Object{{"object","runqueues"},{"return_type",rq},{"lock_type",raw},
      {"lock_offset",offsets[0]},{"native_calls",3},{"forwarders",0}})<<'\n';
}
