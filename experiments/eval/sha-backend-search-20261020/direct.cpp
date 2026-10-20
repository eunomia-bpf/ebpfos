// SPDX-License-Identifier: GPL-2.0-only
// Separate ordinary libbpf admission from the compiled loader's staging path.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
static char log_buffer[4<<20];
static bpf_object *open(const std::string &path){
 log_buffer[0]=0;bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log_buffer;options.kernel_log_size=sizeof(log_buffer);options.kernel_log_level=4;
 auto *object=bpf_object__open_file(path.c_str(),&options);return libbpf_get_error(object)?nullptr:object;
}
int main(){
 auto *base=open("/base.o");if(!base)return 2;int rc=bpf_object__load(base);std::ofstream("/output/base-verifier.log")<<log_buffer;if(rc)return 3;
 auto *root=bpf_object__find_program_by_name(base,"wk_sha_entry");if(!root)return 4;int target=bpf_program__fd(root),owner=-1;bpf_map *map;
 bpf_object__for_each_map(map,base)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==9864)owner=bpf_map__fd(map);if(owner<0)return 5;
 std::ifstream names("/manifest.txt");std::string name;std::ofstream results("/output/admission.csv");results<<"policy,status,result,instructions,translated_slots,jit_bytes\n";
 while(getline(names,name)){
  auto *object=open("/"+name+".o");if(!object)return 6;auto *program=bpf_object__find_program_by_name(object,"rt_sha_apply");map=bpf_object__find_map_by_name(object,".bss");if(!program||!map)return 7;
  rc=bpf_program__set_attach_target(program,target,"rt_sha_apply");if(!rc)rc=bpf_map__reuse_fd(map,owner);if(!rc)rc=bpf_object__load(object);
  std::ofstream("/output/"+name+"-verifier.log")<<log_buffer;bpf_prog_info info={};unsigned bytes=sizeof(info);
  if(!rc && bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&bytes))return 8;
  results<<name<<','<<(rc?"load_failure":"admitted")<<','<<rc<<','<<bpf_program__insn_cnt(program)<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<'\n';bpf_object__close(object);
 }
 bpf_object__close(base);return 0;
}
