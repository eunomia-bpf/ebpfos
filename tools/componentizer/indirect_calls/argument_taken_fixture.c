typedef long (*callback)(long);
long target(long x) { return x + 1; }
static __attribute__((noinline)) long invoke(callback fn,long x) { return fn(x); }
long (*entry)(callback,long) = invoke;
long caller(long x) { return invoke(target,x); }
