#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/perf_event.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <x86intrin.h>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <string>
struct saved_state {uint64_t value,sum,progress;};
static uint64_t ticks(){_mm_lfence();return __rdtsc();}
static uint64_t counter(int fd){uint64_t v=0;if(fd>=0)read(fd,&v,8);return v;}
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 std::vector<char> log(8<<20);
 LIBBPF_OPTS(bpf_object_open_opts,o,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=1);
 auto *obj=bpf_object__open_file(argv[1],&o);if(libbpf_get_error(obj))return 3;
 int rc=bpf_object__load(obj);std::string prefix=argv[2];
 FILE *f=fopen((prefix+".verifier").c_str(),"w");if(f){fputs(log.data(),f);fclose(f);}
 if(rc){printf("load_rc=%d\n",rc);return 4;}
 auto *prog=bpf_object__next_program(obj,nullptr);bpf_map *map=nullptr,*m;
 bpf_object__for_each_map(m,obj)if(bpf_map__is_internal(m)&&bpf_map__value_size(m)==sizeof(saved_state))map=m;
 if(!map)return 5;int mapfd=bpf_map__fd(map);unsigned key=0;
 perf_event_attr attr={};attr.size=sizeof(attr);attr.type=PERF_TYPE_HARDWARE;
 attr.config=PERF_COUNT_HW_CPU_CYCLES;attr.exclude_hv=1;
 int perf=syscall(SYS_perf_event_open,&attr,0,-1,-1,0);if(perf<0)return 6;
 uint64_t base[31],cost[31],tsc[31];
 constexpr unsigned TOTAL=4096,REENTRIES=TOTAL/CHUNK;
 for(unsigned trial=0;trial<31;++trial){auto c=counter(perf);
  for(unsigned i=0;i<REENTRIES;++i)syscall(SYS_getpid);base[trial]=counter(perf)-c;}
 int fd=bpf_raw_tracepoint_open("sys_enter",bpf_program__fd(prog));if(fd<0)return 7;
 saved_state expected={1,0,0};for(unsigned i=0;i<TOTAL;++i){expected.value=uint32_t(expected.value*1664525u+1013904223u);expected.sum+=expected.value;}expected.progress=TOTAL;
 for(unsigned trial=0;trial<31;++trial){saved_state state={1,0,0};
  if(bpf_map_update_elem(mapfd,&key,&state,BPF_ANY))return 8;
  auto c=counter(perf),t=ticks();for(unsigned i=0;i<REENTRIES;++i)syscall(SYS_getpid);
  tsc[trial]=ticks()-t;cost[trial]=counter(perf)-c;
  if(bpf_map_lookup_elem(mapfd,&key,&state))return 9;
  if(state.value!=expected.value || state.sum!=expected.sum || state.progress!=TOTAL){printf("mismatch\n");return 10;}}
 close(fd);
 for(unsigned i=0;i<31;++i)printf("sample=%u baseline_cycles=%llu cycles=%llu ticks=%llu\n",i,(unsigned long long)base[i],(unsigned long long)cost[i],(unsigned long long)tsc[i]);
 std::sort(base,base+31);std::sort(cost,cost+31);std::sort(tsc,tsc+31);
 printf("chunk=%u reentries=%u total_cycles=%llu cycles_per_step=%.4f cycles_minus_syscalls_per_step=%.4f ticks_per_step=%.4f result=match\n",CHUNK,REENTRIES,(unsigned long long)cost[15],double(cost[15])/TOTAL,double(int64_t(cost[15])-int64_t(base[15]))/TOTAL,double(tsc[15])/TOTAL);
 f=fopen((prefix+".json").c_str(),"w");if(f){fputs("{\"rc\":0,\"stage\":\"steps\"}\n",f);fclose(f);}
 bpf_object__close(obj);return 0;
}
