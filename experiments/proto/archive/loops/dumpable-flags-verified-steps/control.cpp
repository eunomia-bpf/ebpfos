// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <vector>
#include <fstream>
#include <string>
#include <cstdarg>
#include "fixture.h"
extern "C" void dumpable_native(void *,int);
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
int main(int argc,char **argv) {
 if(argc<2)return 2;libbpf_set_print(diagnostic);
 if(!strcmp(argv[1],"native")) {
  if(argc!=3)return 2;unsigned offset=std::strtoul(argv[2],nullptr,10);if(offset%8 || offset+8>sizeof(Store::input))return 2;
  static Store s;unsigned errors=0,id=0;
  puts("id,flags_offset,initial,value,expected,actual,input_errors,errors");
  for(U64 initial:{0ULL,1ULL,2ULL,3ULL,4ULL,~0ULL,0x8000000000000000ULL,0x8000000000000003ULL,0x123456789abcdef0ULL,0x5555555555555555ULL,0xaaaaaaaaaaaaaaaaULL,0x0012345600000003ULL}) {
   for(int value:{0,1,2,3,-1}) {
   for(unsigned i=0;i<INPUT_WORDS;i++)s.input[i]=0x5353535300000000ULL|i;s.input[offset/8]=initial;
   std::vector<U64> expected(s.input,s.input+INPUT_WORDS);if(value>=0 && value<=2)expected[offset/8]=(initial&~3ULL)|value;
   dumpable_native(s.input,value);unsigned bad=memcmp(expected.data(),s.input,sizeof(s.input))!=0;errors+=bad;
   printf("%u,%u,%llu,%d,%llu,%llu,%u,%u\n",id++,offset,initial,value,expected[offset/8],s.input[offset/8],bad,bad);
   }
  }
  return errors?3:0;
 }
 if(strcmp(argv[1],"compiled"))return 2;
 std::vector<char> log(1<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=4;
 auto *o=bpf_object__open_file("/0.o",&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;
 std::ofstream("/output/verifier.log")<<log.data();std::ofstream("/output/admission.csv")<<"rc,errno,executed\n"<<rc<<','<<saved<<",0\n";bpf_object__close(o);
 // A load control only; do not execute this uncut retry, even if it admits.
 return 0;
}
