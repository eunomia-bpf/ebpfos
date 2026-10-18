// SPDX-License-Identifier: GPL-2.0-only
// Host checks only: sibling annotations supply no runtime pointer authority.
#include "forwarded_trusted_arguments.h"
#include <cassert>
#include <cstdio>
using namespace ebpfos;
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  auto *btf=btf__new_empty();assert(btf);
  unsigned word=btf__add_int(btf,"long int",8,BTF_INT_SIGNED);
  unsigned object=btf__add_struct(btf,"object",8);
  assert(btf__add_field(btf,"value",word,0,0)==0);
  unsigned pointer=btf__add_ptr(btf,object);
  unsigned proto=btf__add_func_proto(btf,word);
  assert(btf__add_func_param(btf,"object",pointer)==0);
  assert(btf__add_func_param(btf,"count",word)==0);
  unsigned function=btf__add_func(btf,"native",BTF_FUNC_GLOBAL,proto);
  unsigned size=0;const void *data=btf__raw_data(btf,&size);assert(data);
  FILE *file=fopen(argv[1],"wb");assert(file);
  assert(fwrite(data,1,size,file)==size && fclose(file)==0);btf__free(btf);
  llvm::DataLayout layout("e-p:64:64");ImageTypes types(argv[1],layout);
  unsigned checks=0;
  auto check=[&](unsigned argument,bool expected) {
    assert(native_set::nativeParameterHasContracts(types,function,proto,argument)==expected);
    ++checks;
  };
  check(0,false);check(1,false);check(2,true);
  for(unsigned target:{function,proto}) {
    auto &tags=types.image.storageDeclTags[target];
    tags.insert({false,1,"arg:max:7"});check(0,false);check(1,true);
    tags.insert({false,0,"arg:untrusted"});check(0,true);tags.clear();
    tags.insert({false,-1,"bpf_kfunc"});check(0,false);
    tags.insert({false,-1,"context_acquire:lock"});check(0,false);
    tags.insert({false,-1,"context_release:lock"});check(0,false);
    tags.insert({false,-1,"context_try_acquire:1:lock"});check(0,false);
    tags.insert({false,-1,"unknown_protocol"});check(0,true);tags.clear();
    tags.insert({false,2,"arg:max:7"});check(0,true);tags.clear();
    tags.insert({false,-2,"arg:max:7"});check(0,true);tags.clear();
    tags.insert({true,1,"arg:max:7"});check(0,true);tags.clear();
  }
  assert(native_set::nativeParameterHasContracts(types,proto,proto,0));++checks;
  assert(native_set::nativeParameterHasContracts(types,function,word,0));++checks;
  llvm::outs()<<"NATIVE_PARAMETER_CONTRACT_CONTROLS "<<checks<<'\n';
}
