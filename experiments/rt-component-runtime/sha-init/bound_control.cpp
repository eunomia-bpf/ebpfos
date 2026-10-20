// SPDX-License-Identifier: GPL-2.0-only
// Bootstrap and KVM test transport. Publication policy executes in manager.c.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#ifdef RT_SHA_SWITCH
#include <atomic>
#include <chrono>
#include <thread>
#endif
#include <unistd.h>
#include <sys/syscall.h>
#include "bound.h"
#include "manager.h"
#ifdef RT_SHA_LAYOUT
#include "layout_types.h"
#endif
extern "C" {
int native_sha_manager(rt_sha_command *);
extern struct rt_sha_manager_state native_sha_manager_state;
int native_sha_bound_entry1(rt_sha_bound_request *);
int native_sha_bound_entry2(rt_sha_bound_request *);
extern rt_sha_state native_sha_owned;
#ifdef RT_SHA_LAYOUT
extern struct sha256_ctx native_sha256_owned;
extern struct sha224_ctx_v2 native_sha_new_owned;
extern struct sha224_ctx native_sha224_owned;
extern struct rt_sha_counters native_sha_counters;
#endif
long ebpfos_test_sys_bpf(unsigned cmd,void *attr,unsigned size){int rc=syscall(__NR_bpf,cmd,attr,size);return rc<0?-errno:rc;}
long ebpfos_test_sys_close(unsigned fd){return close(fd)?-errno:0;}
#ifdef RT_SHA_SWITCH
extern volatile struct rt_sha_hold native_sha_hold;
#ifdef RT_SHA_DETACH_WINDOW
extern volatile struct rt_sha_hold native_sha_inverse_hold;
#endif
long rt_sha_native_loop(unsigned count,long (*callback)(unsigned,void *),void *ctx,unsigned long long flags){if(flags)return -EINVAL;for(unsigned i=0;i<count;++i)if(callback(i,ctx))return i+1;return count;}
#endif
}
static int state_map(bpf_object *object,unsigned bytes) {
 bpf_map *map;bpf_object__for_each_map(map,object)
  if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==bytes)return bpf_map__fd(map);
 return -1;
}
static bpf_object *load(const char *path,const char *label,bpf_object *shared=nullptr,bool prepare_only=false) {
 static char log[16<<20];log[0]=0;
 bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log;
 opts.kernel_log_size=sizeof(log);opts.kernel_log_level=2;
 auto *object=bpf_object__open_file(path,&opts);
 if(libbpf_get_error(object))return nullptr;
 if(shared){bpf_map *map;bpf_object__for_each_map(map,object){auto *other=bpf_object__find_map_by_name(shared,bpf_map__name(map));if(other && bpf_map__reuse_fd(map,bpf_map__fd(other))){bpf_object__close(object);return nullptr;}}}
 int rc=prepare_only?bpf_object__prepare(object):bpf_object__load(object);std::ofstream(std::string("/output/")+label+"-verifier.log")<<log;
 if(rc){bpf_object__close(object);return nullptr;}return object;
}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");
 if(!compiled && strcmp(argv[1],"native"))return 2;
 auto *base=load("/base.o","base");if(!base)return 3;
 auto *entry=bpf_object__find_program_by_name(base,"rt_sha_bound_entry");if(!entry)return 4;
 int target=bpf_program__fd(entry),owned;
#ifdef RT_SHA_LAYOUT
 auto *old_map=bpf_object__find_map_by_name(base,".data.sha.old");if(!old_map)return 4;owned=bpf_map__fd(old_map);
#else
 owned=state_map(base,sizeof(rt_sha_state));if(owned<0)return 4;
#endif
 int btf_id=btf__find_by_name_kind(bpf_object__btf(base),"rt_sha_apply",BTF_KIND_FUNC);if(btf_id<=0)return 4;
 bpf_object *manager=nullptr;int manager_fd=-1,manager_map=-1;
 if(compiled
#ifdef RT_SHA_LAYOUT
 || true
#endif
 ){manager=load("/manager.o","manager",
#ifdef RT_SHA_LAYOUT
 base,!compiled
#else
 nullptr,false
#endif
 );if(!manager)return 5;
  auto *p=bpf_object__find_program_by_name(manager,"rt_sha_manager");if(!p)return 5;
  manager_fd=bpf_program__fd(p);if(compiled){manager_map=state_map(manager,sizeof(rt_sha_manager_state));if(manager_map<0)return 5;}}
 struct rt_sha_manager_state state={};unsigned key=0,failures=0,variant=1;
 auto read=[&](){if(compiled){if(bpf_map_lookup_elem(manager_map,&key,&state))_exit(6);}else state=native_sha_manager_state;};
 auto write=[&](){if(compiled){if(bpf_map_update_elem(manager_map,&key,&state,BPF_ANY))_exit(6);}else native_sha_manager_state=state;};
 auto invoke=[&](unsigned operation
#ifdef RT_SHA_SWITCH
  ,unsigned slot=0,unsigned long long expected=0,unsigned from=0,unsigned to=0
#endif
 ){rt_sha_command c={};c.operation=operation;
#ifdef RT_SHA_SWITCH
  c.slot=slot;c.expected=expected;c.from=from;c.to=to;
#endif
  if(compiled){bpf_test_run_opts r={};r.sz=sizeof(r);r.ctx_in=&c;r.ctx_size_in=sizeof(c);if(bpf_prog_test_run_opts(manager_fd,&r)||r.retval)_exit(7);}
  else if(native_sha_manager(&c))_exit(7);read();
#ifdef RT_SHA_SWITCH
  return operation==7 || operation==11?c.ticket:(long long)c.result;
#else
  return c.result;
#endif
 };
 auto expect=[&](long long actual,long long expected,const char *label){if(actual!=expected){fprintf(stderr,"%s got %lld expected %lld\n",label,actual,expected);++failures;}};
 for(auto pair:{std::pair<const char *,ebpfos_link_contract *>("/required.bin",&state.required),{"/candidate.bin",&state.candidate}}){std::ifstream in(pair.first,std::ios::binary);in.read((char *)pair.second,sizeof(*pair.second));if(!in)return 8;}
 auto *provider=bpf_object__open_file("/provider.o",nullptr);if(libbpf_get_error(provider))return 9;
 auto *p=bpf_object__find_program_by_name(provider,"rt_sha_apply");if(!p)return 9;
 if(bpf_program__set_attach_target(p,target,"rt_sha_apply"))return 9;
#ifdef RT_SHA_LAYOUT
 bpf_map *map;bpf_object__for_each_map(map,provider){
  auto *source=bpf_object__find_map_by_name(manager,bpf_map__name(map));
  if(!source)source=bpf_object__find_map_by_name(base,bpf_map__name(map));
  if(!source || bpf_map__reuse_fd(map,bpf_map__fd(source))){fprintf(stderr,"cannot share provider map %s\n",bpf_map__name(map));return 9;}
 }
 if(bpf_object__prepare(provider))return 9;
#else
 auto *map=bpf_object__find_map_by_name(provider,".bss");if(!map || bpf_map__reuse_fd(map,owned) || bpf_object__prepare(provider))return 9;
#endif
 static char log[16<<20];
 state.description={(unsigned)bpf_program__type(p),bpf_program__flags(p),(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(provider)),bpf_program__func_info_cnt(p),sizeof(log),2,(unsigned long long)log};
 if(state.description.instructions>8192 || state.description.functions>64)return 9;
 memcpy(state.instructions,bpf_program__insns(p),state.description.instructions*sizeof(bpf_insn));
 memcpy(state.functions,bpf_program__func_info(p),state.description.functions*sizeof(bpf_func_info));
 state.attachment={bpf_program__expected_attach_type(p),(unsigned)btf_id,(unsigned)target};
 state.target_fd=target;state.target_btf_id=btf_id;
#ifdef RT_SHA_SWITCH
 state.owner.next_handle=1;state.domain.base_version=1;state.domain.binding.code_version=1;
 state.domain.target_fd=target;state.domain.target_btf_id=btf_id;
#endif
 write();
 int loaded=invoke(0);std::ofstream("/output/provider-verifier.log")<<log;
 if(loaded<0){fprintf(stderr,"extension load %d\n",loaded);return 10;}
#ifdef RT_SHA_DETACH_WINDOW
#include "detach_control.h"
#elif defined(RT_SHA_LAYOUT)
#include "layout_control.h"
#elif defined(RT_SHA_SWITCH)
#include "switch_control.h"
#else
 auto contract=state.candidate;state.candidate.layouts[0]^=1;write();expect(invoke(1),-EPROTO,"layout refuses");expect(invoke(2),-EPROTO,"refused publication");
 state.candidate=contract;write();expect(invoke(1),0,"typed binding");
 printf("phase,call,before,after,state_bytes\n");
 auto calls=[&](unsigned phase){for(unsigned i=0;i<128;++i){rt_sha_bound_request request={i%2,0,0};
   if(compiled){bpf_test_run_opts r={};r.sz=sizeof(r);r.ctx_in=&request;r.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(target,&r)||r.retval)_exit(11);}
   else if(variant==1?native_sha_bound_entry1(&request):native_sha_bound_entry2(&request))_exit(11);
   rt_sha_state result={};if(compiled){if(bpf_map_lookup_elem(owned,&key,&result))_exit(11);}else result=native_sha_owned;
   failures+=request.before!=variant || request.after!=variant;
   printf("%u,%u,%u,%u,",phase,i,request.before,request.after);
   for(unsigned char byte:reinterpret_cast<unsigned char (&)[sizeof(result)]>(result))printf("%02x",byte);putchar('\n');}};
 calls(0);int linked=invoke(2);if(linked<0){fprintf(stderr,"extension attach %d\n",linked);return 12;}variant=2;calls(1);
 expect(invoke(3),0,"binding inverse");variant=1;calls(2);expect(invoke(4),0,"candidate close");
 std::ofstream("/output/results.csv")<<"requests,linux_initializers,layout_refusals,publication_refusals,bindings,inverses,failures\n384,768,1,1,1,1,"<<failures<<'\n';
 bpf_object__close(provider);if(manager)bpf_object__close(manager);bpf_object__close(base);return failures?13:0;
#endif
}
