// Timed real priority syscalls from two independently selected process groups.
#include <sys/syscall.h>
#include <sys/resource.h>
#include <sys/mman.h>
#include <unistd.h>
#include <sched.h>
#include <fcntl.h>
#include <signal.h>
#include <time.h>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cerrno>
#include <initializer_list>
struct Shared {uint32_t ready[2],done[2],failed;};
static uint64_t wall(){timespec t{};if(clock_gettime(CLOCK_MONOTONIC,&t))std::exit(2);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static uint64_t cpu(){rusage u{};if(getrusage(RUSAGE_SELF,&u))std::exit(2);return(uint64_t(u.ru_utime.tv_sec)+u.ru_stime.tv_sec)*1000000000+(uint64_t(u.ru_utime.tv_usec)+u.ru_stime.tv_usec)*1000;}
int main(int argc,char **argv){
 if(argc!=4)return 2;unsigned slot=std::strtoul(argv[1],nullptr,10),rounds=std::strtoul(argv[2],nullptr,10),iterations=std::strtoul(argv[3],nullptr,10);if(slot>1||!rounds||!iterations)return 2;
 alarm(60);if(setpgid(0,0))return 2;int fd=open("/output/priority.shared",O_CREAT|O_RDWR|O_CLOEXEC,0600);if(fd<0||ftruncate(fd,4096))return 2;
 auto shared=static_cast<Shared*>(mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0));if(shared==MAP_FAILED)return 2;
 if(slot==0){const char *text=std::getenv("RT_WORKLOAD_READY_FD");if(text){int ready=std::atoi(text);int64_t pid=getpid();if(write(ready,&pid,sizeof(pid))!=sizeof(pid)||close(ready))return 2;}}
 std::puts("slot,pid,pgrp,round,cpu_before,cpu_after,calls,checksum,wall_ns,cpu_ns,errors");
 auto wait=[&](uint32_t *word,unsigned value){while(__atomic_load_n(word,__ATOMIC_ACQUIRE)<value){if(__atomic_load_n(&shared->failed,__ATOMIC_ACQUIRE))return false;usleep(100);}return true;};
 unsigned failures=0;
 for(unsigned round=0;round<rounds;++round){
  unsigned target=(slot+round)%2;cpu_set_t set;CPU_ZERO(&set);CPU_SET(target,&set);if(sched_setaffinity(0,sizeof(set),&set)){__atomic_store_n(&shared->failed,1u,__ATOMIC_RELEASE);return 2;}
  unsigned errors=0;
  for(int policy:{0,1,2,3,5,6,7,-1}){
   int low=policy==1||policy==2?1:0,high=policy==1||policy==2?99:0;
   errno=0;long a=syscall(SYS_sched_get_priority_min,policy);int first=errno;errno=0;long b=syscall(SYS_sched_get_priority_max,policy);int second=errno;
   if(policy<0)errors+=a!=-1||b!=-1||first!=EINVAL||second!=EINVAL;else errors+=a!=low||b!=high||first||second;
  }
  __atomic_store_n(&shared->ready[slot],round+1,__ATOMIC_RELEASE);if(!wait(&shared->ready[1-slot],round+1))return 2;
  int before=sched_getcpu();uint64_t sum=0,w=wall(),c=cpu();
  for(unsigned i=0;i<iterations;++i){sum+=syscall(SYS_sched_get_priority_min,1);sum+=syscall(SYS_sched_get_priority_max,1);}
  c=cpu()-c;w=wall()-w;int after=sched_getcpu();errors+=before!=int(target)||after!=int(target)||sum!=uint64_t(iterations)*100;
  std::printf("%u,%d,%d,%u,%d,%d,%u,%llu,%llu,%llu,%u\n",slot,getpid(),getpgrp(),round,before,after,2*iterations,(unsigned long long)sum,(unsigned long long)w,(unsigned long long)c,errors);std::fflush(stdout);failures+=errors;
  __atomic_store_n(&shared->done[slot],round+1,__ATOMIC_RELEASE);if(!wait(&shared->done[1-slot],round+1))return 2;
 }
 if(munmap(shared,4096)||close(fd))return 2;return failures?1:0;
}
