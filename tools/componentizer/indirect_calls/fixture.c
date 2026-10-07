/* Source ops tables; the compiler changes calls and stored function values. */
struct operations { long (*run)(long); };
__attribute__((noinline)) long target_add(long x) { return x + 7; }
__attribute__((noinline)) long target_xor(long x) { return x ^ 85; }
const struct operations add_operations = {target_add};
const struct operations xor_operations = {target_xor};
const struct operations null_operations = {0};
struct operations mutable_operations = {target_add};
static __attribute__((noinline)) void store_callback(struct operations *ops,long (*fn)(long)) {
    ops->run=fn;
}
__attribute__((noinline)) const struct operations *get_mutable_operations(unsigned which) {
    store_callback(&mutable_operations,which == 2 ? 0 : which ? target_xor : target_add);
    return &mutable_operations;
}
__attribute__((noinline)) const struct operations *get_operations(unsigned which) {
    return which == 2 ? &null_operations : which ? &xor_operations : &add_operations;
}
__attribute__((noinline)) long ops_caller(const struct operations *ops,long x) {
    if (!ops->run) return -99;
    return ops->run(x) * 3;
}
__attribute__((noinline)) long stack_ops_caller(long x) {
    struct operations ops = {target_xor};
    return ops_caller(&ops,x);
}
static __attribute__((noinline)) long callback_invoke(long (*fn)(long),long x) {
    if(!fn)return -99;
    return fn(x)*3;
}
static __attribute__((noinline)) long callback_relay(long (*fn)(long),long x) {
    return callback_invoke(fn,x);
}
__attribute__((noinline)) long callback_caller(unsigned which,long x) {
    return callback_relay(which==2 ? 0 : which ? target_xor : target_add,x);
}
/* The source fields form a cycle; their initializers and stores seed the set. */
struct copied_operations { long (*run)(long); };
struct relay_operations { long (*invoke)(long); };
struct copied_operations copied = {target_add};
struct relay_operations relayed = {target_xor};
static __attribute__((noinline)) void copy_forward(const struct copied_operations *src,struct relay_operations *dst) {
    dst->invoke=src->run;
}
static __attribute__((noinline)) void copy_back(struct copied_operations *dst,const struct relay_operations *src) {
    dst->run=src->invoke;
}
__attribute__((noinline)) const struct copied_operations *get_copied_operations(unsigned which) {
    copied.run=which==2 ? 0 : which ? target_xor : target_add;
    copy_forward(&copied,&relayed);
    copy_back(&copied,&relayed);
    return &copied;
}
__attribute__((noinline)) long copy_ops_caller(const struct copied_operations *ops,long x) {
    return ops->run ? ops->run(x)*3 : -99;
}
/* Only this object supplies the copy, despite another object's same field. */
struct object_methods { long (*run)(long); };
struct object_destination { long (*invoke)(long); };
struct object_methods object_add={target_add},object_xor={target_xor};
struct object_destination object_result={target_add};
static __attribute__((noinline)) void copy_object(const struct object_methods *src,
                                                 struct object_destination *dst) {
    dst->invoke=src->run;
}
__attribute__((noinline)) long object_copy_caller(long x) {
    copy_object(&object_add,&object_result);
    return object_result.invoke(x)*3;
}
struct one_operation { long (*run)(long); };
const struct one_operation one = {target_add};
long singleton_caller(const struct one_operation *ops,long x) { return ops->run(x); }
/* Equal source prototypes do not merge distinct fields. */
struct unrelated_operation { long (*run)(long); };
long unrelated_target(long x) { return x - 19; }
const struct unrelated_operation unrelated = {unrelated_target};
/* Read-only pointer-array slots have their own source BTF prototype. */
static long (*const callback_table[])(long) = {target_add,target_xor,target_add};
long table_caller(unsigned index,long x) { return callback_table[index%3](x); }
