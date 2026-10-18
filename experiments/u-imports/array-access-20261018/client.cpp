#include "fixture.h"
#include "fixture_driver.h"
static void print(unsigned n,const Observation &v) {
 if(!n)puts("case,seed,result,w0,w1,w2,w3,w4,w5,w6,w7,w8,w9,w10");
 printf("%u,%u,%u",n,v.seed,v.result);
 for(auto word:v.words)printf(",%llu",word);putchar('\n');
}
int main(int argc,char **argv){static_assert(sizeof(Observation)==96);return ebpfos::testing::fixtureCases<Observation>(argc,argv,2048,[](Observation &v){fill_record(&v);},print);}
