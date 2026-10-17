// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <fstream>
#include "../sched-division-normalization/normalize.h"
using digit_division::Word;
struct Values {Word high,low,divisor,quotient,remainder,status;};
static Word seed=0x70e74eb9e818ade1ULL;
static Word randomWord(){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;}
static digit_division::Result nativeDivide(Word high,Word low,Word divisor) {
 Word q,r;asm("divq %[d]":"=a"(q),"=d"(r):"a"(low),"d"(high),[d]"r"(divisor):"cc");return {q,r};
}
static int prepare(bpf_program *,bpf_prog_load_opts *options,long){options->prog_flags|=BPF_F_SLEEPABLE;return 0;}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");bpf_object *object=nullptr;int fd=-1,map=-1;
 std::vector<char> proof(16<<20);std::ofstream summary("/output/summary.csv");
 if(!native){LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.prog_prepare_load_fn=prepare);if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)<0)return 13;LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=proof.data(),.kernel_log_size=proof.size(),.kernel_log_level=4);object=bpf_object__open_file("/math.o",&opts);int rc=libbpf_get_error(object);if(!rc)rc=bpf_object__load(object);std::ofstream("/output/verifier.log")<<proof.data();if(rc)return 3;map=bpf_object__find_map_fd_by_name(object,"values");fd=bpf_program__fd(bpf_object__next_program(object,nullptr));if(map<0||fd<0)return 4;
  bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(fd,&info,&size))return 5;
  unsigned btf_id=info.btf_id;if(!btf_id)return 14;std::vector<char> jit(info.jited_prog_len),bpf(info.xlated_prog_len);info={};info.jited_prog_len=jit.size();info.xlated_prog_len=bpf.size();info.jited_prog_insns=(Word)jit.data();info.xlated_prog_insns=(Word)bpf.data();size=sizeof(info);if(bpf_obj_get_info_by_fd(fd,&info,&size))return 6;
  std::ofstream("/output/math.jit",std::ios::binary).write(jit.data(),jit.size());std::ofstream("/output/math.bpf",std::ios::binary).write(bpf.data(),bpf.size());std::ofstream admission("/output/admission.csv");admission<<"result,slots,verified,jit_bytes,btf_id\n0,"<<bpf.size()/8<<','<<info.verified_insns<<','<<jit.size()<<','<<btf_id<<'\n';
 }
 std::ofstream rows("/output/results.csv");rows<<"case,high,low,divisor,quotient,remainder,status\n";
 const Word edge[]={1,2,3,0x7fffffffULL,0x80000000ULL,0xffffffffULL,0x100000000ULL,0x100000001ULL,0x7fffffff00000000ULL,0x7fffffffffffffffULL,0x8000000000000000ULL,0x8000000000000001ULL,0xffffffff00000001ULL,~Word(0)};
 unsigned counts[3]={},shifts[32]={};Word checksum=0;unsigned key=0;
 for(unsigned i=0;i<65536;++i){Word d=i<4096?(Word(1)<<(32+(i/128)%32))+(i%2):i%4==0?edge[(i/4)%14]:randomWord()|1;Word high=i%7==0?0:i%7==1?d-1:randomWord()%d;Word low=i%5==0?~Word(0):i%5==1?0:randomWord();Values v{high,low,d,0,0,~Word(0)};
  if(native){auto result=nativeDivide(high,low,d);v.quotient=result.quotient;v.remainder=result.remainder;v.status=0;}
  else{if(bpf_map_update_elem(map,&key,&v,BPF_ANY))return 7;LIBBPF_OPTS(bpf_test_run_opts,test);if(bpf_prog_test_run_opts(fd,&test)||test.retval)return 8;if(bpf_map_lookup_elem(map,&key,&v))return 9;if(v.high!=high||v.low!=low||v.divisor!=d||v.status)return 10;}
  rows<<i<<','<<high<<','<<low<<','<<d<<','<<v.quotient<<','<<v.remainder<<','<<v.status<<'\n';++counts[!high?0:d<digit_division::Base?1:2];if(high&&d>=digit_division::Base)++shifts[narrow_normalization::count(d)];checksum+=v.quotient^v.remainder;
 }
 unsigned invalid=0;
 if(!native)for(auto v:std::vector<Values>{{0,0,0,11,13,99},{1,7,1,11,13,99},{~Word(0),~Word(0),~Word(0),11,13,99}}){if(bpf_map_update_elem(map,&key,&v,BPF_ANY))return 11;LIBBPF_OPTS(bpf_test_run_opts,test);if(bpf_prog_test_run_opts(fd,&test)||bpf_map_lookup_elem(map,&key,&v)||v.status!=1||v.quotient!=11||v.remainder!=13)return 12;++invalid;}
 summary<<"form,cases,zero_high,small_divisor,normalized,invalid_rejected,checksum\n"<<(native?"native":"compiled")<<",65536,"<<counts[0]<<','<<counts[1]<<','<<counts[2]<<','<<invalid<<','<<checksum<<'\n';
 std::ofstream histogram("/output/normalization.csv");histogram<<"shift,cases\n";for(unsigned s=0;s<32;++s)histogram<<s<<','<<shifts[s]<<'\n';
 if(object)bpf_object__close(object);return 0;
}
