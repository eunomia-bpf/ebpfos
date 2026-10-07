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
struct one_operation { long (*run)(long); };
const struct one_operation one = {target_add};
long singleton_caller(const struct one_operation *ops,long x) { return ops->run(x); }
/* Equal source prototypes do not merge distinct fields. */
struct unrelated_operation { long (*run)(long); };
long unrelated_target(long x) { return x - 19; }
const struct unrelated_operation unrelated = {unrelated_target};
