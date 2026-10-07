typedef long (*callback)(long);
long target_add(long x) { return x + 7; }
long target_xor(long x) { return x ^ 85; }
static __attribute__((noinline)) long invoke(callback fn,long x) {
    return fn ? fn(x) * 3 : -99;
}
static __attribute__((noinline)) long relay(callback fn,long x) { return invoke(fn,x); }
long caller(unsigned which,long x) { return relay(which==2 ? 0 : which ? target_xor : target_add,x); }
