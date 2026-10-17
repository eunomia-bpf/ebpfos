// SPDX-License-Identifier: GPL-2.0-only
// Native-only control: no BPF objects, probes or task-view selections.
#include <algorithm>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <sched.h>
#include <signal.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
extern "C" unsigned long compact(unsigned long,unsigned long,unsigned long,unsigned long);
extern "C" unsigned long segregated(unsigned long,unsigned long,unsigned long,unsigned long);
static uint64_t now(){timespec t{};if(clock_gettime(CLOCK_MONOTONIC,&t)||t.tv_sec<0||t.tv_nsec<0||t.tv_nsec>=1000000000)_exit(90);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static int maps(){FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;char line[1024];int n=0;while(fgets(line,sizeof(line),f))++n;bool bad=ferror(f);fclose(f);return bad?-1:n;}
static int map_limit(){FILE *f=fopen("/proc/sys/vm/max_map_count","r");if(!f)return -1;int n=-1;if(fscanf(f,"%d",&n)!=1)n=-1;fclose(f);return n;}
static int experiment(bool reverse){
 alarm(90);int errors=0;std::ofstream checks("/output/checks.csv"),query("/output/queries.csv"),allocations("/output/allocations.csv"),clock("/output/clock.csv");
 checks<<"check,actual,expected,passed\n";query<<"case,syscall,policy,expected,batch_size,trial,cpu_before,cpu_after,bad_results,first_errno,clock_bracket_ns,begin_ns,end_ns,total_ns\n";
 allocations<<"policy,case,trial,cpu_before,cpu_after,page_size,raw_hint,expected_hint,argument,length,prot,flags,offset,backing_fd,map_limit,maps_before,maps_after,remaining_maps,result,errno,content_errors,unmap_rc,clock_bracket_ns,begin_ns,end_ns,operation_ns,teardown_ns\n";
 clock<<"raw_syscall_rc,raw_syscall_errno,libc_first_ns,libc_second_ns,libc_monotonic\n";
 auto check=[&](const char *label,int actual,int expected){checks<<label<<','<<actual<<','<<expected<<','<<(actual==expected)<<'\n';checks.flush();if(actual!=expected)++errors;};
 cpu_set_t set;CPU_ZERO(&set);CPU_SET(0,&set);check("pin CPU0",sched_setaffinity(0,sizeof(set),&set),0);
 timespec raw{};errno=0;long raw_rc=syscall(SYS_clock_gettime,CLOCK_MONOTONIC,&raw);int raw_errno=errno;auto first=now(),second=now();check("checked libc clock advances",second>first,1);clock<<raw_rc<<','<<raw_errno<<','<<first<<','<<second<<','<<(second>first)<<'\n';
 struct Case{int id;long syscall;int policy,expected;};std::array<Case,4>cases{{{0,SYS_sched_get_priority_max,SCHED_RR,99},{1,SYS_sched_get_priority_min,SCHED_RR,1},{2,SYS_sched_get_priority_max,SCHED_OTHER,0},{3,SYS_sched_get_priority_min,SCHED_OTHER,0}}};
 std::array<unsigned,4>batches{1,16,256,4096};if(reverse){std::reverse(cases.begin(),cases.end());std::reverse(batches.begin(),batches.end());}
 for(auto c:cases)for(auto batch:batches)for(unsigned trial=0;trial<31;++trial){
  int cpu_before=sched_getcpu(),bad=0,first_errno=0;auto empty_begin=now(),empty_end=now();errno=0;auto begin=now();
  for(unsigned i=0;i<batch;++i){long result=syscall(c.syscall,c.policy);bad+=result!=c.expected;if(result==-1&&!first_errno)first_errno=errno;}
  auto end=now();int cpu_after=sched_getcpu();check("query outputs",bad,0);check("query errno",first_errno,0);check("query clock advances",end>begin,1);check("query CPU before",cpu_before,0);check("query CPU after",cpu_after,0);
  query<<c.id<<','<<c.syscall<<','<<c.policy<<','<<c.expected<<','<<batch<<','<<trial<<','<<cpu_before<<','<<cpu_after<<','<<bad<<','<<first_errno<<','<<empty_end-empty_begin<<','<<begin<<','<<end<<','<<end-begin<<'\n';
 }query.flush();
 int backing=syscall(SYS_memfd_create,"native-entry-cost",0);if(backing<0||ftruncate(backing,2*1024*1024))return 2;
 auto *seed=(unsigned char*)mmap(nullptr,2*1024*1024,3,MAP_SHARED,backing,0UL);if(seed==MAP_FAILED)return 3;for(size_t i=0;i<2*1024*1024;i+=4096)seed[i]=17;check("seed unmap",munmap(seed,2*1024*1024),0);
 const int limit=map_limit();check("map limit available",limit>0,1);int page=sysconf(_SC_PAGESIZE);check("page size",page,4096);std::array<unsigned,2>policies=reverse?std::array<unsigned,2>{1,0}:std::array<unsigned,2>{0,1};
 for(unsigned policy:policies)for(unsigned which=0;which<3;++which)for(unsigned trial=0;trial<31;++trial){
  auto adjust=policy?segregated:compact;auto length=std::array<unsigned long,3>{12288,28672,2093056}[which];unsigned long raw_hint=0x4000000000UL+which*0x400000UL+0x12345,expected=adjust(raw_hint,length,3,MAP_SHARED),argument=raw_hint;int before=maps(),cpu_before=sched_getcpu();auto empty_begin=now(),empty_end=now();errno=0;
  auto begin=now();argument=adjust(raw_hint,length,3,MAP_SHARED);auto result=syscall(SYS_mmap,argument,length,3,MAP_SHARED,backing,0UL);auto end=now();int saved_errno=errno,cpu_after=sched_getcpu(),after=maps(),bad=0;
  if(result!=-1){auto *p=(unsigned char*)result;bad=p[0]!=17||p[length-4096]!=17;p[0]=29;bad|=p[0]!=29;p[0]=17;}
  auto teardown_begin=now();int unmap=result==-1?-1:munmap((void*)result,length);auto teardown=now()-teardown_begin;int remaining=maps();
  check("exact mapping address",(unsigned long)result==expected,1);check("mmap errno",saved_errno,0);check("mmap content",bad,0);check("mmap unmap",unmap,0);check("mmap map count restored",remaining,before);check("mmap clock advances",end>begin,1);check("mmap CPU before",cpu_before,0);check("mmap CPU after",cpu_after,0);
  allocations<<policy<<','<<which<<','<<trial<<','<<cpu_before<<','<<cpu_after<<','<<page<<','<<raw_hint<<','<<expected<<','<<argument<<','<<length<<",3,"<<MAP_SHARED<<",0,"<<backing<<','<<limit<<','<<before<<','<<after<<','<<remaining<<','<<result<<','<<saved_errno<<','<<bad<<','<<unmap<<','<<empty_end-empty_begin<<','<<begin<<','<<end<<','<<end-begin<<','<<teardown<<'\n';
 }::close(backing);
 std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<",\"reverse\":"<<reverse<<",\"clock\":\"CLOCK_MONOTONIC\",\"pid\":"<<getpid()<<",\"bpf_loads\":0,\"task_selections\":0}";return errors?10:0;
}
int main(int argc,char **argv){if(argc!=2||(strcmp(argv[1],"forward")&&strcmp(argv[1],"reverse")))return 2;return experiment(!strcmp(argv[1],"reverse"));}
