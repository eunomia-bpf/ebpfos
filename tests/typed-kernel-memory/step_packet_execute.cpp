// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#ifndef NATIVE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <fstream>
#endif
struct Input {uint32_t n,reserved;uint64_t seed,result,calls,prefix,left,right;};
#ifdef NATIVE
extern "C" void compare_complete(Input *);
#endif
int main(int argc,char **argv) {
 if(argc!=2)return 2;
#ifndef NATIVE
 std::vector<char> log(8<<20);bpf_object_open_opts o={};o.sz=sizeof(o);
 o.kernel_log_buf=log.data();o.kernel_log_size=log.size();o.kernel_log_level=4;
 auto *object=bpf_object__open_file(argv[1],&o);int error=libbpf_get_error(object);
 if(!error)error=bpf_object__load(object);
 std::ofstream("/output/verifier.log")<<log.data();
 if(error){printf("LOAD_FAILED,%d\n",error);return 3;}
 auto *program=bpf_object__find_program_by_name(object,"step_packet_entry");
 int mapfd=-1,offset=-1;unsigned bytes=0;bpf_map *map;
 bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")){
  mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);
 }
 const btf *types=bpf_object__btf(object);
 int var=btf__find_by_name_kind(types,"step_packet_input",BTF_KIND_VAR);
 int section=btf__find_by_name_kind(types,".bss",BTF_KIND_DATASEC);
 if(var>=0 && section>=0){auto *t=btf__type_by_id(types,section);auto *items=btf_var_secinfos(t);
  for(unsigned i=0;i<btf_vlen(t);++i)if(items[i].type==unsigned(var))offset=items[i].offset;
 }
 if(!program || mapfd<0 || offset<0 || unsigned(offset+sizeof(Input))>bytes)return 4;
 std::vector<unsigned char> data(bytes);unsigned key=0;
#endif
 const unsigned limits[]={0,1,2,7,63,257,1024,4096,8192,8193,16384};
 uint64_t state=0x456123abcd761234ULL;
 for(unsigned i=0;i<2048;++i){
  state^=state<<13;state^=state>>7;state^=state<<17;
  Input input={limits[i%11],0xfedcba98,state,0xa5a5a5a5a5a5a5a5ULL,~0ULL,i*17,
    0x123456789abcdef0ULL,0xfedcba9876543210ULL};
  Input initial=input;
#ifdef NATIVE
  compare_complete(&input);
#else
  memcpy(data.data()+offset,&input,sizeof(input));
  if(bpf_map_update_elem(mapfd,&key,data.data(),BPF_ANY))return 5;
  unsigned char ctx[64]={};bpf_test_run_opts t={};t.sz=sizeof(t);t.ctx_in=ctx;t.ctx_size_in=sizeof(ctx);
  if(bpf_prog_test_run_opts(bpf_program__fd(program),&t) || t.retval)return 6;
  if(bpf_map_lookup_elem(mapfd,&key,data.data()))return 7;
  memcpy(&input,data.data()+offset,sizeof(input));
#endif
  if(input.calls!=initial.n || input.prefix!=initial.prefix+1 || input.n!=initial.n ||
     input.reserved!=initial.reserved || input.seed!=initial.seed ||
     input.left!=initial.left || input.right!=initial.right)return 8;
  printf("RESULT,%u,%u,%llu,%llu,%llu,%llu,%u,%llu,%llu\n",i,input.n,
   (unsigned long long)input.seed,(unsigned long long)input.result,
   (unsigned long long)input.calls,(unsigned long long)input.prefix,input.reserved,
   (unsigned long long)input.left,(unsigned long long)input.right);
 }
 puts("COMPLETED,2048,errors,0");
#ifndef NATIVE
 bpf_object__close(object);
#endif
 return 0;
}
