// SPDX-License-Identifier: GPL-2.0-only
#include "source_abi_views.h"
#include <llvm/IR/IRBuilder.h>
#include <cassert>
#include <cstdio>
#include <unistd.h>
using namespace llvm;
using namespace ebpfos::native_set;
int main() {
  unsigned passed=0;
  for(unsigned variant=0;variant<4;++variant) for(unsigned mode=0;mode<18;++mode) {
    bool opaque=variant==1 || variant==2;
    std::string candidateName=variant>=2?"__ebpfos_native_source_abi_source":"source";
    std::string sourceName=opaque?"source.source-native-boundary":"source";
    auto *native=btf__new_empty();assert(!libbpf_get_error(native));
    int word=btf__add_int(native,"unsigned long",8,0),pointer=btf__add_ptr(native,word);
    int original=btf__add_func_proto(native,0);assert(btf__add_func_param(native,"arg",pointer)==0);
    int originalId=btf__add_func(native,candidateName.c_str(),BTF_FUNC_GLOBAL,original);
    int projection=btf__add_func_proto(native,0);assert(btf__add_func_param(native,"arg",word)==0);
    int projectedId=btf__add_func(native,"projected",BTF_FUNC_GLOBAL,projection);
    if(mode==10)assert(btf__add_decl_tag(native,"context_require:lock",originalId,-1)>0);
    if(mode==11)assert(btf__add_decl_tag(native,"arg:nonnull",projectedId,0)>0);
    assert(btf__add_decl_tag(native,"bpf_kfunc",originalId,-1)>0);
    if(mode==15)assert(btf__add_func(native,candidateName.c_str(),BTF_FUNC_GLOBAL,original)>0);
    char path[]="/tmp/source-abi-views-XXXXXX";int fd=mkstemp(path);assert(fd>=0);
    __u32 bytes=0;auto *data=btf__raw_data(native,&bytes);assert(data && write(fd,data,bytes)==bytes);
    close(fd);btf__free(native);ebpfos::BTF image(path);unlink(path);assert(image.data);
    LLVMContext context;Module module("source ABI controls",context);
    Type *input=PointerType::get(context,0);
    if(mode==1)input=Type::getInt64Ty(context);
    if(mode==2)input=Type::getInt32Ty(context);
    auto *source=Function::Create(FunctionType::get(Type::getVoidTy(context),{input},false),
                                  GlobalValue::ExternalLinkage,sourceName,module);
    if(mode==12)IRBuilder<>(BasicBlock::Create(context,"entry",source)).CreateRetVoid();
    List selected,registry;
    selected.sources[sourceName]="projected";
    selected.entries["projected"]={"NATIVE_FUNCTION",{"source","projected","KF_DESTRUCTIVE"}};
    registry.entries=selected.entries;
    registry.entries[candidateName]={"NATIVE_FUNCTION",{candidateName,candidateName,"KF_DESTRUCTIVE"}};
    if(mode==3)registry.entries.erase(candidateName);
    if(mode==4)registry.entries.erase("projected");
    if(mode==5)registry.entries[candidateName].arguments.back()="0";
    if(mode==6)registry.entries[candidateName].arguments.back()="KF_RELEASE";
    if(mode==7)selected.contracts.push_back({"NATIVE_ARG",{"projected","0","arg:trusted"}});
    if(mode==8)registry.contracts.push_back({"NATIVE_ARG",{"projected","0","arg:readonly"}});
    if(mode==9)registry.contracts.push_back({"NATIVE_ARG",{candidateName,"0","arg:nullable"}});
    if(mode==13)registry.entries[candidateName].arguments[0]="other_source";
    if(mode==14)selected.entries["projected"].macro="NATIVE_INLINE_FUNCTION";
    if(mode==16) {
      selected.entries["projected"].arguments.back()="KF_DESTRUCTIVE | KF_SLEEPABLE";
      registry.entries["projected"]=selected.entries["projected"];
      registry.entries[candidateName].arguments.back()="KF_SLEEPABLE | KF_DESTRUCTIVE";
    }
    if(mode==17)registry.entries["projected"].arguments.back()="KF_DESTRUCTIVE | KF_SLEEPABLE";
    auto match=[&](Function &function,const btf_type *prototype) {
      if(!btf_is_func_proto(prototype) || btf_vlen(prototype)!=1 || prototype->type)return false;
      auto *type=image.type(btf_params(prototype)[0].type);
      auto *actual=function.getArg(0)->getType();
      return btf_is_ptr(type)?actual->isPointerTy():btf_is_int(type)&&actual->isIntegerTy(type->size*8);
    };
    bool expected=mode==0 || mode==16;
    unsigned changed=sourceABIViews(module,selected,registry,image,match);
    assert(changed==unsigned(expected));
    assert(selected.sources.at(sourceName)==std::string(expected?candidateName:"projected"));
    assert(sourceABIViews(module,selected,registry,image,match)==0);
    ++passed;
  }
  std::printf("source ABI views: %u positive/negative and idempotence controls passed\n",passed);
}
