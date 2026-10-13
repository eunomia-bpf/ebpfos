// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#include <algorithm>
#include "fixture.h"
struct Info {const char *name;U32 parse,runtime;unsigned short flags;unsigned char object,cls,type;};
static_assert(sizeof(Info)==24);
extern "C" {alignas(8) unsigned char acpi_input[INPUT_BYTES];void *acpi_argument_native(void *,U32);extern const Info acpi_gbl_aml_op_info[131];extern const unsigned char acpi_gbl_short_op_index[256],acpi_gbl_long_op_index[137];}
static void put(unsigned off,U64 value,unsigned width=8){memcpy(acpi_input+off,&value,width);}
int main(int argc,char **argv){
 if(argc!=2)return 2;
 if(!strcmp(argv[1],"compiled")){
  std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=6;auto *o=bpf_object__open_file("/0.o",&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);std::ofstream("/output/verifier.log")<<log.data();std::ofstream("/output/admission.csv")<<"rc,executed\n"<<rc<<",0\n";bpf_object__close(o);return rc<0?0:4;
 }
 if(strcmp(argv[1],"native"))return 2;unsigned id=0,errors=0;
 puts("id,opcode,row,class,flags,nodes,index,stack_mode,nesting,initial_deepest,result,expected,final_lowest,final_deepest,input_errors,errors");
 std::vector<unsigned> ops;for(unsigned i=0;i<256;i++)ops.push_back(i);for(unsigned i=0;i<137;i++)ops.push_back(0x5b00+i);for(unsigned i:{0x5b89u,0x5bffu,0x100u,0x5affu,0xffffu})ops.push_back(i);
 for(unsigned opcode:ops)for(unsigned length:{0u,1u,7u})for(U32 index:{0u,1u,7u,0xffffffffu}) {
  memset(acpi_input,0xa5,sizeof(acpi_input));unsigned row=107;if(opcode<=255)row=acpi_gbl_short_op_index[opcode];else if((opcode>>8)==0x5b && (opcode&255)<137)row=acpi_gbl_long_op_index[opcode&255];const auto &info=acpi_gbl_aml_op_info[row];
  unsigned mode=id&1;U32 nesting=id%3?0xffffffffu:0,deepest=id%5?17u:0xffffffffu;put(0,mode?~0ULL:0);put(8,nesting,4);put(12,deepest,4);
  auto address=[](unsigned n){return (U64)acpi_input+NODE_OFFSET+n*NODE_BYTES;};put(NODE_OFFSET+10,opcode,2);put(NODE_OFFSET+40,length?address(1):0);put(NODE_OFFSET+48,id&255,1);
  for(unsigned n=1;n<=length;n++)put(NODE_OFFSET+n*NODE_BYTES+24,n<length?address(n+1):0);
  std::vector<unsigned char> before(acpi_input,acpi_input+INPUT_BYTES);U64 expected=info.cls!=10 && (info.flags&4096) && index<length?address(index+1):0;
  U64 result=(U64)acpi_argument_native((void *)address(0),index),low=0;U32 finalDeep=0;memcpy(&low,acpi_input,8);memcpy(&finalDeep,acpi_input+12,4);
  memcpy(before.data(),acpi_input,8);U32 modelDeep=std::max(nesting,deepest);memcpy(before.data()+12,&modelDeep,4);
  unsigned inputErrors=memcmp(before.data(),acpi_input,INPUT_BYTES)!=0;bool bad=result!=expected || finalDeep!=modelDeep || inputErrors || (mode?low==0 || low==~0ULL:low!=0);errors+=bad;
  printf("%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%llu,%llu,%u,%u,%u\n",id++,opcode,row,info.cls,info.flags,length,index,mode,nesting,deepest,result?result-(U64)acpi_input+ADDRESS_BASE:0,expected?expected-(U64)acpi_input+ADDRESS_BASE:0,low,finalDeep,inputErrors,bad);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<id<<','<<errors<<'\n';return errors?3:0;
}
