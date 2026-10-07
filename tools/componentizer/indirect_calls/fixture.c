/* Source ops tables; the compiler changes calls and stored function values. */
struct operations { long (*run)(long); };
__attribute__((noinline)) long target_add(long x) { return x + 7; }
__attribute__((noinline)) long target_xor(long x) { return x ^ 85; }
const struct operations add_operations = {target_add};
const struct operations xor_operations = {target_xor};
const struct operations null_operations = {0};
__attribute__((noinline)) const struct operations *get_operations(unsigned which) {
    return which == 2 ? &null_operations : which ? &xor_operations : &add_operations;
}
__attribute__((noinline)) long ops_caller(const struct operations *ops,long x) {
    if (!ops->run) return -99;
    return ops->run(x) * 3;
}
struct one_operation { long (*run)(long); };
const struct one_operation one = {target_add};
long singleton_caller(const struct one_operation *ops,long x) { return ops->run(x); }
/* Equal source prototypes do not merge distinct fields. */
struct unrelated_operation { long (*run)(long); };
long unrelated_target(long x) { return x - 19; }
const struct unrelated_operation unrelated = {unrelated_target};
struct mutable_operation { long (*run)(long); };
struct mutable_operation dynamic = {target_add};
void unknown_store(struct mutable_operation *ops,long (*value)(long)) { ops->run = value; }
long open_caller(struct mutable_operation *ops,long x) { return ops->run(x); }
