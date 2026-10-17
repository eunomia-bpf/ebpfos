// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <vector>
#include <cstring>
#include "values.h"
static int prepare(bpf_program *,bpf_prog_load_opts *o,long){o->prog_flags|=BPF_F_SLEEPABLE;return 0;}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");bpf_object *object=nullptr;int fd=-1,map=-1;std::vector<char> log(16<<20);
 if(!native){LIBBPF_OPTS(libbpf_prog_handler_opts,h,.prog_prepare_load_fn=prepare);if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&h)<0)return 3;
  LIBBPF_OPTS(bpf_object_open_opts,o,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=4);object=bpf_object__open_file("/values.o",&o);int rc=libbpf_get_error(object);if(!rc)rc=bpf_object__load(object);std::ofstream("/output/verifier.log")<<log.data();if(rc)return 4;
  fd=bpf_program__fd(bpf_object__next_program(object,nullptr));map=bpf_object__find_map_fd_by_name(object,"values");if(fd<0||map<0)return 5;
  bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(fd,&info,&size))return 6;if(!info.btf_id)return 11;std::ofstream a("/output/admission.csv");a<<"result,slots,verified,jit_bytes,btf_id\n0,"<<info.xlated_prog_len/8<<','<<info.verified_insns<<','<<info.jited_prog_len<<','<<info.btf_id<<'\n';std::vector<char> jit(info.jited_prog_len),bpf(info.xlated_prog_len);info={};info.jited_prog_len=jit.size();info.jited_prog_insns=(Word)jit.data();info.xlated_prog_len=bpf.size();info.xlated_prog_insns=(Word)bpf.data();size=sizeof(info);if(bpf_obj_get_info_by_fd(fd,&info,&size))return 7;std::ofstream("/output/values.jit",std::ios::binary).write(jit.data(),jit.size());std::ofstream("/output/values.bpf",std::ios::binary).write(bpf.data(),bpf.size());
 }
 const Word edge[]={0,1,0x7fffffffULL,0x80000000ULL,0xffffffffULL,0x100000000ULL,0x8000000000000000ULL,~Word(0)};Word seed=0x1a3d45bcb3249ULL,checksum=0;unsigned key=0;std::ofstream rows("/output/results.csv");rows<<"case,x,y,o0,o1,o2,o3,o4,o5,o6,o7\n";
 for(unsigned i=0;i<8192;++i){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;Word x=i<64?edge[i/8]:seed;seed=seed*6364136223846793005ULL+1;Word y=i<64?edge[i%8]:seed;Values v{x,y,{}};
  if(native)calculate(&v);else{if(bpf_map_update_elem(map,&key,&v,BPF_ANY))return 8;LIBBPF_OPTS(bpf_test_run_opts,t);if(bpf_prog_test_run_opts(fd,&t)||t.retval||bpf_map_lookup_elem(map,&key,&v))return 9;}
  if(v.x!=x||v.y!=y)return 10;rows<<i<<','<<x<<','<<y;for(auto z:v.out){rows<<','<<z;checksum+=z;}rows<<'\n';
 }
 std::ofstream("/output/summary.csv")<<"form,cases,output_words,checksum\n"<<argv[1]<<",8192,65536,"<<checksum<<'\n';if(object)bpf_object__close(object);
}
