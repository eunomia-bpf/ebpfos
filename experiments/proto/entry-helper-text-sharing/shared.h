#ifndef PROTO_ENTRY_HELPER_TEXT_SHARING_SHARED_H
#define PROTO_ENTRY_HELPER_TEXT_SHARING_SHARED_H
#ifndef ITERATIONS
#define ITERATIONS 256
#endif
#define INPUTS 256
#define PATHS 8
struct Input { unsigned long count, seed, selector; };
struct Data { struct Input inputs[INPUTS]; unsigned long result, observed; };
extern volatile struct Data data;
#define MIX(i) (0x9e3779b97f4a7c15UL * ((i) + 1UL))
#define TAG(i) (17UL * (i) + 3UL)
#define CALLER_CASES(X) X(0) X(1) X(2) X(3) X(4) X(5) X(6) X(7)
#endif
