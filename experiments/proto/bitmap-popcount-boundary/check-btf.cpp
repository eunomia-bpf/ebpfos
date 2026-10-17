// SPDX-License-Identifier: GPL-2.0-only
// Direct BTF diagnostics retain the cause of optional libbpf fallback.
#define main load_program
#include "../archive/native-abi/memcmp-length-proof/load.cpp"
#undef main
#include <unistd.h>
int main(int argc,char **argv) {
 if(argc!=4 || std::strcmp(argv[3],"--btf-only"))return load_program(argc,argv);
 auto *btf=btf__parse_elf(argv[1],nullptr);
 if(libbpf_get_error(btf))return 2;
 unsigned type_id=0,parameter_name=0;
 for(unsigned i=1;i<btf__type_cnt(btf);i++) {
  auto *t=btf__type_by_id(btf,i);
  if(btf_is_func(t) && !std::strcmp(btf__name_by_offset(btf,t->name_off),"word_popcount")) {
   type_id=i;auto *prototype=btf__type_by_id(btf,t->type);
   if(btf_vlen(prototype)==1)parameter_name=btf_params(prototype)[0].name_off;
  }
 }
 unsigned size=0;auto *data=btf__raw_data(btf,&size);
 std::vector<char> log(1024*1024);
 LIBBPF_OPTS(bpf_btf_load_opts,opts,.log_buf=log.data(),.log_level=1,.log_size=static_cast<unsigned>(log.size()));
 int fd=bpf_btf_load(data,size,&opts),saved=errno;
 char path[512];std::snprintf(path,sizeof(path),"%s.verifier",argv[2]);
 if(auto *f=std::fopen(path,"w")) {std::fwrite(log.data(),1,strnlen(log.data(),log.size()),f);std::fclose(f);}
 std::snprintf(path,sizeof(path),"%s.json",argv[2]);auto *f=std::fopen(path,"w");
 if(!f)return 3;
 std::fprintf(f,"{\"rc\":%d,\"errno\":%d,\"helper_type_id\":%u,\"parameter_name_offset\":%u,\"parameter_name\":\"%s\"}\n",
              fd<0?fd:0,saved,type_id,parameter_name,btf__name_by_offset(btf,parameter_name));
 std::fclose(f);if(fd>=0)close(fd);btf__free(btf);return 0;
}
