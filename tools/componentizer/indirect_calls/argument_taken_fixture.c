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
struct immutable_operations { callback run; long adjustment; };
const struct immutable_operations operations_target={target,7},operations_other={other,11};
const struct immutable_operations operations_wrong={(callback)wrong,19};
struct immutable_operations operations_mutable={target,23};
__attribute__((noinline)) long public_record(const struct immutable_operations *ops,struct data *p,long x) {
    p->state=x;
    return ops->run(p->value+x+ops->adjustment);
}
long record_caller(struct data *p,long x) { return public_record(&operations_target,p,x); }
long record_again(struct data *p,long x) { return public_record(&operations_target,p,x); }
long record_other(struct data *p,long x) { return public_record(&operations_other,p,x); }
long record_wrong(struct data *p,long x) { return public_record(&operations_wrong,p,x); }
long record_mutable(struct data *p,long x) { return public_record(&operations_mutable,p,x); }
long selected_caller(struct data *p,long x,_Bool choose) { return public_invoke(choose ? target : other,p,x); }
long selected_again(struct data *p,long x,_Bool choose) { return public_invoke(choose ? other : target,p,x); }
long selected_relay(struct data *p,long x,_Bool choose) { return public_relay(choose ? target : other,p,x); }
long selected_wrong(struct data *p,long x,_Bool choose) { return public_invoke(choose ? (callback)wrong : target,p,x); }
long selected_open(callback fn,struct data *p,long x,_Bool choose) { return public_invoke(choose ? fn : target,p,x); }
__attribute__((noinline)) long public_unused_record(const struct immutable_operations *ops,callback fn,struct data *p,long x) {
    return fn(p->value+x+ops->adjustment);
}
long fallback_caller(struct data *p,long x) { return public_unused_record(&operations_target,target,p,x); }

__attribute__((noinline)) long public_array(const callback *ops,unsigned index,long x) {
    callback fn=ops[index];
    if(fn==target)x+=3;
    if(fn==ops[0])x+=5;
    return fn(x);
}
long array_caller(unsigned index,long x) {
    static const callback ops[]={target,other};
    return public_array(ops,index,x);
}
long array_again(unsigned index,long x) {
    static const callback ops[]={target,other};
    return public_array(ops,index,x);
}
long array_singleton(unsigned index,long x) {
    static const callback ops[]={target,target};
    return public_array(ops,index,x);
}
long array_wrong(unsigned index,long x) {
    static const callback ops[]={target,(callback)wrong};
    return public_array(ops,index,x);
}
long array_null(unsigned index,long x) {
    static const callback ops[]={target,0};
    return public_array(ops,index,x);
}
callback mutable_array[]={target,other};
long array_mutable(unsigned index,long x) { return public_array(mutable_array,index,x); }
static const callback observed_array[]={target,other};
unsigned long array_observe(unsigned index) { return (unsigned long)observed_array[index]; }
long array_observed(unsigned index,long x) { return public_array(observed_array,index,x); }
__attribute__((noinline)) long erased_array(const void *ops,unsigned index,long x) {
    return ((const callback *)ops)[index](x);
}
long array_erased(unsigned index,long x) {
    static const callback ops[]={target,other};
    return erased_array(ops,index,x);
}
typedef long (*data_callback)(struct data *);
__attribute__((noinline)) long incompatible_array(const data_callback *ops,unsigned index,struct data *p) {
    return ops[index](p);
}
