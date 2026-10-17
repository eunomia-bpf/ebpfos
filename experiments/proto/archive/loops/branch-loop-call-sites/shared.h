struct Data { unsigned long count, seed, selector, result; };
#define PATH_COUNTS 2, 8, 32
#define MIX(i) (0x9e3779b97f4a7c15UL * ((i) + 1UL))
#define TAG(i) (17UL * (i) + 3UL)
