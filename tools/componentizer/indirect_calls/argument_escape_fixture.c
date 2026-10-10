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
static __attribute__((noinline)) long store_and_invoke(callback fn,long x) {
    saved.fn=fn;
    return fn(x);
}
long stored_caller(long x) { return store_and_invoke(target,x); }
/* All physical calls are redirected, but the retained private definition's
 * source registration inputs are still target and other. */
static __attribute__((noinline)) long private_saved_and_invoke(callback fn,long x) {
    saved.fn=fn;
    return fn(x);
}
long private_stored_target(long x) { return private_saved_and_invoke(target,x); }
long private_stored_other(long x) { return private_saved_and_invoke(other,x); }
__attribute__((noinline)) long optional_invoke(callback fn,callback condition,long x) {
    saved.fn=condition;
    if(condition && !condition(x))return -2;
    return fn(x);
}
long null_condition(long x) { return optional_invoke(target,0,x); }
long dynamic_condition(callback condition,long x) { return optional_invoke(target,condition,x); }
static callback const singleton_callbacks[]={target,target,target};
/* Keep a real loaded operand for the value-flow compiler control. */
__attribute__((optnone)) long singleton_flow(unsigned index,long x) {
    return store_and_invoke(singleton_callbacks[index%3],x);
}
static callback const nullable_callbacks[]={target,0,target};
__attribute__((optnone)) long nullable_flow(unsigned index,long x) {
    return store_and_invoke(nullable_callbacks[index%3],x);
}
/* Local callback transport must become visible before specializing its user.
 * Inlining retains ordinary source pointer values, rather than encoding an
 * open or mutable record based only on a matching callback signature. */
static __attribute__((noinline)) long local_leaf(const struct saved_callback *slot,long x) {
    return slot->fn(x);
}
static __attribute__((noinline)) long local_middle(const struct saved_callback *slot,long x,unsigned active) {
    return active ? local_leaf(slot,x) : -1;
}
__attribute__((noinline)) long local_carrier(callback fn,long x) {
    struct saved_callback slot={fn};
    return local_middle(&slot,x,1);
}
long local_known(long x) { return local_carrier(target,x); }
long local_open(callback fn,long x) { return local_carrier(fn,x); }
unsigned long nominal_other(unsigned long x) { return x+1; }
