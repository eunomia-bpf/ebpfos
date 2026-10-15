// SPDX-License-Identifier: GPL-2.0-only
// One ABI-composition family: shortened source -> full C -> scalar packet.
#include "constant_formal_calls.h"
#include "scalar_packet_calls.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 for(StringRef mode:{"seven","sixteen","seventeen","poison","killed",
     "missing_original","missing_wrapper","wrong_original","wrong_packet","tail_contract","direct"}) {
  unsigned count=mode=="sixteen"?16:mode=="seventeen"?17:7;
  LLVMContext c;Module m("constant-packet",c);
  m.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");m.setTargetTriple("x86_64-unknown-linux-gnu");
  m.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  auto *word=Type::getInt64Ty(c);auto *ptr=PointerType::getUnqual(c);
  auto *physical=FunctionType::get(word,{ptr,word,word,word,word},false);
  auto *source=Function::Create(physical,GlobalValue::InternalLinkage,"operation",m);
  source->setCallingConv(CallingConv::Fast);source->addFnAttr(Attribute::NoInline);
  auto *a=new GlobalVariable(m,word,false,GlobalValue::AvailableExternallyLinkage,ConstantInt::get(word,0),"fixed_a");a->setDSOLocal(true);
  auto *z=new GlobalVariable(m,word,false,GlobalValue::AvailableExternallyLinkage,ConstantInt::get(word,0),"fixed_b");z->setDSOLocal(true);
  DIBuilder d(m);auto *file=d.createFile("composition.c",".");
  auto *unit=d.createCompileUnit(dwarf::DW_LANG_C11,file,"control",true,"",0);
  auto *u64=d.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);auto *pointer=d.createPointerType(u64,64);
  SmallVector<Metadata *,18> logical{u64};SmallVector<Type *,17> full;
  for(unsigned i=0;i<count;++i){logical.push_back(i<3?static_cast<Metadata *>(pointer):u64);full.push_back(i<3?static_cast<Type *>(ptr):word);}
  auto *sig=d.createSubroutineType(d.getOrCreateTypeArray(logical));
  auto *scope=d.createFunction(unit,"operation","operation",file,1,sig,1,DINode::FlagZero,DISubprogram::SPFlagDefinition|DISubprogram::SPFlagLocalToUnit);
  source->setSubprogram(scope);auto *entry=BasicBlock::Create(c,"entry",source);IRBuilder<> b(entry);
  auto *loc=DILocation::get(c,1,0,scope);b.SetCurrentDebugLocation(loc);
  SmallVector<Value *,17> values;SmallVector<Metadata *,17> vars;
  for(unsigned i=0;i<count;++i) {
   Value *value=i==0?source->getArg(0):i==1?static_cast<Value *>(a):i==2?static_cast<Value *>(z):i<7?static_cast<Value *>(source->getArg(i-2)):ConstantInt::get(word,i*17);
   if(mode=="poison"&&i==1)value=PoisonValue::get(ptr);
   values.push_back(value);auto *var=d.createParameterVariable(scope,"p"+std::to_string(i),i+1,file,1,i<3?static_cast<DIType *>(pointer):u64,false);vars.push_back(var);
   auto *dbg=cast<DbgValueInst>(d.insertDbgValueIntrinsic(value,var,d.createExpression(),loc,entry));
   if(mode=="killed"&&i==1)dbg->setRawLocation(MDNode::get(c,{}));
  }
  scope->replaceRetainedNodes(d.getOrCreateArray(vars));
  auto *oracle=Function::Create(FunctionType::get(word,full,false),GlobalValue::ExternalLinkage,"oracle_full",m);
  b.CreateRet(b.CreateCall(oracle,values));
  auto *caller=Function::Create(physical,GlobalValue::ExternalLinkage,"lowered",m);IRBuilder<> call(BasicBlock::Create(c,"entry",caller));
  SmallVector<Value *,5> args;for(auto &arg:caller->args())args.push_back(&arg);
  auto *site=call.CreateCall(source,args);site->setCallingConv(CallingConv::Fast);call.CreateRet(site);d.finalize();
  auto save=[&](StringRef suffix){std::error_code error;raw_fd_ostream out(std::string(argv[1])+"/"+mode.str()+suffix.str(),error);if(error)return false;WriteBitcodeToFile(m,out);return true;};
  if(mode=="seven") {source->setName("short_operation");caller->setName("before_lowered");if(!save("-before.bc"))return 2;source->setName("operation");caller->setName("lowered");}
  btf *image=btf__new_empty();int w=btf__add_int(image,"unsigned long",8,0),p=btf__add_ptr(image,w),u32=btf__add_int(image,"unsigned int",4,0);
  int proto=btf__add_func_proto(image,w);
  for(unsigned i=0;i<count;++i)btf__add_func_param(image,("p"+std::to_string(i)).c_str(),mode=="wrong_original"&&i==4?u32:i<3?p:w);
  int original=btf__add_func(image,mode=="missing_original"?"other":"operation",BTF_FUNC_GLOBAL,proto);
  if(mode=="tail_contract")btf__add_decl_tag(image,"arg:max:65535",original,5);
  int packet=btf__add_struct(image,"native_tail",(count-4)*8);
  for(unsigned i=0;i<count-4;++i)btf__add_field(image,mode=="wrong_packet"&&i==0?"wrong":("slot"+std::to_string(i)).c_str(),w,i*64,0);
  int pp=btf__add_ptr(image,packet);int packed=btf__add_func_proto(image,w);
  for(unsigned i=0;i<4;++i)btf__add_func_param(image,("p"+std::to_string(i)).c_str(),i<3?p:w);
  btf__add_func_param(image,"tail",pp);btf__add_func(image,mode=="missing_wrapper"?"other_packet":"__ebpfos_native_packet_operation",BTF_FUNC_GLOBAL,packed);
  unsigned bytes;auto *data=btf__raw_data(image,&bytes);std::string path=std::string(argv[1])+"/"+mode.str()+".btf";
  std::ofstream stream(path,std::ios::binary);stream.write(static_cast<const char *>(data),bytes);stream.close();btf__free(image);
  ebpfos::ImageTypes types(path.c_str(),m.getDataLayout());ebpfos::native_set::List list;list.sources["operation"]=mode=="direct"?"operation":"__ebpfos_native_packet_operation";
  auto match=[](ebpfos::ImageTypes &t,Type *value,unsigned id){auto *type=t.image.type(t.image.strip(id));return type&&((value->isPointerTy()&&btf_is_ptr(type))||(value->isIntegerTy()&&btf_is_int(type)&&value->getIntegerBitWidth()==type->size*8));};
  bool captured=bool(ebpfos::sourceNativeConstantFormals(*source));
  unsigned restored=ebpfos::native_set::bindConstantFormalCalls(m,list,types,match);
  unsigned bound=ebpfos::native_set::bindScalarPacketCalls(m,list,types,[&](ebpfos::ImageTypes &t,Function &f,const btf_type *proto){
   if(f.arg_size()!=btf_vlen(proto)||!match(t,f.getReturnType(),proto->type))return false;
   for(auto &arg:f.args())if(!match(t,arg.getType(),btf_params(proto)[arg.getArgNo()].type))return false;return true;
  });
  bool eligible=mode!="seventeen"&&mode!="poison"&&mode!="killed";
  bool restore=eligible&&mode!="missing_original"&&mode!="wrong_original"&&mode!="direct";
  bool packedOK=mode=="seven"||mode=="sixteen";
  if(captured!=eligible||restored!=unsigned(restore)||bound!=unsigned(packedOK)||verifyModule(m,&errs())) {
   errs()<<mode<<" captured="<<captured<<" restored="<<restored<<" packed="<<bound<<'\n';return 1;
  }
  if(!save("-checked.bc"))return 2;
  if(packedOK) {
   auto *result=m.getFunction("operation");if(!result||!result->isDeclaration()||result->arg_size()!=5)return 1;
   result->setName("__ebpfos_native_packet_operation");caller->setName("after_lowered");
   if(!save("-after.bc"))return 2;
  }
  outs()<<mode<<",captured="<<captured<<",restored="<<restored<<",packed="<<bound<<'\n';
 }
}
