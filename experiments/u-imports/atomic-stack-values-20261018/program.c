#define BPF_FIXTURE
#include "fixture.h"
#define SEC(name) __attribute__((section(name),used))
volatile struct Observation observation;
SEC("syscall") int entry(void *ctx){return fixture(observation.seed,&observation);}
char _license[] SEC("license")="GPL";
