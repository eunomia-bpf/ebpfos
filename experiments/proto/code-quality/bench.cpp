#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <algorithm>
#include <cerrno>
#include <cstdio>
#include <cstdint>
#include <vector>
#include <string>
#include <sys/syscall.h>
#include <unistd.h>
#include <x86intrin.h>
#include <linux/perf_event.h>
extern "C" int hex_to_bin(unsigned char);
static uint64_t start() { _mm_lfence(); return __rdtsc(); }
static uint64_t stop() { unsigned aux; auto t = __rdtscp(&aux); _mm_lfence(); return t; }
static uint64_t counter(int fd) { uint64_t v=0; if(fd>=0 && read(fd,&v,8)!=8) return 0; return v; }
int main(int argc, char **argv) {
  if (argc != 3) return 2;
  std::vector<char> log(8*1024*1024);
  LIBBPF_OPTS(bpf_object_open_opts, opts, .kernel_log_buf=log.data(),
              .kernel_log_size=log.size(), .kernel_log_level=1);
  auto *obj=bpf_object__open_file(argv[1], &opts);
  if (libbpf_get_error(obj)) return 3;
  int rc=bpf_object__load(obj);
  std::string prefix=argv[2];
  FILE *f=fopen((prefix+".verifier").c_str(),"w"); if(f) { fputs(log.data(),f); fclose(f); }
  if(rc) { printf("load_rc=%d errno=%d\n",rc,errno); return 4; }
  auto *prog=bpf_object__next_program(obj,nullptr);
  int fd=bpf_program__fd(prog);
  bpf_prog_info info={}; unsigned sz=sizeof(info);
  if(bpf_obj_get_info_by_fd(fd,&info,&sz)) return 5;
  uint64_t base[31],native[31],bpf[31]; volatile long sink=0;
  uint64_t cb[31],cn[31],cp[31],ce[31],empty[31];
  perf_event_attr attr={}; attr.size=sizeof(attr); attr.type=PERF_TYPE_HARDWARE;
  attr.config=PERF_COUNT_HW_CPU_CYCLES; attr.exclude_hv=1;
  int perf=syscall(SYS_perf_event_open,&attr,0,-1,-1,0), perfError=errno;
  for(unsigned t=0;t<31;++t) {
    auto c=counter(perf); auto s=start(); empty[t]=stop()-s; ce[t]=counter(perf)-c;
    c=counter(perf); s=start(); syscall(SYS_getpid); base[t]=stop()-s; cb[t]=counter(perf)-c;
    c=counter(perf); s=start(); long sum=0;
    for(unsigned i=0;i<4096;++i) sum+=hex_to_bin((unsigned char)i);
    sink=sum; native[t]=stop()-s; cn[t]=counter(perf)-c;
  }
  int attach=bpf_raw_tracepoint_open("sys_enter",fd);
  if(attach<0) { printf("attach_rc=%d errno=%d\n",attach,errno); return 6; }
  for(unsigned t=0;t<31;++t) {
    auto c=counter(perf); auto s=start(); syscall(SYS_getpid); bpf[t]=stop()-s; cp[t]=counter(perf)-c;
  }
  close(attach);
  auto *map=bpf_object__find_map_by_name(obj,".bss");
  if(!map) { bpf_map *m; bpf_object__for_each_map(m,obj)
    if(bpf_map__is_internal(m) && bpf_map__value_size(m)==sizeof(long)) map=m; }
  long got=0; unsigned key=0;
  if(!map || bpf_map_lookup_elem(bpf_map__fd(map),&key,&got)) return 7;
  for(unsigned t=0;t<31;++t) printf("sample %u tsc_empty=%llu tsc_syscall=%llu tsc_native=%llu tsc_bpf=%llu cycles_empty=%llu cycles_syscall=%llu cycles_native=%llu cycles_bpf=%llu\n",t,
    (unsigned long long)empty[t],(unsigned long long)base[t],(unsigned long long)native[t],(unsigned long long)bpf[t],
    (unsigned long long)ce[t],(unsigned long long)cb[t],(unsigned long long)cn[t],(unsigned long long)cp[t]);
  std::sort(base,base+31); std::sort(native,native+31); std::sort(bpf,bpf+31);
  std::sort(ce,ce+31); std::sort(empty,empty+31);
  std::sort(cb,cb+31); std::sort(cn,cn+31); std::sort(cp,cp+31);
  if(perf>=0) printf("hardware_cycles_per_function native=%.4f bpf_minus_syscall=%.4f baseline=%llu\n",
    double(int64_t(cn[15])-int64_t(ce[15]))/4096,double(int64_t(cp[15])-int64_t(cb[15]))/4096,(unsigned long long)cb[15]);
  else printf("hardware_cycles_unavailable errno=%d\n",perfError);
  printf("tsc_ticks_per_function native=%.4f bpf_with_entry=%.4f bpf_minus_syscall=%.4f baseline=%llu native_sum=%ld bpf_sum=%ld translated_instructions=%u jit_bytes=%u\n",
    double(native[15]-empty[15])/4096,double(bpf[15])/4096,double(int64_t(bpf[15])-int64_t(base[15]))/4096,
    (unsigned long long)base[15],long(sink),got,info.xlated_prog_len/8,info.jited_prog_len);
  bpf_object__close(obj);
  f=fopen((prefix+".json").c_str(),"w");
  if(f) { fprintf(f,"{\"rc\":%d,\"stage\":\"timing\",\"native_sum\":%ld,\"bpf_sum\":%ld}\n",got==sink?0:8,long(sink),got); fclose(f); }
  return got==sink ? 0 : 8;
}
