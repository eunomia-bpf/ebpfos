typedef long (*callback)(long);
long target(long x) { return x + 1; }
long other(long x) { return x ^ 85; }
static __attribute__((noinline)) long invoke(callback fn,long x) {
    return fn(x)+(long)(unsigned long)fn;
}
long caller(unsigned which,long x) { return invoke(which ? other : target,x); }
long constant_caller(long x) { return invoke(target,x); }
__attribute__((noinline)) long observe_relay(callback fn,long x) { return invoke(fn,x); }
long forwarded_caller(long x) { return observe_relay(target,x); }
/* Constant substitution retains this store as a source code pointer. The
 * open registration entry and its field must not become a closed dispatch. */
struct saved_callback { callback fn; };
struct saved_callback saved;
__attribute__((noinline)) long store_and_invoke(callback fn,long x) {
    saved.fn=fn;
    return fn(x);
}
long stored_caller(long x) { return store_and_invoke(target,x); }
__attribute__((noinline)) long optional_invoke(callback fn,callback condition,long x) {
    saved.fn=condition;
    if(condition && !condition(x))return -2;
    return fn(x);
}
long null_condition(long x) { return optional_invoke(target,0,x); }
long dynamic_condition(callback condition,long x) { return optional_invoke(target,condition,x); }
