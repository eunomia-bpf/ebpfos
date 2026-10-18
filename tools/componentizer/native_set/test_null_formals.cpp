// SPDX-License-Identifier: GPL-2.0-only
// One NULL-formal/scalar-tail boundary family, including complete refusals.
#include "null_formal_calls.h"
#include "constant_formal_calls.h"
#include "scalar_packet_calls.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 for(StringRef mode:{"plain","null_transport","wrong_transport","unknown_transport","retained_bound","pointer_bound","unknown_retained","retained_prototype","compose","compose_flags","compose_contract","repeat","partial","shortened","collision","direct","nonnull_value","poison","undef",
     "missing_original","missing_projection","wrong_result","wrong_pointee","wrong_name",
     "contract","projected_contract","nonnull_attr","nonnull_call_attr","address","musttail","bundle","bad_mask"}) {
  LLVMContext c;Module m("null-formals",c);m.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");m.setTargetTriple("x86_64-unknown-linux-gnu");
  auto *word=Type::getInt64Ty(c);auto *ptr=PointerType::getUnqual(c);
  SmallVector<Type *,8> args{ptr,word,word,ptr,word,ptr,ptr,ptr};
  auto *source=Function::Create(FunctionType::get(word,mode=="shortened"?ArrayRef<Type *>(args).drop_back():ArrayRef<Type *>(args),false),GlobalValue::ExternalLinkage,"operation",m);
  if(mode=="shortened") {
   m.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);DIBuilder d(m);
   auto *file=d.createFile("null-formals.c",".");d.createCompileUnit(dwarf::DW_LANG_C11,file,"control",true,"",0);
   auto *u64=d.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);auto *pointer=d.createPointerType(u64,64);
   SmallVector<Metadata *,9> logical{u64};SmallVector<Metadata *,8> bindings;
   auto number=[&](unsigned n){return ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(c),n));};
   for(unsigned i=0;i<8;++i) {
    logical.push_back(args[i]->isPointerTy()?static_cast<Metadata *>(pointer):u64);
    bindings.push_back(i<7?MDNode::get(c,{number(0),number(i)}):MDNode::get(c,{number(1),ValueAsMetadata::get(ConstantPointerNull::get(ptr))}));
   }
   source->setMetadata(ebpfos::nativeConstantFormals,MDNode::get(c,{d.createSubroutineType(d.getOrCreateTypeArray(logical)),MDNode::get(c,bindings)}));d.finalize();
  }
  if(mode=="null_transport") {
   source->addParamAttr(7,Attribute::get(c,"ebpfos.address.value","read"));
   source->addParamAttr(7,Attribute::get(c,"ebpfos.read.graph","read"));
  }
  if(mode=="wrong_transport")source->addParamAttr(7,Attribute::get(c,"ebpfos.read.graph","write"));
  if(mode=="unknown_transport")source->addParamAttr(7,Attribute::get(c,"custom-contract","read"));
  if(mode=="retained_bound") {
   source->addParamAttr(4,Attribute::get(c,"ebpfos.source.unsigned_max","64:1"));
   source->addParamAttr(1,Attribute::get(c,"ebpfos.source.unsigned_max","64:7"));
  }
  if(mode=="pointer_bound")source->addParamAttr(7,Attribute::get(c,"ebpfos.source.unsigned_max","64:1"));
  if(mode=="unknown_retained")source->addParamAttr(4,Attribute::get(c,"custom-contract","4:7"));
  if(mode=="nonnull_attr")source->addParamAttr(7,Attribute::NonNull);
  auto *caller=Function::Create(FunctionType::get(word,ArrayRef<Type *>(args).drop_back(),false),GlobalValue::ExternalLinkage,"before_lowered",m);
  IRBuilder<> b(BasicBlock::Create(c,"entry",caller));SmallVector<Value *,8> values;
  for(auto &arg:caller->args())values.push_back(&arg);
  if(mode!="shortened")values.push_back(mode=="nonnull_value"?static_cast<Value *>(caller->getArg(0)):mode=="poison"?static_cast<Value *>(PoisonValue::get(ptr)):mode=="undef"?static_cast<Value *>(UndefValue::get(ptr)):ConstantPointerNull::get(ptr));
  SmallVector<OperandBundleDef,1> bundles;if(mode=="bundle")bundles.emplace_back("deopt",ArrayRef<Value *>({caller->getArg(1)}));
  auto *site=b.CreateCall(source,values,bundles);b.CreateRet(site);
  if(mode=="nonnull_call_attr")site->addParamAttr(7,Attribute::NonNull);
  if(mode=="retained_bound")site->addParamAttr(4,Attribute::get(c,"ebpfos.source.unsigned_max","64:1"));
  if(mode=="musttail")site->setTailCallKind(CallInst::TCK_MustTail);
  if(mode=="address")new GlobalVariable(m,ptr,false,GlobalValue::ExternalLinkage,source,"stored");
  Function *collision=nullptr;
  if(mode=="collision") {
   collision=Function::Create(caller->getFunctionType(),GlobalValue::ExternalLinkage,"__ebpfos_native_packet___ebpfos_native_null_128_operation.source-null-formals",m);
   IRBuilder<> body(BasicBlock::Create(c,"entry",collision));body.CreateRet(collision->getArg(1));
  }
  CallInst *unchanged=nullptr;
  if(mode=="partial") {
   auto *other=Function::Create(caller->getFunctionType(),GlobalValue::ExternalLinkage,"nonnull_caller",m);
   IRBuilder<> second(BasicBlock::Create(c,"entry",other));SmallVector<Value *,8> operands;
   for(auto &arg:other->args())operands.push_back(&arg);operands.push_back(other->getArg(0));
   unchanged=second.CreateCall(source,operands);second.CreateRet(unchanged);
  }
  auto save=[&](StringRef suffix){std::error_code ec;raw_fd_ostream out(std::string(argv[1])+"/"+mode.str()+suffix.str(),ec);if(ec)return false;WriteBitcodeToFile(m,out);return true;};
  if(mode=="plain"&&!save("-before.bc"))return 2;
  btf *image=btf__new_empty();int w=btf__add_int(image,"unsigned long",8,0),p=btf__add_ptr(image,w),small=btf__add_int(image,"unsigned int",4,0),other=btf__add_ptr(image,small);
  auto proto=[&](bool projection) {
   int id=btf__add_func_proto(image,projection&&mode=="wrong_result"?small:w);
   for(unsigned i=0;i<(projection?7:8);++i)btf__add_func_param(image,projection&&i==0&&mode=="wrong_name"?"other":("p"+std::to_string(i)).c_str(),args[i]->isPointerTy()?(projection&&i==0&&mode=="wrong_pointee"?other:p):w);
   return id;
  };
  int originalProto=proto(false),original=btf__add_func(image,mode=="missing_original"?"other_original":"operation",BTF_FUNC_GLOBAL,originalProto);
  if(mode=="contract")btf__add_decl_tag(image,"arg:nullable",original,7);
  int projectedProto=proto(true),projected=btf__add_func(image,mode=="missing_projection"?"other_projection":"__ebpfos_native_null_128_operation",BTF_FUNC_GLOBAL,projectedProto);
  if(mode=="projected_contract")btf__add_decl_tag(image,"arg:trusted",projected,0);
  int record=btf__add_struct(image,"__ebpfos_native_scalar_tail_3",24);for(unsigned i=0;i<3;++i)btf__add_field(image,("slot"+std::to_string(i)).c_str(),w,i*64,0);
  int rp=btf__add_ptr(image,record),packed=btf__add_func_proto(image,w);for(unsigned i:{0,3,5,6})btf__add_func_param(image,("p"+std::to_string(i)).c_str(),p);btf__add_func_param(image,"tail",rp);
  btf__add_func(image,"__ebpfos_native_packet___ebpfos_native_null_128_operation",BTF_FUNC_GLOBAL,packed);
  unsigned bytes;const void *data=btf__raw_data(image,&bytes);std::string path=std::string(argv[1])+"/"+mode.str()+".btf";std::ofstream out(path,std::ios::binary);out.write(static_cast<const char *>(data),bytes);out.close();btf__free(image);
  ebpfos::ImageTypes types(path.c_str(),m.getDataLayout());ebpfos::native_set::List list;
  list.sources["operation"]=mode=="direct"?"operation":mode=="bad_mask"?"__ebpfos_native_packet___ebpfos_native_null_256_operation":"__ebpfos_native_packet___ebpfos_native_null_128_operation";
  if(mode=="retained_prototype")list.entries["__ebpfos_native_packet___ebpfos_native_null_128_operation"]={"NATIVE_FUNCTION",{"operation","projection","KF_DESTRUCTIVE"}};
  if(mode.starts_with("compose")) {
    list.sources.clear();list.sources["operation"]="operation";
    list.sources["__ebpfos_native_packet___ebpfos_native_null_128_operation.source-null-formals"]="__ebpfos_native_packet___ebpfos_native_null_128_operation";
    list.entries["operation"]={"NATIVE_FUNCTION",{"operation","operation","KF_DESTRUCTIVE"}};
    list.entries["__ebpfos_native_packet___ebpfos_native_null_128_operation"]={"NATIVE_FUNCTION",{"projection","projection",mode=="compose_flags"?"0":"KF_DESTRUCTIVE"}};
    if(mode=="compose_contract")list.contracts.push_back({"NATIVE_ARG",{"operation","0","arg:trusted"}});
  }
  auto match=[](ebpfos::ImageTypes &t,Function &f,const btf_type *proto) {
   auto physical=[&](Type *a,unsigned id){auto *v=t.image.type(t.image.strip(id));return v&&((a->isPointerTy()&&btf_is_ptr(v))||(a->isIntegerTy(64)&&btf_is_int(v)&&v->size==8));};
   if(btf_vlen(proto)!=f.arg_size()||!physical(f.getReturnType(),proto->type))return false;for(auto &arg:f.args())if(!physical(arg.getType(),btf_params(proto)[arg.getArgNo()].type))return false;return true;
  };
  unsigned restored=ebpfos::native_set::bindConstantFormalCalls(m,list,types,[](ebpfos::ImageTypes &types,Type *value,unsigned id){auto *t=types.image.type(types.image.strip(id));return t&&((value->isPointerTy()&&btf_is_ptr(t))||(value->isIntegerTy(64)&&btf_is_int(t)&&t->size==8));});
  if(restored!=unsigned(mode=="shortened"))return 1;
  unsigned reduced=ebpfos::native_set::bindNullFormalCalls(m,list,types,match);
  if(mode=="retained_bound") {
   auto *entry=m.getFunction("__ebpfos_native_packet___ebpfos_native_null_128_operation.source-null-formals");
   if(!entry || entry->getAttributes().getParamAttr(4,"ebpfos.source.unsigned_max").getValueAsString()!="64:1" ||
       entry->getAttributes().getParamAttr(1,"ebpfos.source.unsigned_max").getValueAsString()!="64:7")return 1;
   auto *call=dyn_cast<CallInst>(cast<ReturnInst>(caller->getEntryBlock().getTerminator())->getReturnValue());
   if(!call || call->getAttributes().getParamAttr(4,"ebpfos.source.unsigned_max").getValueAsString()!="64:1")return 1;
  }
  unsigned bound=ebpfos::native_set::bindScalarPacketCalls(m,list,types,match);
  bool ok=mode=="retained_bound"||mode=="null_transport"||mode=="retained_prototype"||mode=="compose"||mode=="plain"||mode=="repeat"||mode=="partial"||mode=="shortened"||mode=="address";
  if(reduced!=unsigned(ok)||bound!=unsigned(ok)){errs()<<mode<<" reduced="<<reduced<<" packed="<<bound<<'\n';return 1;}
  // musttail deliberately has an invalid source signature; refusals retain it.
  if(mode!="musttail"&&verifyModule(m,&errs()))return 1;
  if(collision && (collision->isDeclaration() || cast<ReturnInst>(collision->getEntryBlock().getTerminator())->getReturnValue()!=collision->getArg(1)))return 1;
  if(mode=="address" && (m.getGlobalVariable("stored")->getInitializer()!=source || source->getName()!="operation" || source->arg_size()!=8))return 1;
  if(unchanged && (unchanged->getCalledFunction()!=source || source->getName()!="operation" ||
      unchanged->getArgOperand(7)!=unchanged->getFunction()->getArg(0)))return 1;
  if(mode=="repeat"&&ebpfos::native_set::bindNullFormalCalls(m,list,types,match))return 1;
  if(mode=="plain" || mode=="compose") {
   auto *entry=m.getFunction("__ebpfos_native_packet___ebpfos_native_null_128_operation.source-null-formals");if(!entry||!entry->isDeclaration()||entry->arg_size()!=5)return 1;
   entry->setName("__ebpfos_native_packet___ebpfos_native_null_128_operation");caller->setName("after_lowered");if(!save("-after.bc"))return 2;
  }
  outs()<<mode<<",pass\n";
 }
}
