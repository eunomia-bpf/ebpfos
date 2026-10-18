#include "fixture.h"
#include "fixture_driver.h"
#ifdef EBPFOS_NATIVE_FIXTURE
#include <sched.h>
#include <unistd.h>
#include <cpuid.h>
#endif
static void print(unsigned n,const Observation &v) {
 if(!n)puts("case,seed,result,w0,w1,w2,w3,w4,w5,w6,w7,w8,w9,w10");
 printf("%u,%u,%u",n,v.seed,v.result);for(auto word:v.words)printf(",%llu",word);putchar('\n');
}
int main(int argc,char **argv){
 static_assert(sizeof(Observation)==96);
#ifdef EBPFOS_NATIVE_FIXTURE
 cpu_set_t allowed;CPU_ZERO(&allowed);
 if(sched_getaffinity(0,sizeof(allowed),&allowed)||sysconf(_SC_NPROCESSORS_ONLN)!=4||CPU_COUNT(&allowed)!=4)return 20;
 for(unsigned cpu=0;cpu<4;++cpu){
  if(!CPU_ISSET(cpu,&allowed))return 21;
  cpu_set_t selected;CPU_ZERO(&selected);CPU_SET(cpu,&selected);
  if(sched_setaffinity(0,sizeof(selected),&selected))return 22;
  unsigned a,b,c,d;
  // Observe the CPU selected by the preceding affinity call on every read.
  __asm__ volatile("cpuid" : "=a"(a),"=b"(b),"=c"(c),"=d"(d) : "a"(1),"c"(0) : "memory");
  native_apic_ids[cpu]=b>>24;
 }
 if(sched_setaffinity(0,sizeof(allowed),&allowed))return 24;
#endif
 return ebpfos::testing::fixtureCases<Observation>(argc,argv,2048,[](Observation &v){fill_record(&v);},print);
}
