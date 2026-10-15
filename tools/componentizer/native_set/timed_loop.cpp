// SPDX-License-Identifier: GPL-2.0-only
/* Compare the complete loop result/store prefix, including a timed escape. */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <cstdio>
#include <vector>
#include "jit_readback.h"
static unsigned long oracle(unsigned long count,unsigned long state){
 for(unsigned long i=0;i<count;++i)state=(state+i)*13UL^0x123456789abcdefUL;
 return state;
}
int main(int argc,char **argv){
 if(argc!=3)return 2;
 std::vector<char> log(16<<20);
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
 bpf_object *object=bpf_object__open_file(argv[1],&options);
 if(libbpf_get_error(object))return 3;
 int rc=bpf_object__load(object);std::ofstream(std::string(argv[2])+".verifier")<<log.data();
 if(rc){fprintf(stderr,"load=%d\n",rc);return 4;}
 int fd=bpf_program__fd(bpf_object__next_program(object,nullptr));
 if(ebpfos::native_set::readbackJit(fd,argv[2]))return 5;
 bpf_prog_info info{};unsigned size=sizeof(info);
 if(bpf_obj_get_info_by_fd(fd,&info,&size))return 6;
 std::vector<char> translated(info.xlated_prog_len);
 info={};info.xlated_prog_len=translated.size();info.xlated_prog_insns=(__u64)translated.data();size=sizeof(info);
 if(bpf_obj_get_info_by_fd(fd,&info,&size))return 6;
 std::ofstream(std::string(argv[2])+".xlated",std::ios::binary).write(translated.data(),translated.size());
 std::ofstream out(std::string(argv[2])+".csv");out<<"case,count,seed,done,result,expected,retval,passed\n";
 unsigned number=0,failures=0;
 auto check=[&](unsigned long count,unsigned long seed,bool timeout){
  unsigned long ctx[38],before[38];
  for(unsigned i=0;i<38;++i)ctx[i]=before[i]=0x1234567800000000UL+i;
  ctx[0]=before[0]=count;ctx[1]=before[1]=seed;
  LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=ctx,.ctx_size_in=sizeof(ctx));
  int error=bpf_prog_test_run_opts(fd,&run);
  unsigned long expected=oracle(ctx[22],seed);
  bool passed=!error&&ctx[22]<=count&&ctx[23]==expected&&
    (timeout?(run.retval==110&&ctx[22]>65535&&ctx[22]<count):(!run.retval&&ctx[22]==count));
  for(unsigned i=0;i<38;++i)if(i!=22&&i!=23)passed&=ctx[i]==before[i];
  out<<number++<<','<<count<<','<<seed<<','<<ctx[22]<<','<<ctx[23]<<','<<expected<<','<<run.retval<<','<<passed<<'\n';
  failures+=!passed;
 };
 for(unsigned long count:{0UL,1UL,31UL,65534UL,65535UL,65536UL,65537UL,131072UL})
  for(unsigned long seed:{0UL,1UL,0xabcdefUL,~0UL})check(count,seed,false);
 check(1000000000UL,0x1234,true);
 bpf_object__close(object);printf("stock timed loop: %u complete result/store comparisons, %u failures\n",number,failures);
 return failures?7:0;
}
