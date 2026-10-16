// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <fstream>
#include "arithmetic.h"
using product_words::Word;
struct Values {Word high,low,divisor,quotient,remainder,status;};
static Word seed=0x70e74eb9e818ade1ULL;
static Word randomWord(){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;}
static product_words::Pair nativeProduct(Word a,Word b) {
 Word low,high;asm("mulq %[b]":"=a"(low),"=d"(high):"a"(a),[b]"r"(b):"cc");return {high,low};
}
static int prepare(bpf_program *,bpf_prog_load_opts *options,long){options->prog_flags|=BPF_F_SLEEPABLE;return 0;}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");bpf_object *object=nullptr;int fd=-1,map=-1;
 std::vector<char> proof(16<<20);std::ofstream summary("/output/summary.csv");
 if(!native){LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.prog_prepare_load_fn=prepare);if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)<0)return 13;LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=proof.data(),.kernel_log_size=proof.size(),.kernel_log_level=4);object=bpf_object__open_file("/math.o",&opts);int rc=libbpf_get_error(object);if(!rc)rc=bpf_object__load(object);std::ofstream("/output/verifier.log")<<proof.data();if(rc)return 3;map=bpf_object__find_map_fd_by_name(object,"values");fd=bpf_program__fd(bpf_object__next_program(object,nullptr));if(map<0||fd<0)return 4;
  bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(fd,&info,&size))return 5;
  std::vector<char> jit(info.jited_prog_len),bpf(info.xlated_prog_len);info={};info.jited_prog_len=jit.size();info.xlated_prog_len=bpf.size();info.jited_prog_insns=(Word)jit.data();info.xlated_prog_insns=(Word)bpf.data();size=sizeof(info);if(bpf_obj_get_info_by_fd(fd,&info,&size))return 6;
  std::ofstream("/output/math.jit",std::ios::binary).write(jit.data(),jit.size());std::ofstream("/output/math.bpf",std::ios::binary).write(bpf.data(),bpf.size());std::ofstream admission("/output/admission.csv");admission<<"result,slots,verified,jit_bytes\n0,"<<bpf.size()/8<<','<<info.verified_insns<<','<<jit.size()<<'\n';
 }
 std::ofstream rows("/output/results.csv");rows<<"case,a,b,unused,high,low,status\n";
 const Word edge[]={1,2,3,0x7fffffffULL,0x80000000ULL,0xffffffffULL,0x100000000ULL,0x100000001ULL,0x7fffffff00000000ULL,0x7fffffffffffffffULL,0x8000000000000000ULL,0x8000000000000001ULL,0xffffffff00000001ULL,~Word(0)};
 Word checksum=0;unsigned key=0;
 for(unsigned i=0;i<65536;++i){Word a=i%3==0?edge[(i/3)%14]:randomWord(),b=i%5==0?edge[(i/5)%14]:randomWord();Values v{a,b,0,0,0,~Word(0)};
  if(native){auto result=nativeProduct(a,b);v.quotient=result.high;v.remainder=result.low;v.status=0;}
  else{if(bpf_map_update_elem(map,&key,&v,BPF_ANY))return 7;LIBBPF_OPTS(bpf_test_run_opts,test);if(bpf_prog_test_run_opts(fd,&test)||test.retval)return 8;if(bpf_map_lookup_elem(map,&key,&v))return 9;if(v.high!=a||v.low!=b||v.divisor||v.status)return 10;}
  rows<<i<<','<<a<<','<<b<<",0,"<<v.quotient<<','<<v.remainder<<','<<v.status<<'\n';checksum+=v.quotient^v.remainder;
 }
 summary<<"form,cases,mismatches,checksum\n"<<(native?"native":"compiled")<<",65536,0,"<<checksum<<'\n';
 if(object)bpf_object__close(object);return 0;
}
