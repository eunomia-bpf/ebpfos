// SPDX-License-Identifier: GPL-2.0-only
// One packet-binding family: registration markers carry no argument contract.
#include "scalar_packet_calls.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 unsigned controls=0;
 for(StringRef mode:{"plain","original_marker","both_markers","wrapper_marker","repeat",
     "parameter_marker","flagged_marker","parameter_contract","tail_contract","unknown_function_tag",
     "bad_slot_name","pointer_tail","short_packet","wrong_argument","wrong_pointee","wrong_order","missing_wrapper"}) {
  LLVMContext context;Module module("packet-markers",context);
  module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");module.setTargetTriple("x86_64-unknown-linux-gnu");
  auto *word=Type::getInt64Ty(context);auto *pointer=PointerType::getUnqual(context);
  SmallVector<Type *,6> parameters{pointer,word,word,word,pointer,word};
  if(mode=="wrong_argument")parameters[1]=Type::getInt32Ty(context);
  auto *original=Function::Create(FunctionType::get(word,parameters,false),GlobalValue::ExternalLinkage,"operation",module);
  auto *caller=Function::Create(original->getFunctionType(),GlobalValue::ExternalLinkage,"lowered",module);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",caller));SmallVector<Value *,6> args;
  for(auto &arg:caller->args())args.push_back(&arg);
  auto *site=builder.CreateCall(original,args);builder.CreateRet(site);
  btf *image=btf__new_empty();int nativeWord=btf__add_int(image,"unsigned long",8,0),nativePointer=btf__add_ptr(image,nativeWord);
  int otherWord=btf__add_int(image,"unsigned int",4,0),otherPointer=btf__add_ptr(image,otherWord);
  int packet=btf__add_struct(image,"__ebpfos_native_scalar_tail_2",mode=="short_packet"?8:16);
  btf__add_field(image,mode=="bad_slot_name"?"other":"slot0",mode=="pointer_tail"?nativePointer:nativeWord,0,0);
  btf__add_field(image,"slot1",nativeWord,64,0);int packetPointer=btf__add_ptr(image,packet);
  int prototype=btf__add_func_proto(image,nativeWord);
  for(unsigned i=0;i<6;i++)btf__add_func_param(image,("p"+std::to_string(i)).c_str(),i==0||i==4?nativePointer:nativeWord);
  int native=btf__add_func(image,"operation",BTF_FUNC_GLOBAL,prototype);
  if(mode!="plain" && mode!="wrapper_marker") {
   int marker=btf__add_decl_tag(image,"bpf_kfunc",native,-1);
   if(mode=="flagged_marker")const_cast<btf_type *>(btf__type_by_id(image,marker))->info|=1U<<31;
  }
  if(mode=="parameter_marker")btf__add_decl_tag(image,"bpf_kfunc",native,0);
  if(mode=="parameter_contract")btf__add_decl_tag(image,"arg:trusted",native,0);
  if(mode=="tail_contract")btf__add_decl_tag(image,"arg:max:65535",native,3);
  if(mode=="unknown_function_tag")btf__add_decl_tag(image,"unknown-contract",native,-1);
  int entryPrototype=btf__add_func_proto(image,nativeWord);unsigned order[]={0,4,1,2};
  for(unsigned i:order)btf__add_func_param(image,mode=="wrong_order"?"other":("p"+std::to_string(i)).c_str(),
      mode=="wrong_pointee"&&i==0?otherPointer:i==0||i==4?nativePointer:nativeWord);
  btf__add_func_param(image,"tail",packetPointer);
  int entry=btf__add_func(image,mode=="missing_wrapper"?"other":"__ebpfos_native_packet_operation",BTF_FUNC_GLOBAL,entryPrototype);
  if(mode=="both_markers"||mode=="wrapper_marker"||mode=="repeat")btf__add_decl_tag(image,"bpf_kfunc",entry,-1);
  unsigned bytes;auto *data=btf__raw_data(image,&bytes);std::string path=std::string(argv[1])+"/"+mode.str()+".btf";
  std::ofstream stream(path,std::ios::binary);stream.write(static_cast<const char *>(data),bytes);stream.close();btf__free(image);
  ebpfos::ImageTypes types(path.c_str(),module.getDataLayout());ebpfos::native_set::List list;
  list.sources["operation"]="__ebpfos_native_packet_operation";
  auto match=[](ebpfos::ImageTypes &types,Function &function,const btf_type *prototype) {
   auto physical=[&](Type *value,unsigned id){auto *native=types.image.type(types.image.strip(id));return native &&
       ((value->isPointerTy()&&btf_is_ptr(native))||(value->isIntegerTy(64)&&btf_is_int(native)&&native->size==8));};
   if(btf_vlen(prototype)!=function.arg_size()||!physical(function.getReturnType(),prototype->type))return false;
   for(auto &arg:function.args())if(!physical(arg.getType(),btf_params(prototype)[arg.getArgNo()].type))return false;
   return true;
  };
  unsigned count=ebpfos::native_set::bindScalarPacketCalls(module,list,types,match);
  bool expected=mode=="plain"||mode=="original_marker"||mode=="both_markers"||mode=="wrapper_marker"||mode=="repeat";
  if(count!=unsigned(expected)||verifyModule(module,&errs())){errs()<<"failed "<<mode<<" count="<<count<<'\n';return 1;}
  if(mode=="repeat"&&ebpfos::native_set::bindScalarPacketCalls(module,list,types,match))return 1;
  if(mode=="both_markers") {
   auto *replacement=module.getFunction("operation");if(!replacement||replacement->arg_size()!=5)return 1;
   for(auto &block:*caller)for(auto &instruction:block)if(auto *call=dyn_cast<CallInst>(&instruction);call&&call->getCalledFunction()==replacement)
    if(call->getArgOperand(0)!=caller->getArg(0)||call->getArgOperand(1)!=caller->getArg(4))return 1;
   replacement->setName("__ebpfos_native_packet_operation");std::error_code error;raw_fd_ostream output(std::string(argv[1])+"/lowered.bc",error);if(error)return 1;WriteBitcodeToFile(module,output);
  }
  outs()<<mode<<','<<(expected?"bound":"refused")<<'\n';++controls;
 }
 errs()<<controls<<" controls passed\n";
}
