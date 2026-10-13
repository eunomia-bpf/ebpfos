// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <algorithm>
#include "../../experiments/proto/acpi-argument-local-prefix-boundary/fixture.h"
#ifndef NATIVE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <fstream>
#endif
struct Info {const char *name;U32 parse,runtime;unsigned short flags;unsigned char object,cls,type;};
static_assert(sizeof(Info)==24);
extern "C" {
  alignas(8) unsigned char acpi_input[INPUT_BYTES];
  void *acpi_argument_native(void *,U32);
  extern const Info acpi_gbl_aml_op_info[131];
  extern const unsigned char acpi_gbl_short_op_index[256],acpi_gbl_long_op_index[137];
}
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  unsigned id=0,pending=0,entries=0;
#ifndef NATIVE
  std::vector<char> log(8<<20);bpf_object_open_opts options={};options.sz=sizeof(options);
  options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=2;
  auto *object=bpf_object__open_file(argv[1],&options);int error=libbpf_get_error(object);
  if(!error)error=bpf_object__load(object);std::ofstream("/output/verifier.log")<<log.data();
  if(error){printf("LOAD_FAILED %d\n",error);return 3;}
  int fd=bpf_program__fd(bpf_object__next_program(object,nullptr)),mapfd=-1;unsigned bytes=0;
  bpf_map *map;bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")){mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);}
  const btf *types=bpf_object__btf(object);int variable=btf__find_by_name_kind(types,"storage",BTF_KIND_VAR);
  int section=btf__find_by_name_kind(types,".bss",BTF_KIND_DATASEC),offset=-1;
  if(variable>=0 && section>=0){auto *type=btf__type_by_id(types,section);auto *items=btf_var_secinfos(type);
    for(unsigned i=0;i<btf_vlen(type);++i)if(items[i].type==unsigned(variable))offset=items[i].offset;}
  if(mapfd<0 || offset<0 || unsigned(offset+sizeof(Store))>bytes)return 4;
  std::vector<unsigned char> image(bytes);unsigned key=0;
  auto run=[&](){
    if(bpf_map_update_elem(mapfd,&key,image.data(),BPF_ANY))return 3u;
    unsigned char context[64]={};bpf_test_run_opts test={};test.sz=sizeof(test);test.ctx_in=context;test.ctx_size_in=sizeof(context);
    int rc=bpf_prog_test_run_opts(fd,&test);if(rc || bpf_map_lookup_elem(mapfd,&key,image.data()))return 3u;
    ++entries;return test.retval;
  };
#else
  (void)argv;
#endif
  std::vector<unsigned> opcodes;for(unsigned i=0;i<256;i++)opcodes.push_back(i);
  for(unsigned i=0;i<137;i++)opcodes.push_back(0x5b00+i);
  for(unsigned i:{0x5b89u,0x5bffu,0x100u,0x5affu,0xffffu})opcodes.push_back(i);
  for(unsigned opcode:opcodes)for(unsigned length:{0u,1u,7u,31u,65u})for(U32 index:{0u,1u,7u,0xffffffffu}) {
    Store input={};memset(input.input,0xa5,INPUT_BYTES);
    memcpy(input.input+SHORT_OFFSET,acpi_gbl_short_op_index,256);
    memcpy(input.input+LONG_OFFSET,acpi_gbl_long_op_index,137);
    memcpy(input.input+INFO_OFFSET,acpi_gbl_aml_op_info,sizeof(acpi_gbl_aml_op_info));
    auto put=[&](unsigned off,U64 value,unsigned width=8){memcpy(input.input+off,&value,width);};
#ifdef NATIVE
    auto address=[](unsigned n){return (U64)acpi_input+NODE_OFFSET+n*NODE_BYTES;};
#else
    auto address=[](unsigned n){return ADDRESS_BASE+NODE_OFFSET+n*NODE_BYTES;};
#endif
    unsigned row=107;if(opcode<=255)row=acpi_gbl_short_op_index[opcode];
    else if((opcode>>8)==0x5b && (opcode&255)<137)row=acpi_gbl_long_op_index[opcode&255];
    const auto &info=acpi_gbl_aml_op_info[row];unsigned mode=id&1;
    U32 nesting=id%3?0xffffffffu:0,deepest=id%5?17u:0xffffffffu;
    put(0,mode?~0ULL:0);put(8,nesting,4);put(12,deepest,4);
    put(NODE_OFFSET+10,opcode,2);put(NODE_OFFSET+40,length?address(1):0);put(NODE_OFFSET+48,id&255,1);
    for(unsigned n=1;n<=length;n++)put(NODE_OFFSET+n*NODE_BYTES+24,n<length?address(n+1):0);
    auto before=input;U64 expected=info.cls!=10 && (info.flags&4096) && index<length?address(index+1):0;
    U64 result=0,lowest=0;U32 finalDeep=0;
#ifdef NATIVE
    memcpy(acpi_input,input.input,INPUT_BYTES);result=(U64)acpi_argument_native((void *)address(0),index);
    memcpy(input.input,acpi_input,INPUT_BYTES);++entries;
#else
    input.frame[0]=address(0);input.frame[1]=index;
    input.frame[7]=0x123456789abcdef0ULL;input.frame[16]=0xfedcba9876543210ULL;
    memcpy(image.data()+offset,&input,sizeof(input));unsigned status=0,calls=0;U64 firstLowest=0;U32 firstDeep=0;
    while(!status && ++calls<1024){
      status=run();pending+=!status;
      memcpy(&input,image.data()+offset,sizeof(input));
      U64 low=0;U32 deep=0;memcpy(&low,input.input,8);memcpy(&deep,input.input+12,4);
      if(calls==1){firstLowest=low;firstDeep=deep;}
      if(low!=firstLowest || deep!=firstDeep)return 5;
    }
    if(status!=1 || input.errors || input.events>1024 || input.frame[0]!=address(0) || input.frame[1]!=index ||
        input.frame[7]!=0x123456789abcdef0ULL || input.frame[16]!=0xfedcba9876543210ULL)return 6;
    unsigned lowestReads=0,nestingReads=0,deepestReads=0;
    for(unsigned i=0;i<input.events;++i) {
      if(input.trace[i][1]&256)continue;
      lowestReads+=input.trace[i][0]==0;nestingReads+=input.trace[i][0]==8;deepestReads+=input.trace[i][0]==12;
    }
    if(lowestReads!=1 || nestingReads!=1 || deepestReads!=1)return 9;
    result=input.frame[9];auto saved=image;if(run()!=1 || image!=saved)return 7;
    U64 invalid=~0ULL;memcpy(image.data()+offset+8*8,&invalid,8);saved=image;
    if(run()!=2 || image!=saved)return 10;
#endif
    memcpy(&lowest,input.input,8);memcpy(&finalDeep,input.input+12,4);
    memcpy(before.input,input.input,8);U32 model=std::max(nesting,deepest);memcpy(before.input+12,&model,4);
    if(result!=expected || finalDeep!=model || memcmp(before.input,input.input,INPUT_BYTES) ||
        (mode?(lowest==0 || lowest==~0ULL):lowest!=0))return 8;
#ifdef NATIVE
    if(result)result=result-(U64)acpi_input+ADDRESS_BASE;
#endif
    printf("RESULT,%u,%u,%u,%u,%u,%llu,%u,%u\n",id++,opcode,length,index,mode,result,finalDeep,mode?1u:0u);
  }
  printf("COMPLETED,%u,pending,%u,entries,%u,errors,0\n",id,pending,entries);
#ifndef NATIVE
  bpf_object__close(object);
#endif
  return id!=7960;
}
