#ifndef PROTO_LOOP_VOLATILE_INLINE_REMAINDERS_SHARED_H
#define PROTO_LOOP_VOLATILE_INLINE_REMAINDERS_SHARED_H
#ifndef ITERATIONS
#define ITERATIONS 1024
#endif
#define INPUTS 256
#define PATHS 8
struct Input { unsigned long count, seed, selector; };
struct Data { struct Input inputs[INPUTS]; unsigned long result, observed; };
extern volatile struct Data data;
#define MIX(i) (0x9e3779b97f4a7c15UL * ((i) + 1UL))
#define TAG(i) (17UL * (i) + 3UL)
#define BOUND_CASES(X) \
  X(0, 65) X(1, 67) X(2, 71) X(3, 79) \
  X(4, 87) X(5, 95) X(6, 111) X(7, 127)
#endif
