typedef long (*callback)(long);
long target(long x) { return x + 1; }
long other(long x) { return x ^ 85; }
static __attribute__((noinline)) long invoke(callback fn,long x) {
    return fn(x)+(long)(unsigned long)fn;
}
long caller(unsigned which,long x) { return invoke(which ? other : target,x); }
long constant_caller(long x) { return invoke(target,x); }
