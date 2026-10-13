/* Source ops tables; the compiler changes calls and stored function values. */
struct operations { long (*run)(long); };
__attribute__((noinline)) long target_add(long x) { return x + 7; }
__attribute__((noinline)) long target_xor(long x) { return x ^ 85; }
const struct operations add_operations = {target_add};
const struct operations xor_operations = {target_xor};
const struct operations null_operations = {0};
/* A closed callback still uses all five BPF argument registers. */
struct five_operations { long (*run)(long,long,long,long,long); };
__attribute__((noinline)) long five_target_add(long a,long b,long c,long d,long e) {
    return a + 3*b + 5*c + 7*d + 11*e;
}
__attribute__((noinline)) long five_target_xor(long a,long b,long c,long d,long e) {
    return a ^ (3*b) ^ (5*c) ^ (7*d) ^ (11*e);
}
const struct five_operations five_add = {five_target_add}, five_xor = {five_target_xor}, five_null = {0};
static unsigned five_evaluations;
static __attribute__((noinline)) long five_argument(long value) {
    ++five_evaluations;
    return value;
}
__attribute__((noinline)) const struct five_operations *get_five_operations(unsigned which) {
    return which==2 ? &five_null : which ? &five_xor : &five_add;
}
__attribute__((noinline)) long five_ops_caller(const struct five_operations *ops,long x) {
    five_evaluations=0;
    if(!ops->run)return -99;
    long result=ops->run(five_argument(x),five_argument(x+1),five_argument(x+2),
                         five_argument(x+3),five_argument(x+4));
    return result + 100000*five_evaluations;
}
/* Private scalar state does not share storage with an ops-table method. */
static long private_counter;
void private_count(long x) { __builtin_assume(x>=0); private_counter+=x; }
long private_count_read(void) { return private_counter; }
void compiler_barrier(void) { __asm__ volatile("" ::: "memory"); }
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
/* Source casts at the same address survive only in debug values with opaque IR pointers. */
__attribute__((noinline)) long erased_ops_caller(void *data,long x) {
    const struct operations *ops=data;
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
/* Preserve a real getter in source IR to exercise immutable object flow. */
__attribute__((noinline,optnone)) const struct operations *get_fixed_operations(void) {
    return &add_operations;
}
__attribute__((noinline)) long immutable_ops_caller(long x) {
    return get_fixed_operations()->run(x)*3;
}
/* Equal source prototypes do not merge distinct fields. */
struct unrelated_operation { long (*run)(long); };
long unrelated_target(long x) { return x - 19; }
const struct unrelated_operation unrelated = {unrelated_target};
/* Read-only pointer-array slots have their own source BTF prototype. */
static long (*const callback_table[])(long) = {target_add,target_xor,target_add};
long table_caller(unsigned index,long x) { return callback_table[index%3](x); }
/* Mutable private storage: its address stays private, all stored values known. */
static long (*callback_slot)(long)=target_add;
static __attribute__((noinline)) void store_slot(long (*value)(long)) {
    callback_slot=value;
}
void update_slot(unsigned which) {
    store_slot(which==2 ? 0 : which ? target_xor : target_add);
}
long slot_caller(long x) { return callback_slot ? callback_slot(x) : -99; }
int slot_is_add(void) { return callback_slot==target_add; }
int slot_compare_loop(unsigned count) {
    long (*saved)(long)=callback_slot;
    int matches=0;
    for(unsigned i=0;i<count;++i) {
        if(i&1)saved=callback_slot;
        matches+=saved==target_add;
        store_slot(i&2 ? target_xor : target_add);
    }
    return matches;
}
int slot_compare_choices(unsigned which) {
    long (*left)(long)=which&1 ? callback_slot : target_xor;
    long (*right)(long)=which&2 ? target_add : target_xor;
    return left==right;
}
static long (*mutable_callback_table[])(long)={target_add,target_xor,target_add};
void update_mutable_table(unsigned index,unsigned which) {
    mutable_callback_table[index%3]=which ? target_xor : target_add;
}
long mutable_table_caller(unsigned index,long x) { return mutable_callback_table[index%3](x); }
/* Type-analysis controls for loop-carried embedded-list callback addresses. */
struct method_links { struct method_links *next, *previous; };
struct linked_methods { long flags; long (*run)(long); struct method_links links; };
struct changing_links { struct method_links *next; struct changing_links *previous; };
struct method_links link_seed;
struct changing_links changing_seed;
struct linked_methods linked_object={0,target_add,{0,0}};
/* Source identities for the compiler's per-CPU selection controls. */
struct cpu_method_storage { long flags; long (*run)(long); struct method_links links; };
struct cpu_method_storage cpu_methods __attribute__((section(".data..percpu"),used))={0,target_xor,{0,0}};
struct cpu_method_storage cpu_methods_known={0,target_add,{0,0}};
long cpu_scalar __attribute__((section(".data..percpu"),used));
struct linked_methods *linked_pointer=&linked_object;
struct other_linked_methods { long flags; long (*run)(long); struct method_links links; };
struct other_linked_methods other_linked_object={0,target_xor,{0,0}};
struct other_linked_methods *other_linked_pointer=&other_linked_object;
long linked_reader(struct method_links *head,long x) {
    long result=0;
    for(struct method_links *entry=head->next; entry!=head; entry=entry->next) {
        struct linked_methods *ops=(void *)((char *)entry-__builtin_offsetof(struct linked_methods,links));
        result+=ops->run(x);
    }
    return result;
}
