#include "fixture.h"
#include "fixture_driver.h"
int main(int argc,char **argv) {
 puts("case,seed,result,guard0,w0,w1,w2,w3,w4,w5,w6,w7,guard1");
 return ebpfos::testing::fixtureCases<Observation>(argc,argv,2048,
  [](Observation &value) {
#ifdef NATIVE_FIXTURE
   fixture(value.seed,&value);
#endif
  },[](unsigned index,const Observation &value) {
   printf("%u,%08x,%08x,%016llx",index,value.seed,value.result,value.guard0);
   for(auto word:value.words)printf(",%016llx",word);
   printf(",%016llx\n",value.guard1);
  });
}
