#ifndef PROTO_NATIVE_RECORD_LOOP_REENTRY_SHARED_H
#define PROTO_NATIVE_RECORD_LOOP_REENTRY_SHARED_H
#if ARG_NONNULL && !defined(NATIVE)
#define POINTER_CONTRACT __attribute__((btf_decl_tag("arg:nonnull")))
#else
#define POINTER_CONTRACT
#endif
#define BASE_INPUTS 64
#define INPUTS 256
#define PATHS 8
struct Input { unsigned long count, seed, selector; };
struct Data { struct Input inputs[INPUTS]; unsigned char commands[INPUTS]; unsigned long result, observed, records; };
extern volatile struct Data data;
struct Continuation { unsigned long sum; unsigned cursor, index, end; };
void step1(struct Continuation *);
void step4(struct Continuation *);
void step16(struct Continuation *);
void step40(struct Continuation *);
void run_full(void);
void run_step1(void);
void run_step4(void);
void run_step16(void);
void run_step40(void);
#define MIX(i) (0x9e3779b97f4a7c15UL * ((i) + 1UL))
#define TAG(i) (17UL * (i) + 3UL)
#ifndef CALLERS
#define CALLERS 8
#endif
#define CASE0(X) X(0)
#if CALLERS >= 2
#define CASE1(X) X(1)
#else
#define CASE1(X)
#endif
#if CALLERS >= 4
#define CASE23(X) X(2) X(3)
#else
#define CASE23(X)
#endif
#if CALLERS >= 8
#define CASE4567(X) X(4) X(5) X(6) X(7)
#else
#define CASE4567(X)
#endif
#define CALLER_CASES(X) CASE0(X) CASE1(X) CASE23(X) CASE4567(X)
#endif
