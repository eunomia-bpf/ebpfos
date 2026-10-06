// SPDX-License-Identifier: GPL-2.0-only
/* Private timer for public L1 entry; never patches a native function. */
#include <linux/ebpfos.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/filter.h>
#include <linux/ebpfos_entry.h>
#include <linux/ebpfos_typed.h>
#include <linux/slab.h>
#include <linux/sched/task.h>
/* Frozen 71f4446a9 implementation, renamed by the normal C compiler. */
int s_slot_original_call(struct ebpfos_executor_root_slot *, u64,
                         const void *, u32 *);
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/ktime.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/preempt.h>
#include <linux/uaccess.h>
#include "slot-bench.h"
#include "slot-body.h"
#include "executor_root.h"
#include "invocation.h"
#include "step_scope.h"

/* Exercise the actual L1 counter API at boundaries that a practical call
 * workload cannot reach. This binding is private and never published; no
 * live provider's counts, references or retirement state are modified.
 */
static int accounting_limits(void)
{
    struct ebpfos_binding binding = {};
    const u64 entry_max = (1ULL << 47) - 1;
    const u64 sequences[] = {0, 1, entry_max - 1, entry_max};
    u32 retired, sequence, active;
    u32 private_exits = 0;

    if (ebpfos_binding_invocation_enter(NULL) != -EINVAL) return -EUCLEAN;
    for (retired = 0; retired < 2; retired++)
        for (sequence = 0; sequence < ARRAY_SIZE(sequences); sequence++)
            for (active = 0; active <= U16_MAX; active++) {
                u64 entries = sequences[sequence];
                u64 old = ((u64)retired << 63) | (entries << 16) | active;
                int expected = retired ? -ESHUTDOWN :
                    active == U16_MAX || entries == entry_max ? -EOVERFLOW : 0;

                atomic64_set(&binding.invocation_state, old);
                if (ebpfos_binding_invocation_enter(&binding) != expected ||
                    atomic64_read(&binding.invocation_state) !=
                        old + (expected ? 0 : (1ULL << 16) + 1)) return -EUCLEAN;
                if (!expected) {
                    if (ebpfos_binding_active_invocations(&binding) != active + 1 ||
                        ebpfos_binding_invocation_entries(&binding) != entries + 1)
                        return -EUCLEAN;
                    ebpfos_binding_invocation_exit(&binding);
                    if (atomic64_read(&binding.invocation_state) != old + (1ULL << 16))
                        return -EUCLEAN;
                }
                /* The private release must preserve both high fields at
                 * every positive active count, including retired bindings.
                 * No live binding is modified by these synthetic limits.
                 */
                if (active) {
                    atomic64_set(&binding.invocation_state, old);
                    ebpfos_binding_release_invocation(&binding);
                    if (atomic64_read(&binding.invocation_state) != old - 1)
                        return -EUCLEAN;
                    ++private_exits;
                }
                cond_resched();
            }
    atomic64_set(&binding.invocation_state, (entry_max << 16) | U16_MAX);
    ebpfos_binding_retire(&binding, 7);
    if (binding.retired_epoch != 7 ||
        binding.retirement_snapshot != (entry_max << 16 | U16_MAX) ||
        ebpfos_binding_invocation_enter(&binding) != -ESHUTDOWN)
        return -EUCLEAN;
    pr_info("S_SLOT_PRIVATE_EXIT_LIMITS_PASS states=%u entry_field=preserved retirement_bit=preserved active_decrement=1\n",
            private_exits);
    return 0;
}

static atomic_t hold_state = ATOMIC_INIT(0);
static struct ebpfos_executor_root_slot *import_slot;
static atomic64_t import_errors = ATOMIC64_INIT(0);
static struct ebpfos_native_entry *native_entry, *aggregate_entry;
static struct ebpfos_native_entry *pointer_entry;
static struct ebpfos_native_entry *pointer_return_entry;
static unsigned (*native_call)(u64);
struct s_native_pair { u64 a, b; };
struct s_native_packed { u8 tag; u64 value; } __packed;
u64 s_slot_packed_body(u64 prefix, struct s_native_packed payload, u64 suffix);
noinline __used u64 s_slot_packed_body(u64 prefix, struct s_native_packed payload, u64 suffix)
{
    return prefix + payload.value * 3 + payload.tag * 7 + suffix * 11;
}
static u64 (*aggregate_call)(u64, u64, u64, u64, u64, struct s_native_pair, u64);
struct s_native_object { u64 value; };
u64 s_slot_aggregate_pointer_body(struct s_native_pair pair, u64 a, u64 b,
                                 u64 c, u64 d, u64 e, struct s_native_object *object__nullable);
noinline __used u64 s_slot_aggregate_pointer_body(struct s_native_pair pair, u64 a, u64 b,
                                                u64 c, u64 d, u64 e,
                                                struct s_native_object *object__nullable)
{
    return pair.a * 3 + pair.b * 5 + a + b + c + d + e + (object__nullable ? 17 : 0);
}
static u64 (*pointer_call)(struct s_native_object *, s32);
static struct s_native_object *(*pointer_return_call)(struct s_native_object *, s32);
struct task_struct *s_slot_owned_return_body(struct task_struct *task, s32 choose);
noinline struct task_struct *s_slot_owned_return_body(struct task_struct *task, s32 choose)
{
    if (!choose) return NULL;
    return refcount_inc_not_zero(&task->rcu_users) ? task : NULL;
}
struct s_native_object *s_slot_pointer_return_body(struct s_native_object *object__nullable, s32 choose);
noinline struct s_native_object *s_slot_pointer_return_body(struct s_native_object *object__nullable, s32 choose)
{
    return choose ? object__nullable : NULL;
}
u64 s_slot_pointer_body(struct s_native_object *object, s32 tag);
noinline u64 s_slot_pointer_body(struct s_native_object *object, s32 tag)
{
    return object->value + (s64)tag;
}

/* ABI oracles only: these are not Linux function replacements. The product
 * entry has no knowledge of these prototypes or argument/return values.
 */
unsigned s_slot_native_body(u64 seed);
u64 s_slot_zero_body(void);
noinline __used u64 s_slot_zero_body(void)
{
    return (unsigned long)s_slot_zero_body ^ 0xfedcba9812345678ULL;
}
u64 s_slot_aggregate_body(u64 a, u64 b, u64 c, u64 d, u64 e,
                          struct s_native_pair pair, u64 f);
noinline unsigned s_slot_native_body(u64 seed) { return s_slot_mix(seed); }
noinline u64 s_slot_aggregate_body(u64 a, u64 b, u64 c, u64 d, u64 e,
                                  struct s_native_pair pair, u64 f)
{
    return a + b * 3 + c * 5 + d * 7 + e * 11 + pair.a * 13 + pair.b * 17 + f * 19;
}

static struct ebpfos_native_entry *native_prepare(struct ebpfos_executor_root_slot *slot,
                                                 const char *name, u64 role, void *fallback)
{
    struct btf *btf = bpf_get_btf_vmlinux();
    int id;
    if (IS_ERR_OR_NULL(btf)) return ERR_PTR(-ENOENT);
    id = btf_find_by_name_kind(btf, name, BTF_KIND_FUNC);
    if (id < 0) return ERR_PTR(id);
    return ebpfos_component_entry_create(slot, role, btf, id, fallback);
}

static int native_model(unsigned long arg, bool external)
{
    struct s_slot_model info;
    struct btf_func_model model;
    struct btf *btf;
    int id;
    if (copy_from_user(&info, (void __user *)arg, sizeof(info))) return -EFAULT;
    btf = external ? btf_get_by_fd(info.btf_fd) : bpf_get_btf_vmlinux();
    info.name[sizeof(info.name) - 1] = 0;
    if (IS_ERR_OR_NULL(btf)) return -ENOENT;
    id = btf_find_by_name_kind(btf, info.name, BTF_KIND_FUNC);
    info.func_id = id > 0 ? id : 0;
    info.error = id < 0 ? id : ebpfos_component_entry_model(btf, id, &model);
    if (!info.error) {
        info.nr_args = model.nr_args;
        info.ret_size = model.ret_size;
        memcpy(info.arg_size, model.arg_size, sizeof(info.arg_size));
        memcpy(info.arg_flags, model.arg_flags, sizeof(info.arg_flags));
    }
    if (external) btf_put(btf);
    return copy_to_user((void __user *)arg, &info, sizeof(info)) ? -EFAULT : 0;
}

extern void bpf_ebpfos_component_fault(s32 error);
/* Negative entry diagnostics, not a product call route. Both entries have
 * the very same native prototype; only their leased program/backend differs.
 */
static int entry_rejection(unsigned long arg)
{
    struct s_slot_sample sample;
    struct btf *btf = bpf_get_btf_vmlinux();
    struct ebpfos_component_call *parent = NULL, *child = NULL;
    void *parent_entry = NULL, *child_entry = NULL, *image = NULL;
    struct bpf_prog *prog = NULL;
    bool parent_live = false, child_live = false;
    int id, storage, error;

    if (copy_from_user(&sample, (void __user *)arg, sizeof(sample))) return -EFAULT;
    if (sample.mode > 2 || sample.calls != 1) return -EINVAL;
    id = btf_find_by_name_kind(btf, "s_slot_native_body", BTF_KIND_FUNC);
    storage = btf_find_by_name_kind(btf, "ebpfos_component_call", BTF_KIND_STRUCT);
    if (id < 0 || storage < 0) return -ENOENT;
    parent = kzalloc(btf_type_by_id(btf, storage)->size, GFP_KERNEL);
    child = kzalloc(btf_type_by_id(btf, storage)->size, GFP_KERNEL);
    if (!parent || !child) { error = -ENOMEM; goto out; }
    if (sample.mode == 2) {
        prog = bpf_prog_get(sample.result);
        if (IS_ERR(prog)) { error = PTR_ERR(prog); prog = NULL; goto out; }
        if (prog->aux->attach_btf != btf || prog->aux->attach_btf_id != id) {
            error = -EPROTOTYPE;
            goto out;
        }
        /* Deliberately prepare a context entry around a direct export's
         * admission root. Publication does not select this backend for it.
         */
        error = ebpfos_component_context_export(prog, &parent_entry, &image);
        if (error || !parent_entry) { error = error ?: -EPROTOTYPE; goto out; }
    } else {
        error = ebpfos_component_typed_enter(
            ebpfos_executor_root_lookup(S_SLOT_CONTEXT_OBJECT), S_SLOT_ROLE,
            id, parent, &parent_entry);
        if (error) goto out;
        parent_live = true;
    }
    error = ebpfos_component_typed_enter(ebpfos_executor_root_lookup(S_SLOT_OBJECT),
                                         S_SLOT_ROLE, id, child, &child_entry);
    if (error) goto out;
    child_live = true;
    if (sample.mode == 1) bpf_ebpfos_component_fault(-EIO);
    sample.result = ((unsigned (*)(u64))parent_entry)(sample.seed);
    sample.error = ebpfos_component_typed_exit(child);
    child_live = false;
    sample.checksum = 0;
    if (parent_live) {
        sample.checksum = ((unsigned (*)(u64))parent_entry)(sample.seed);
        error = ebpfos_component_typed_exit(parent);
        parent_live = false;
        if (error) goto out;
    }
    error = copy_to_user((void __user *)arg, &sample, sizeof(sample)) ? -EFAULT : 0;
out:
    if (child_live) ebpfos_component_typed_exit(child);
    if (parent_live) ebpfos_component_typed_exit(parent);
    ebpfos_component_context_free(image);
    if (prog) bpf_prog_put(prog);
    kfree(child);
    kfree(parent);
    return error;
}

static int lease_shape_check(unsigned cmd)
{
    struct btf *btf = bpf_get_btf_vmlinux();
    const char *name = cmd == S_SLOT_LEASE_AGGREGATE_CHECK ? "s_slot_aggregate_body" :
        cmd == S_SLOT_LEASE_POINTER_CHECK ? "s_slot_pointer_body" :
        cmd == S_SLOT_LEASE_ZERO_CHECK ? "s_slot_zero_body" : "s_slot_pointer_return_body";
    u64 object_id = S_SLOT_OBJECT + (cmd == S_SLOT_LEASE_AGGREGATE_CHECK ? 0 :
        cmd == S_SLOT_LEASE_POINTER_CHECK ? 3 : cmd == S_SLOT_LEASE_ZERO_CHECK ? 8 : 4);
    struct ebpfos_executor_root_slot *slot = ebpfos_executor_root_lookup(object_id);
    int id = btf_find_by_name_kind(btf, name, BTF_KIND_FUNC);
    int storage = btf_find_by_name_kind(btf, "ebpfos_component_call", BTF_KIND_STRUCT);
    struct ebpfos_component_call *call;
    int error = 0;

    if (id < 0 || storage < 0) return -ENOENT;
    call = kzalloc(btf_type_by_id(btf, storage)->size, GFP_KERNEL);
    if (!call) return -ENOMEM;
    for (unsigned n = 0; n < 1000; n++) {
        u64 a = 0xfedcba9812345678ULL + n;
        struct s_native_pair pair = {a * 13, a * 17};
        struct s_native_object object = {.value = a};
        s32 tag = (s32)n - 500;
        s32 choose = n % 2;
        /* Cross NULL/non-NULL input with both return choices. The suffix
         * on the native parameter is the stock context's nullable contract.
         */
        struct s_native_object *input = n % 4 < 2 ? NULL : &object;
        void *entry;
        bool equal;

        if (cmd == S_SLOT_LEASE_POINTER_RETURN_CHECK || cmd == S_SLOT_LEASE_POINTER_CHECK) {
            u64 rejected_mask = cmd == S_SLOT_LEASE_POINTER_RETURN_CHECK ? 2 : 1;

            /* Scalar bits and the non-null context pointer cannot claim
             * NULL permission, even when a different root permits NULL.
             */
            error = ebpfos_component_typed_enter_args(slot, S_SLOT_ROLE, id, call,
                                                     &entry, rejected_mask);
            if (error != -EINVAL) {
                if (!error) ebpfos_component_typed_exit(call);
                error = -EILSEQ;
                break;
            }
        }
        error = ebpfos_component_typed_enter_args(slot, S_SLOT_ROLE, id, call, &entry,
            cmd == S_SLOT_LEASE_POINTER_RETURN_CHECK && !input ? 1 : 0);
        if (error) break;
        if (cmd == S_SLOT_LEASE_AGGREGATE_CHECK)
            equal = ((u64 (*)(u64, u64, u64, u64, u64, struct s_native_pair, u64))entry)
                (a, a * 3, a * 5, a * 7, a * 11, pair, a * 19) ==
                s_slot_aggregate_body(a, a * 3, a * 5, a * 7, a * 11, pair, a * 19);
        else if (cmd == S_SLOT_LEASE_POINTER_CHECK)
            equal = ((u64 (*)(struct s_native_object *, s32))entry)(&object, tag) ==
                s_slot_pointer_body(&object, tag);
        else if (cmd == S_SLOT_LEASE_ZERO_CHECK)
            equal = ((u64 (*)(void))entry)() == s_slot_zero_body();
        else
            equal = ((struct s_native_object *(*)(struct s_native_object *, s32))entry)(input, choose) ==
                s_slot_pointer_return_body(input, choose);
        error = ebpfos_component_typed_exit(call);
        if (error) break;
        if (!equal) { error = -EILSEQ; break; }
    }
    kfree(call);
    return error;
}

u64 s_slot_nullable_body(struct s_native_object *object, s32 tag);
noinline u64 s_slot_nullable_body(struct s_native_object *object, s32 tag)
{
    return (object ? object->value : 100) + (s64)tag;
}

static int nullable_check(unsigned mode)
{
    struct btf *btf = bpf_get_btf_vmlinux();
    struct ebpfos_executor_root_slot *slot = ebpfos_executor_root_lookup(S_SLOT_OBJECT + 7);
    int id = btf_find_by_name_kind(btf, "s_slot_nullable_body", BTF_KIND_FUNC);
    int storage = btf_find_by_name_kind(btf, "ebpfos_component_call", BTF_KIND_STRUCT);
    struct ebpfos_component_call *call;
    int error = 0;

    if (id < 0 || storage < 0) return -ENOENT;
    call = kzalloc(btf_type_by_id(btf, storage)->size, GFP_KERNEL);
    if (!call) return -ENOMEM;
    for (unsigned n = 0; n < 1000; n++) {
        struct s_native_object object = {.value = 0xfedcba9812345678ULL + n};
        struct s_native_object *input = n % 2 ? &object : NULL;
        u64 null_args = mode == 2 ? 2 : input ? 0 : 1;
        void *entry;

        if (mode == 3 || mode == 5)
            error = ebpfos_component_typed_enter_caller_args(slot, S_SLOT_ROLE, id,
                call, &entry, null_args, mode == 3 ? S_SLOT_OBJECT : S_SLOT_OBJECT ^ (1ULL << 48));
        else
            error = ebpfos_component_typed_enter_args(slot, S_SLOT_ROLE, id, call, &entry, null_args);
        if (mode == 2 || (mode == 1 && !input)) {
            if (error != -EINVAL) {
                if (!error) ebpfos_component_typed_exit(call);
                error = -EILSEQ; break;
            }
            error = 0;
            continue;
        }
        if (error) break;
        u64 actual = ((u64 (*)(struct s_native_object *, s32))entry)(input, (s32)n - 500);
        error = ebpfos_component_typed_exit(call);
        if (mode == 4 || mode == 5) {
            if (error != (mode == 4 ? -ENODATA : -EPROTO)) {
                error = -EILSEQ; break;
            }
            error = 0;
            continue;
        }
        if (error || actual != s_slot_nullable_body(input, (s32)n - 500)) {
            error = error ?: -EILSEQ; break;
        }
    }
    kfree(call);
    return error;
}

static int owned_pointer_check(unsigned mode)
{
    struct btf *btf = bpf_get_btf_vmlinux();
    struct ebpfos_executor_root_slot *slot = ebpfos_executor_root_lookup(S_SLOT_OBJECT + 5);
    int id = btf_find_by_name_kind(btf, "s_slot_owned_return_body", BTF_KIND_FUNC);
    int storage = btf_find_by_name_kind(btf, "ebpfos_component_call", BTF_KIND_STRUCT);
    struct ebpfos_component_call *call;
    int error = 0;

    if (id < 0 || storage < 0) return -ENOENT;
    call = kzalloc(btf_type_by_id(btf, storage)->size, GFP_KERNEL);
    if (!call) return -ENOMEM;
    for (unsigned n = 0; n < (mode == 6 ? 1 : 1000); n++) {
        unsigned before = refcount_read(&current->usage);
        unsigned rcu_before = refcount_read(&current->rcu_users);
        struct task_struct *actual;
        void *entry;
        s32 choose = mode == 6 ? 1 : n % 2;
        unsigned steps = 0;

        error = ebpfos_component_typed_enter(slot, S_SLOT_ROLE, id, call, &entry);
        if (error) break;
        do {
            actual = ((struct task_struct *(*)(struct task_struct *, s32))entry)(current, choose);
            error = ebpfos_component_typed_exit(call);
            ++steps;
        } while (error == 1);
        /* Negative exit owns and releases the result; never dereference,
         * release or replay that abandoned native return value.
         */
        if (mode == 2 || mode == 7 || mode == 8) {
            int expected_error = mode == 7 ? -EPROTO : -EIO;
            if (error != expected_error) {
                pr_err("S_SLOT_OWNED_FAULT_FAIL mode=%u call=%u expected=%d error=%d actual=%px usage_balanced=%u rcu_balanced=%u\n",
                    mode, n, expected_error, error, actual,
                    refcount_read(&current->usage) == before,
                    refcount_read(&current->rcu_users) == rcu_before);
                error = -EILSEQ; break;
            }
            error = 0;
        } else {
            if (error) break;
            struct task_struct *expected = mode == 1 ? NULL :
                s_slot_owned_return_body(current, choose);
            bool equal = actual == expected && !error && steps == (mode == 4 ? 2 : 1);
            if (expected) put_task_struct_rcu_user(expected);
            if (actual) put_task_struct_rcu_user(actual);
            if (!equal) { error = -EILSEQ; break; }
        }
        if (refcount_read(&current->usage) != before ||
            refcount_read(&current->rcu_users) != rcu_before) {
            pr_err("S_SLOT_OWNED_REF_FAIL mode=%u call=%u usage_before=%u usage_after=%u rcu_before=%u rcu_after=%u\n",
                mode, n, before, refcount_read(&current->usage), rcu_before,
                refcount_read(&current->rcu_users));
            error = -EUCLEAN;
            break;
        }
    }
    kfree(call);
    return error;
}

int bpf_ebpfos_function_step_read(void *dst, u32 dst__sz, struct bpf_prog_aux *aux);
void bpf_ebpfos_function_step_save(const void *src, u32 src__sz, struct bpf_prog_aux *aux);

__bpf_kfunc_start_defs();
__bpf_kfunc u64 bpf_s_slot_expected_ip(void)
{
    return (unsigned long)s_slot_native_body;
}
/* Opaque native wrappers exercise transitive use of the step service. */
__bpf_kfunc int bpf_s_slot_step_read(void *dst, u32 dst__sz, struct bpf_prog_aux *aux)
{
    return bpf_ebpfos_function_step_read(dst, dst__sz, aux);
}
__bpf_kfunc void bpf_s_slot_step_save(const void *src, u32 src__sz, struct bpf_prog_aux *aux)
{
    bpf_ebpfos_function_step_save(src, src__sz, aux);
}
__bpf_kfunc void bpf_s_slot_hold(void)
{
    /* Bounded diagnostic hold, released after the control thread observes
     * the operation under test. Host scheduling cannot end the hold early.
     */
    u64 end = ktime_get_ns() + 5000000000ULL;

    atomic_set_release(&hold_state, 1);
    while (atomic_read_acquire(&hold_state) != 3 && ktime_get_ns() < end)
        cpu_relax();
    atomic_set_release(&hold_state,
                       atomic_read_acquire(&hold_state) == 3 ? 2 : 4);
}
/* A typed scalar measurement bridge. The parent is invoked through L1 and
 * keeps RCU across this nested call. No program address is cached here.
 */
__bpf_kfunc u64 bpf_s_slot_import(u64 seed)
{
    struct ebpfos_component_irq_frame frame = {};
    u32 result = 0;
    int error;

    frame.args[0] = seed;
    error = ebpfos_component_call_slot_rcu(READ_ONCE(import_slot), S_SLOT_ROLE,
                                          &frame, &result);
    if (error)
        atomic64_inc(&import_errors);
    return ((u64)(u32)-error << 32) | result;
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(slot_hold_ids)
BTF_ID_FLAGS(func, bpf_s_slot_expected_ip)
BTF_ID_FLAGS(func, bpf_s_slot_hold)
BTF_ID_FLAGS(func, bpf_s_slot_import)
BTF_ID_FLAGS(func, bpf_s_slot_step_read)
BTF_ID_FLAGS(func, bpf_s_slot_step_save)
BTF_KFUNCS_END(slot_hold_ids)
static const struct btf_kfunc_id_set slot_hold_set = {
    .owner = THIS_MODULE, .set = &slot_hold_ids,
};

/* Measure whole pairs in batches: do not put clock reads in each stage of a
 * production call. RCU and a publication-stable binding cover this diagnostic
 * batch; the JIT-only row also keeps the normal stock callbacks around it.
 */
static int slot_stage(struct ebpfos_executor_root_slot *slot,
                      struct s_slot_sample *sample)
{
    struct ebpfos_executor_root_bundle *bundle;
    struct ebpfos_executor_root_role *target;
    struct ebpfos_binding *binding;
    struct ebpfos_executor_root_lease lease = {};
    struct ebpfos_executor_root_role_snapshot snapshot = {};
    struct bpf_tramp_run_ctx run_ctx = {};
    struct ebpfos_step_scope step;
    struct ebpfos_component_irq_frame frame = {};
    u64 start, entered = 0;
    u32 result = 0;
    int error = 0;

    if (!slot || sample->mode > S_SLOT_STAGE_CALLBACKS_DIRECT)
        return -EINVAL;
    frame.args[0] = sample->seed;
    sample->checksum = 0;
    preempt_disable();
    rcu_read_lock();
    bundle = rcu_dereference(slot->active);
    if (!bundle || bundle->role_count != 1 || !bundle->roles[0].entry) {
        error = -ENOENT;
        goto out;
    }
    target = &bundle->roles[0];
    binding = target->binding;
    if (sample->mode == S_SLOT_STAGE_JIT) {
        entered = binding->prog_enter(binding->prog, &run_ctx);
        if (!entered) {
            binding->prog_exit(binding->prog, 0, &run_ctx);
            error = -EBUSY;
            goto out;
        }
    }
    start = ktime_get_ns();
    for (unsigned i = 0; i < sample->calls; i++) {
        switch (sample->mode) {
        case S_SLOT_STAGE_GATE:
            error = ebpfos_executor_root_lease_try_begin_slot_rcu(
                slot, S_SLOT_ROLE, &lease, &snapshot);
            if (!error) ebpfos_executor_root_lease_end(&lease);
            result = snapshot.prog_id;
            break;
        case S_SLOT_STAGE_CALLBACKS: {
            u64 token = binding->prog_enter(binding->prog, &run_ctx);
            binding->prog_exit(binding->prog, token, &run_ctx);
            if (!token) error = -EBUSY;
            result = !!token;
            break;
        }
        case S_SLOT_STAGE_CALLBACKS_DIRECT: {
            /* This batch already owns RCU, as the production direct entry does. */
            u64 token = __bpf_prog_enter_recur_rcu(binding->prog, &run_ctx);
            __bpf_prog_exit_recur_rcu(binding->prog, token, &run_ctx);
            if (!token) error = -EBUSY;
            result = !!token;
            break;
        }
        case S_SLOT_STAGE_ACCOUNTING:
            error = ebpfos_binding_invocation_enter(binding);
            if (!error) ebpfos_binding_release_invocation(binding);
            result = !error;
            break;
        case S_SLOT_STAGE_STEPS:
            ebpfos_step_enter(&step, binding->prog->aux);
            /* Preserve a compiler-visible pending test as in the real entry. */
            barrier();
            result = !READ_ONCE(step.pending);
            ebpfos_step_exit(&step);
            break;
        case S_SLOT_STAGE_JIT:
            result = target->entry(&frame, binding->prog->insnsi);
            break;
        }
        if (error) break;
        sample->checksum += result;
    }
    sample->ns = ktime_get_ns() - start;
    if (entered) binding->prog_exit(binding->prog, entered, &run_ctx);
out:
    rcu_read_unlock();
    preempt_enable();
    sample->result = result;
    sample->error = error;
    return 0;
}

static int slot_scope_info(unsigned long arg)
{
    struct s_slot_scope_info info;
    struct ebpfos_executor_root_slot *slot;
    struct ebpfos_executor_root_bundle *bundle;
    int error = 0;

    if (copy_from_user(&info, (void __user *)arg, sizeof(info)))
        return -EFAULT;
    slot = ebpfos_executor_root_lookup(info.object);
    if (!slot)
        return -ENOENT;
    rcu_read_lock();
    bundle = rcu_dereference(slot->active);
    if (!bundle || bundle->role_count != 1)
        error = -ENOENT;
    else
        info.needs_steps = bundle->roles[0].needs_steps;
    rcu_read_unlock();
    return error ?: (copy_to_user((void __user *)arg, &info, sizeof(info)) ? -EFAULT : 0);
}

static int slot_roles(unsigned long arg)
{
    struct s_slot_roles request;
    struct ebpfos_executor_root_slot *slot;
    struct ebpfos_component_call *call = NULL;
    struct ebpfos_component_irq_frame frame = {};
    u64 start;
    int native_id = 0;

    if (copy_from_user(&request, (void __user *)arg, sizeof(request))) return -EFAULT;
    if (!request.calls || request.calls > 4096 || request.native > 1) return -EINVAL;
    slot = ebpfos_executor_root_lookup(request.object);
    if (request.native) {
        struct btf *btf = bpf_get_btf_vmlinux();
        int call_id = btf_find_by_name_kind(btf, "ebpfos_component_call", BTF_KIND_STRUCT);

        if (call_id < 0) return call_id;
        native_id = btf_find_by_name_kind(btf, "s_slot_native_body", BTF_KIND_FUNC);
        if (native_id < 0) return native_id;
        call = kzalloc(btf_type_by_id(btf, call_id)->size, GFP_KERNEL);
        if (!call) return -ENOMEM;
    }
    frame.args[0] = 0xfedcba9812345678ULL;
    request.checksum = 0;
    request.error = 0;
    preempt_disable();
    start = ktime_get_ns();
    for (unsigned i = 0; i < request.calls; i++) {
        u32 result = 0;

        if (request.native) {
            void *entry = NULL;

            request.error = ebpfos_component_typed_enter(slot, request.role,
                                                        native_id, call, &entry);
            if (request.error) break;
            do {
                result = ((unsigned (*)(u64))entry)(frame.args[0]);
                request.error = ebpfos_component_typed_exit(call);
            } while (request.error == 1);
        } else {
            request.error = ebpfos_component_call_slot(slot, request.role, &frame, &result);
        }
        if (request.error) break;
        request.checksum += result;
    }
    request.ns = ktime_get_ns() - start;
    preempt_enable();
    kfree(call);
    return copy_to_user((void __user *)arg, &request, sizeof(request)) ? -EFAULT : 0;
}

static long slot_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
    struct ebpfos_executor_root_slot *slot;
    struct s_slot_sample sample;
    struct ebpfos_component_irq_frame frame = {};
    u64 epoch, start;
    u32 result = 0;
    unsigned i;
    int error = 0;
    struct ebpfos_component_call *typed_call = NULL;
    int native_id = 0;

    if (cmd == S_SLOT_ACCOUNTING_LIMITS) return accounting_limits();
    if (cmd == S_SLOT_ROLES) return slot_roles(arg);
    if (cmd == S_SLOT_ENTRY_REJECTION) return entry_rejection(arg);
    if (cmd == S_SLOT_NULLABLE_CHECK) {
        if (copy_from_user(&sample, (void __user *)arg, sizeof(sample))) return -EFAULT;
        return nullable_check(sample.mode);
    }

    if (cmd == S_SLOT_OWNED_POINTER_CHECK) {
        if (copy_from_user(&sample, (void __user *)arg, sizeof(sample))) return -EFAULT;
        return owned_pointer_check(sample.mode);
    }

    if (cmd == S_SLOT_LEASE_AGGREGATE_CHECK || cmd == S_SLOT_LEASE_POINTER_CHECK ||
        cmd == S_SLOT_LEASE_POINTER_RETURN_CHECK || cmd == S_SLOT_LEASE_ZERO_CHECK)
        return lease_shape_check(cmd);

    if (cmd == S_SLOT_MODEL || cmd == S_SLOT_MODEL_FROM_BTF)
        return native_model(arg, cmd == S_SLOT_MODEL_FROM_BTF);
    if (cmd == S_SLOT_NATIVE_PREPARE) {
        if (native_entry || aggregate_entry) return -EALREADY;
        slot = ebpfos_executor_root_lookup(S_SLOT_OBJECT);
        native_entry = native_prepare(slot, "s_slot_native_body", S_SLOT_ROLE, s_slot_native_body);
        if (IS_ERR(native_entry)) { error = PTR_ERR(native_entry); native_entry = NULL; return error; }
        native_call = ebpfos_component_entry_address(native_entry);
        aggregate_entry = native_prepare(slot, "s_slot_aggregate_body", S_SLOT_ROLE, s_slot_aggregate_body);
        if (IS_ERR(aggregate_entry)) {
            error = PTR_ERR(aggregate_entry); aggregate_entry = NULL; return error;
        }
        aggregate_call = ebpfos_component_entry_address(aggregate_entry);
        return 0;
    }
    if (cmd == S_SLOT_NATIVE_CHECK) {
        if (!aggregate_call) return -ENOENT;
        for (unsigned n = 0; n < 1000; n++) {
            u64 a = 0xfedcba9812345678ULL + n;
            struct s_native_pair pair = {a * 13, a * 17};
            u64 actual = aggregate_call(a, a * 3, a * 5, a * 7, a * 11, pair, a * 19);
            u64 wanted = s_slot_aggregate_body(a, a * 3, a * 5, a * 7, a * 11, pair, a * 19);
            if (actual != wanted) return -EILSEQ;
        }
        return 0;
    }
    if (cmd == S_SLOT_SCOPE_INFO)
        return slot_scope_info(arg);
    if (cmd == S_SLOT_POINTER_PREPARE) {
        if (pointer_entry) return -EALREADY;
        slot = ebpfos_executor_root_lookup(S_SLOT_OBJECT + 3);
        pointer_entry = native_prepare(slot, "s_slot_pointer_body", S_SLOT_ROLE, s_slot_pointer_body);
        if (IS_ERR(pointer_entry)) { error = PTR_ERR(pointer_entry); pointer_entry = NULL; return error; }
        pointer_call = ebpfos_component_entry_address(pointer_entry);
        return 0;
    }
    if (cmd == S_SLOT_POINTER_RETURN_PREPARE) {
        if (pointer_return_entry) return -EALREADY;
        slot = ebpfos_executor_root_lookup(S_SLOT_OBJECT + 4);
        pointer_return_entry = native_prepare(slot, "s_slot_pointer_return_body",
                                              S_SLOT_ROLE, s_slot_pointer_return_body);
        if (IS_ERR(pointer_return_entry)) {
            error = PTR_ERR(pointer_return_entry); pointer_return_entry = NULL; return error;
        }
        pointer_return_call = ebpfos_component_entry_address(pointer_return_entry);
        return 0;
    }
    if (cmd == S_SLOT_POINTER_RETURN_CHECK) {
        if (!pointer_return_call) return -ENOENT;
        for (unsigned n = 0; n < 1000; n++) {
            struct s_native_object object = {.value = n};
            s32 choose = n % 2;
            struct s_native_object *input = choose ? &object : NULL;
            struct s_native_object *actual = pointer_return_call(input, choose);
            if (actual != s_slot_pointer_return_body(input, choose)) return -EILSEQ;
            if (actual && actual->value != n) return -EILSEQ;
        }
        return 0;
    }
    if (cmd == S_SLOT_POINTER_RETURN_STALE_CHECK) {
        if (!pointer_return_call) return -ENOENT;
        for (unsigned n = 0; n < 1000; n++) {
            struct s_native_object object = {.value = n};
            /* Both results are NULL in the native oracle. The diagnostic
             * provider writes without capture, then captures without write.
             * A prior caller's pointer must never survive into that call.
             */
            if (pointer_return_call(&object, 0) != s_slot_pointer_return_body(&object, 0) ||
                pointer_return_call(NULL, 1) != s_slot_pointer_return_body(NULL, 1))
                return -EILSEQ;
        }
        return 0;
    }
    if (cmd == S_SLOT_POINTER_CHECK) {
        if (!pointer_call) return -ENOENT;
        for (unsigned n = 0; n < 1000; n++) {
            struct s_native_object object = {0xfedcba9812345678ULL + n};
            s32 tag = (s32)n - 500;
            if (pointer_call(&object, tag) != s_slot_pointer_body(&object, tag)) return -EILSEQ;
        }
        return 0;
    }
    if (cmd == S_SLOT_HOLD_STATE) {
        result = atomic_read_acquire(&hold_state);
        return copy_to_user((void __user *)arg, &result, sizeof(result)) ? -EFAULT : 0;
    }
    if (cmd == S_SLOT_HOLD_ARM) {
        if (atomic_read_acquire(&hold_state) == 1) return -EBUSY;
        atomic_set_release(&hold_state, 0);
        return 0;
    }
    if (cmd == S_SLOT_HOLD_RELEASE)
        return atomic_cmpxchg(&hold_state, 1, 3) == 1 ? 0 : -EINVAL;
    if (cmd == S_SLOT_HOLD_GATE) {
        struct s_slot_hold_gate request;

        if (copy_from_user(&request, (void __user *)arg, sizeof(request))) return -EFAULT;
        slot = ebpfos_executor_root_lookup(request.object);
        if (!slot) return -ENOENT;
        request.closed = !!(atomic_long_read_acquire(&slot->gate.state) & EBPFOS_GATE_DRAINING);
        return copy_to_user((void __user *)arg, &request, sizeof(request)) ? -EFAULT : 0;
    }
    if (cmd == S_SLOT_QUIESCE) {
        if (copy_from_user(&epoch, (void __user *)arg, sizeof(epoch)))
            return -EFAULT;
        return ebpfos_executor_root_quiesce(S_SLOT_OBJECT, epoch);
    }
    if (cmd == S_SLOT_RESUME) {
        ebpfos_executor_root_resume(S_SLOT_OBJECT);
        return 0;
    }
    if (cmd != S_SLOT_SAMPLE && cmd != S_SLOT_HOLD && cmd != S_SLOT_STAGE)
        return -ENOTTY;
    if (copy_from_user(&sample, (void __user *)arg, sizeof(sample)))
        return -EFAULT;
    if (!sample.calls || sample.calls > 4096 ||
        (cmd != S_SLOT_STAGE && sample.mode > 9))
        return -EINVAL;
    if (cmd == S_SLOT_STAGE) {
        error = slot_stage(ebpfos_executor_root_lookup(S_SLOT_OBJECT), &sample);
        if (error) return error;
        return copy_to_user((void __user *)arg, &sample, sizeof(sample)) ? -EFAULT : 0;
    }
    if (sample.mode == 7 || sample.mode == 8 || sample.mode == 9) {
        struct btf *btf = bpf_get_btf_vmlinux();
        int call_id = btf_find_by_name_kind(btf, "ebpfos_component_call", BTF_KIND_STRUCT);
        if (call_id < 0) return call_id;
        /* The compiler likewise obtains opaque storage from runtime BTF.
         * This diagnostic allocates once outside the invocation loop.
         */
        typed_call = kzalloc(btf_type_by_id(btf, call_id)->size, GFP_KERNEL);
        if (!typed_call) return -ENOMEM;
        native_id = btf_find_by_name_kind(btf, sample.mode == 8 ?
            "s_slot_pointer_body" : "s_slot_native_body", BTF_KIND_FUNC);
        if (native_id < 0) { kfree(typed_call); return native_id; }
    }
    slot = ebpfos_executor_root_lookup(S_SLOT_OBJECT);
    if (sample.mode == 4 || sample.mode == 5) {
        if (sample.mode == 5)
            slot = ebpfos_executor_root_lookup(S_SLOT_OBJECT + 2);
        WRITE_ONCE(import_slot, slot);
        atomic64_set(&import_errors, 0);
        if (sample.mode == 4)
            slot = ebpfos_executor_root_lookup(S_SLOT_OBJECT + 1);
    }
    frame.args[0] = sample.seed;
    sample.checksum = 0;
    preempt_disable();
    if (sample.mode == 3)
        rcu_read_lock();
    start = ktime_get_ns();
    for (i = 0; i < sample.calls; i++) {
        if (typed_call) {
            void *entry = NULL;
            /* Compare legacy and NULL-aware services on the same bound
             * program. This scalar fixture supplies a zero NULL bitmap.
             */
            if (sample.mode == 9)
                error = ebpfos_component_typed_enter_args(slot, S_SLOT_ROLE, native_id,
                                                         typed_call, &entry, 0);
            else
                error = ebpfos_component_typed_enter(slot, S_SLOT_ROLE, native_id, typed_call, &entry);
            if (error) break;
            do {
                result = ((unsigned (*)(u64))entry)(sample.seed);
                error = ebpfos_component_typed_exit(typed_call);
            } while (error == 1);
        } else if (sample.mode == 6) {
            if (!native_call) { error = -ENOENT; break; }
            result = native_call(sample.seed);
        } else if (sample.mode == 0)
            result = s_slot_mix(sample.seed);
        else if (sample.mode == 1)
            error = s_slot_original_call(slot, S_SLOT_ROLE, &frame, &result);
        else if (sample.mode == 3)
            error = ebpfos_component_call_slot_rcu(slot, S_SLOT_ROLE, &frame, &result);
        else
            error = ebpfos_component_call_slot(slot, S_SLOT_ROLE, &frame, &result);
        if (error)
            break;
        sample.checksum += result;
    }
    sample.ns = ktime_get_ns() - start;
    if (sample.mode == 3)
        rcu_read_unlock();
    preempt_enable();
    kfree(typed_call);
    if (sample.mode == 4 && atomic64_read(&import_errors))
        error = -EIO;
    sample.error = error;
    sample.result = result;
    return copy_to_user((void __user *)arg, &sample, sizeof(sample)) ? -EFAULT : 0;
}
static const struct file_operations slot_fops = {
    .owner = THIS_MODULE, .unlocked_ioctl = slot_ioctl,
};
static struct miscdevice slot_device = {
    .minor = MISC_DYNAMIC_MINOR, .name = "s-direct-slot", .fops = &slot_fops,
};
static int __init slot_init(void)
{
    int error = register_btf_kfunc_id_set(BPF_PROG_TYPE_RAW_TRACEPOINT, &slot_hold_set);
    return error ? error : misc_register(&slot_device);
}
late_initcall(slot_init);
