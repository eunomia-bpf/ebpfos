#include "fixture.h"
#include "fixture_driver.h"
static void print(unsigned n,const Observation &v) {
 if(!n)puts("case,seed,result,first,second,third,fourth,marker,wide,w0,w1,w2,w3,w4,w5,w6,w7");
 printf("%u,%u,%u,%u,%u,%u,%u,%u,%llu",n,v.seed,v.result,v.state.first,v.state.second,v.state.third,v.state.fourth,v.state.marker,v.state.wide);
 for(auto word:v.words)printf(",%llu",word);putchar('\n');
}
int main(int argc,char **argv){static_assert(sizeof(Observation)==96);return ebpfos::testing::fixtureCases<Observation>(argc,argv,2048,[](Observation &v){fill_record(&v);},print);}
