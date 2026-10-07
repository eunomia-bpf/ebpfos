// SPDX-License-Identifier: GPL-2.0-only
// Test loader: stock libbpf admission, actual function membership and inputs.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <set>
#include <string>
#include <vector>
struct Request { unsigned function, seed; };
struct Answer { long input, result, add, xorValue; };
static char verifier[4*1024*1024];
int main(int argc,char **argv) {
  bool loadOnly=argc==2 && !std::strcmp(argv[1],"--load-only");
  for(unsigned selection=0;selection<2;++selection) {
    char path[64];std::snprintf(path,sizeof(path),"/closure-%u.o",selection);
    LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_level=1);
    auto *object=bpf_object__open_file(path,&options);
    if(!object || libbpf_get_error(object))return 1;
    bpf_program *program;
    bpf_object__for_each_program(program,object)
      bpf_program__set_log_buf(program,verifier,sizeof(verifier));
    verifier[0]=0;
    int error=bpf_object__load(object);
    char logPath[64];std::snprintf(logPath,sizeof(logPath),"/verifier-%u.log",selection);
    FILE *log=std::fopen(logPath,"w");if(log){std::fputs(verifier,log);std::fclose(log);}
    if(error){std::printf("SC_REJECT selection=%u status=%d\n",selection,error);return 1;}
    program=bpf_object__find_program_by_name(object,"static_call_driver");
    if(!program)return 1;
    int fd=bpf_program__fd(program);bpf_prog_info info={};unsigned size=sizeof(info);
    if(bpf_obj_get_info_by_fd(fd,&info,&size) || !info.btf_id || !info.nr_func_info)return 1;
    std::vector<bpf_func_info> functions(info.nr_func_info);
    bpf_prog_info bodies={};bodies.nr_func_info=functions.size();
    bodies.func_info_rec_size=sizeof(bpf_func_info);bodies.func_info=(unsigned long)functions.data();size=sizeof(bodies);
    if(bpf_obj_get_info_by_fd(fd,&bodies,&size))return 1;
    auto *types=btf__load_from_kernel_by_id(info.btf_id);
    if(!types || libbpf_get_error(types))return 1;
    std::set<std::string> names;
    for(unsigned i=0;i<bodies.nr_func_info;++i) {
      auto *type=btf__type_by_id(types,functions[i].type_id);
      if(!type || !btf_is_func(type))return 1;
      std::string name=btf__name_by_offset(types,type->name_off);names.insert(name);
      std::printf("SC_BODY selection=%u function=%s\n",selection,name.c_str());
    }
    for(auto name:{"caller","target_add","target_xor","static_call_driver"})if(!names.count(name))return 1;
    std::printf("SC_ADMITTED selection=%u functions=%u jited=%u\n",selection,bodies.nr_func_info,info.jited_prog_len);
    btf__free(types);
    if(!loadOnly) {
      auto *answer=bpf_object__find_map_by_name(object,".bss.answer");
      if(!answer) {bpf_map *map;bpf_object__for_each_map(map,object)
        if(bpf_map__value_size(map)==sizeof(Answer))answer=map;}
      if(!answer || bpf_map__value_size(answer)!=sizeof(Answer))return 1;
      for(unsigned seed=0;seed<512;++seed) {
        Request request{selection,seed};
        LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=&request,.ctx_size_in=sizeof(request));
        if(bpf_prog_test_run_opts(fd,&run) || run.retval)return 1;
        unsigned key=0;Answer value;
        if(bpf_map_lookup_elem(bpf_map__fd(answer),&key,&value))return 1;
        std::printf("CASE %u %u %ld %ld %ld %ld\n",selection,seed,value.input,value.result,value.add,value.xorValue);
      }
    }
    // Synchronous test calls have all returned. Retire this fixture object
    // completely before loading the next precompiled selection. This is not
    // a test of the missing compiled runtime publication/drain protocol.
    bpf_object__close(object);
  }
  return 0;
}
