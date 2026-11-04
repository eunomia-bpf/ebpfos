#include "shared.h"
volatile struct Data data = {.observed = ~0UL};
char _license[] __attribute__((section("license"))) = "GPL";
