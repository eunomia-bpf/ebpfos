typedef long (*callback)(long);
long target(long x) { return x + 1; }
static __attribute__((noinline)) long invoke(callback fn,long x) { return fn(x); }
long (*entry)(callback,long) = invoke;
long caller(long x) { return invoke(target,x); }
struct data { long value,state; };
long other(long x) { return x ^ 85; }
__attribute__((noinline)) long public_invoke(callback fn,struct data *p,long x) {
    p->state=x;
    return fn(p->value+x);
}
long public_caller(struct data *p,long x) { return public_invoke(target,p,x); }
long public_again(struct data *p,long x) { return public_invoke(target,p,x); }
long other_caller(struct data *p,long x) { return public_invoke(other,p,x); }
long wrong(struct data *p) { return p->value; }
long incompatible_caller(struct data *p,long x) { return public_invoke((callback)wrong,p,x); }
static __attribute__((noinline)) long private_leaf(callback fn,struct data *p,long x) {
    p->state=x;
    return fn(p->value+x);
}
__attribute__((noinline)) long public_relay(callback fn,struct data *p,long x) {
    return private_leaf(fn,p,x);
}
long forwarded_caller(struct data *p,long x) { return public_relay(target,p,x); }
long leaf_caller(struct data *p,long x) { return private_leaf(other,p,x); }
__attribute__((noinline)) long public_bool(callback fn,struct data *p,long x,_Bool flag) {
    return private_leaf(fn,p,x+flag);
}
long bool_caller(struct data *p,long x,_Bool flag) { return public_bool(target,p,x,flag); }
