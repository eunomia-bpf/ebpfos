#ifdef OPS_SIX_ARGUMENTS
#define EXTRA_TYPES ,long,long,long,long,long
#define EXTRA_PARAMETERS ,long a,long b,long c,long d,long e
#define EXTRA_VALUES ,1,2,3,4,5
#else
#define EXTRA_TYPES
#define EXTRA_PARAMETERS
#define EXTRA_VALUES
#endif
typedef long (*callback)(long EXTRA_TYPES);
long target_add(long x EXTRA_PARAMETERS) { return x + 7; }
long target_xor(long x EXTRA_PARAMETERS) { return x ^ 85; }
static __attribute__((noinline)) long invoke(callback fn,long x) {
    return fn ? fn(x EXTRA_VALUES) * 3 : -99;
}
static __attribute__((noinline)) long relay(callback fn,long x) { return invoke(fn,x); }
long caller(unsigned which,long x) { return relay(which==2 ? 0 : which ? target_xor : target_add,x); }
