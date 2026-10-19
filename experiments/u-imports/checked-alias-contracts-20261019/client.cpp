// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
#include "fixture_driver.h"
#ifdef EBPFOS_NATIVE_FIXTURE
#include <sched.h>
#include <unistd.h>
#endif
static void print(unsigned n, const Observation &v) {
  if(!n)puts("case,seed,result,w0,w1,w2,w3,w4,w5,w6,w7,w8,w9,w10");
  printf("%u,%u,%u",n,v.seed,v.result);
  for(auto word:v.words)printf(",%llu",word);
  putchar('\n');
}
int main(int argc, char **argv) {
  static_assert(sizeof(Observation)==96);
#ifdef EBPFOS_NATIVE_FIXTURE
  cpu_set_t allowed;
  CPU_ZERO(&allowed);
  if(sched_getaffinity(0,sizeof(allowed),&allowed) || sysconf(_SC_NPROCESSORS_ONLN)!=4)return 20;
  for(unsigned cpu=0;cpu<64;++cpu)if(CPU_ISSET(cpu,&allowed))native_mask.bits[0]|=1UL<<cpu;
  if(native_mask.bits[0]!=15)return 21;
#endif
  return ebpfos::testing::fixtureCases<Observation>(argc,argv,2048,
      [](Observation &v){
#ifdef EBPFOS_NATIVE_FIXTURE
        fill_record(&v);
#endif
      },print);
}
