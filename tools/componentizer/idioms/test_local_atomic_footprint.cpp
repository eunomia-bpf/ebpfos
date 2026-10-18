// SPDX-License-Identifier: GPL-2.0-only
#include "atomic_memory_footprint.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Module.h"
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=2)return 2;unsigned checks=0;
 for(unsigned bits:{32u,64u})for(bool compare:{false,true})
  for(StringRef mode:{"valid","read_only","wrong_extent","wrong_payload","missing_payload","missing_memory","wrong_scalar","wrong_pointee","wrong_result","unknown_descriptor"}) {
   LLVMContext c;Module m("local-atomic-footprint",c);m.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
   btf *b=btf__new_empty();unsigned bytes=bits/8;
   int word=btf__add_int(b,"word",bytes,0),other=btf__add_int(b,"other",bits==32?8:4,0);
   int pointer=btf__add_ptr(b,mode=="wrong_pointee"?other:word);
   int proto=btf__add_func_proto(b,mode=="wrong_result"?other:word);
   btf__add_func_param(b,"ptr",pointer);btf__add_func_param(b,"delta",word);
   if(compare)btf__add_func_param(b,"expected",word);
   std::string name=mode=="unknown_descriptor"?"unrelated":"bpf_ebpfos_kop_local_"+std::string(compare?"cmpxchg":"add")+std::to_string(bits);
   unsigned id=btf__add_func(b,name.c_str(),BTF_FUNC_GLOBAL,proto);
   unsigned size;const void *data=btf__raw_data(b,&size);std::ofstream file(argv[1],std::ios::binary);file.write(static_cast<const char *>(data),size);file.close();btf__free(b);
   ebpfos::BTF image(argv[1]);auto *w=IntegerType::get(c,bits);auto *ptr=PointerType::getUnqual(c);
   auto *root=Function::Create(FunctionType::get(Type::getVoidTy(c),{},false),GlobalValue::ExternalLinkage,"root",m);
   IRBuilder<> builder(BasicBlock::Create(c,"entry",root));SmallVector<Type *,3> args{ptr,mode=="wrong_scalar"?static_cast<Type *>(IntegerType::get(c,bits==32?64:32)):w};if(compare)args.push_back(w);
   auto *signature=FunctionType::get(w,args,false);auto *assembly=InlineAsm::get(signature,"","=r,r,r"+std::string(compare?",r":""),true);
   SmallVector<Value *,3> values{ConstantPointerNull::get(ptr),ConstantInt::get(cast<IntegerType>(args[1]),1)};if(compare)values.push_back(ConstantInt::get(w,0));
   auto *call=builder.CreateCall(signature,assembly,values);ebpfos::describeKoperation(*call,id);
   auto number=[&](unsigned width,uint64_t value){return ConstantAsMetadata::get(ConstantInt::get(IntegerType::get(c,width),value));};
   if(mode!="missing_payload")call->setMetadata("ebpfos.koperation.payload",MDNode::get(c,number(64,mode=="wrong_payload"?id+1:id)));
   if(mode!="missing_memory")call->setMetadata("ebpfos.koperation.memory",MDNode::get(c,{number(32,0),number(32,mode=="wrong_extent"?bytes/2:bytes),number(1,mode!="read_only")}));
   builder.CreateRetVoid();auto effect=ebpfos::atomicMemoryFootprint(*call,image);
   if(bool(effect)!=(mode=="valid")) {errs()<<name<<' '<<mode<<" unexpected footprint\n";return 1;}
   if(effect &&(effect->address!=values[0]||effect->value!=values[1]||effect->bytes!=bytes))return 1;
   outs()<<name<<','<<mode<<",pass\n";++checks;
  }
 return checks==40?0:1;
}
