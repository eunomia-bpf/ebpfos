// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <set>
#include <string>
#include <vector>
struct Request { unsigned function,seed; };
struct Answer { long input,result,add,xorValue; };
static char verifier[4*1024*1024];
static std::string emitted_name(const char *source) {
  std::string name="__wk_btf_";
  for(unsigned char byte:std::string(source)) {
    name+="0123456789abcdef"[byte>>4];name+="0123456789abcdef"[byte&15];
  }
  return name;
}
int main(int argc,char **argv) {
  bool loadOnly=argc==2 && !std::strcmp(argv[1],"--load-only");
  LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_level=1);
  auto *object=bpf_object__open_file("/closure.o",&options);
  if(!object || libbpf_get_error(object))return 1;
  bpf_program *program;
  bpf_object__for_each_program(program,object)bpf_program__set_log_buf(program,verifier,sizeof(verifier));
  int error=bpf_object__load(object);FILE *log=std::fopen("/verifier.log","w");
  if(log){std::fputs(verifier,log);std::fclose(log);}
  if(error){std::printf("OPS_REJECT status=%d\n",error);return 1;}
  program=bpf_object__find_program_by_name(object,"ops_driver");
  if(!program){std::puts("OPS_MISSING_PROGRAM name=ops_driver");return 1;}
  int fd=bpf_program__fd(program);bpf_prog_info info={};unsigned size=sizeof(info);
  if(bpf_obj_get_info_by_fd(fd,&info,&size) || !info.btf_id || !info.nr_func_info)return 1;
  std::vector<bpf_func_info> functions(info.nr_func_info);
  bpf_prog_info bodies={};bodies.nr_func_info=functions.size();bodies.func_info_rec_size=sizeof(bpf_func_info);
  bodies.func_info=(unsigned long)functions.data();size=sizeof(bodies);
  if(bpf_obj_get_info_by_fd(fd,&bodies,&size))return 1;
  auto *types=btf__load_from_kernel_by_id(info.btf_id);if(!types || libbpf_get_error(types))return 1;
  std::set<std::string> names;
  for(unsigned i=0;i<bodies.nr_func_info;++i) {
    auto *type=btf__type_by_id(types,functions[i].type_id);if(!type || !btf_is_func(type))return 1;
    std::string name=btf__name_by_offset(types,type->name_off);names.insert(name);
    std::printf("OPS_BODY function=%s\n",name.c_str());
  }
  // Source bodies are the closure contract. Dispatcher names are
  // compiler-generated and renumber as fixture call sites change; a dropped
  // dispatcher still fails because its caller references it at load.
  for(auto name:{"ops_driver","ops_caller","stack_ops_caller","get_operations","get_mutable_operations",
                 "store_callback","callback_caller","callback_relay","callback_invoke",
                 "get_copied_operations","copy_forward","copy_back","copy_ops_caller",
                 "copy_object","object_copy_caller","target_add","target_xor",
                 "get_five_operations","five_ops_caller","five_argument","five_target_add","five_target_xor",
                 "get_fixed_operations","immutable_ops_caller"})
    if(!names.count(name) && !names.count(emitted_name(name))){std::printf("OPS_MISSING_BODY function=%s\n",name);return 1;}
  btf__free(types);std::printf("OPS_ADMITTED functions=%u jited=%u\n",bodies.nr_func_info,info.jited_prog_len);
  if(!loadOnly) {
    auto *answer=bpf_object__find_map_by_name(object,".bss.answer");
    if(!answer){bpf_map *map;bpf_object__for_each_map(map,object)if(bpf_map__value_size(map)==sizeof(Answer))answer=map;}
    if(!answer || bpf_map__value_size(answer)!=sizeof(Answer))return 1;
    for(unsigned function=0;function<18;++function)for(unsigned seed=0;seed<512;++seed) {
      Request request{function,seed};LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=&request,.ctx_size_in=sizeof(request));
      if(bpf_prog_test_run_opts(fd,&run) || run.retval)return 1;
      unsigned key=0;Answer value;if(bpf_map_lookup_elem(bpf_map__fd(answer),&key,&value))return 1;
      std::printf("CASE %u %u %ld %ld %ld %ld\n",function,seed,value.input,value.result,value.add,value.xorValue);
    }
  }
  bpf_object__close(object);return 0;
}
