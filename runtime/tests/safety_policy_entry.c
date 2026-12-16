// SPDX-License-Identifier: GPL-2.0-only
/* Safety-policy profile fixtures: B1 sleepable calls, B2 lock pairing and
 * B3 allowlisted field writes, loaded under both admission profiles.
 */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>

/* Real vmlinux functions, none registered as a kfunc: the component program
 * reaches them as native calls, and the safe policy's B1/B2 checks read their
 * names and decl tags from the vmlinux BTF the verifier already holds. */
/* A native call's pointer arguments resolve their BTF ids in the BTF that
 * registered the callee, so the fixture declares the lock handle as a plain
 * word: the B2 pairing check keys on the callee's kernel symbol name and
 * never inspects the argument shape. */
extern signed long schedule_timeout(signed long timeout) __ksym;
extern void console_lock(void) __ksym;
extern void console_unlock(void) __ksym;
struct task_struct;
/* bpf_get_current_task_btf() is the stock helper: a trusted vmlinux
 * PTR_TO_BTF_ID. */
/* struct task_struct stays opaque here; the pid field's offset (1104, size 4)
 * matches the vmlinux BTF row the component.write tag resolves to. */
#define TASK_PID_OFFSET 1104

#define WRITE_TASK_PID(task) do { \
 __u32 *pid = (__u32 *)((char *)(task) + TASK_PID_OFFSET); \
 *pid = 1; \
} while (0)

#if CASE == 0
/* B1 negative: a sleepable-tagged native call in a non-sleepable program. */
SEC("kprobe/finish_task_switch") int policy_b1(void *ctx)
{
 return schedule_timeout(1) < 0;
}
#elif CASE == 1
/* B1 positive: the same call in a sleepable program. */
SEC("syscall") int policy_b1_sleep(void *ctx)
{
 return schedule_timeout(1) < 0;
}
#elif CASE == 2 || CASE == 56
/* B2 cases run as sleepable syscall programs: console_lock is a
 * mutex (fn:sleepable), so B1 admits it only in a sleepable
 * program, and B2's pairing checks are what the cases exercise. */
SEC("syscall") int policy_b2_pair(void *ctx)
{
 typeof(&console_lock) lock = console_lock;
 typeof(&console_unlock) unlock = console_unlock;
#if CASE == 56
 asm volatile("" : "+r"(lock), "+r"(unlock));
#endif
 lock();
 unlock();
 return 0;
}
#elif CASE == 3
/* B2 negative: a second acquire of the same lock. */
SEC("syscall") int policy_b2_double(void *ctx)
{
 console_lock();
 console_lock();
 console_unlock();
 return 0;
}
#elif CASE == 4
/* B2 negative: an unmatched release. */
SEC("syscall") int policy_b2_unlock(void *ctx)
{
 console_unlock();
 return 0;
}
#elif CASE == 5
/* B2 negative: a lock held at exit. */
SEC("syscall") int policy_b2_leak(void *ctx)
{
 console_lock();
 return 0;
}
#elif CASE == 6
/* B2 negative: any other call while the lock is held. */
SEC("syscall") int policy_b2_held(void *ctx)
{
 console_lock();
 bpf_get_current_task_btf();
 console_unlock();
 return 0;
}
#elif CASE == 28 || CASE == 29
/* Both entries guard the same read through an untrusted parent pointer. */
struct task_struct {
 struct task_struct *real_parent;
 int pid;
} __attribute__((preserve_access_index));

#if CASE == 29
__attribute__((btf_decl_tag(READ_TAG)))
#endif
SEC("kprobe/finish_task_switch") int policy_read(void *ctx)
{
 struct task_struct *parent = bpf_get_current_task_btf()->real_parent;

 if (!parent)
  return 0;
 return parent->pid;
}
#elif CASE >= 30 && CASE <= 37
/* Both callers pass a valid pointer. The global body must still check
 * its nullable argument, even when the object type is trusted.
 */
#if CASE >= 34
struct task_struct {
 int pid;
} __attribute__((preserve_access_index));
#endif

#if CASE == 31 || CASE == 35
__attribute__((btf_decl_tag("caller-validated")))
#elif CASE == 32 || CASE == 36
__attribute__((btf_decl_tag(READ_TAG)))
#endif
#if CASE >= 34
__noinline int read_optional(struct task_struct *ptr __arg_trusted __arg_nullable)
#else
__noinline int read_optional(__u32 *ptr)
#endif
{
#if CASE == 33 || CASE == 37
 if (!ptr)
  return 0;
#endif
#if CASE >= 34
 return ptr->pid;
#else
 return *ptr;
#endif
}

SEC("kprobe/finish_task_switch") int policy_optional(void *ctx)
{
#if CASE >= 34
 return read_optional(bpf_get_current_task_btf());
#else
 __u32 value = 1;

 return read_optional(&value);
#endif
}
#elif CASE == 21
/* Walking real_parent outside RCU does not preserve the helper's trust. */
struct task_struct {
 struct task_struct *real_parent;
} __attribute__((preserve_access_index));
__attribute__((btf_decl_tag("component.write/init_task/pid")))
SEC("kprobe/finish_task_switch") int policy_b3_walk(void *ctx)
{
 struct task_struct *parent = bpf_get_current_task_btf()->real_parent;
 if (parent)
  WRITE_TASK_PID(parent);
 return 0;
}
#elif CASE == 20
/* A request on the entry does not transfer to a separately checked callee. */
__noinline int policy_b3_writer(void)
{
 WRITE_TASK_PID(bpf_get_current_task_btf());
 return 0;
}
__attribute__((btf_decl_tag("component.write/init_task/pid")))
__attribute__((btf_decl_tag("caller-validated")))
SEC("kprobe/finish_task_switch") int policy_b3_owner(void *ctx)
{
 return policy_b3_writer();
}
#elif CASE == 39
/* Never executed. The resident parameter varies, the requested self-store does not. */
#define WRITER_SECTION(name) "component/" #name
#define WRITER_SECTION_EXPAND(name) WRITER_SECTION(name)
struct task_struct { int pid; } __attribute__((preserve_access_index));
__attribute__((btf_decl_tag("component.write/init_task/pid")))
__attribute__((btf_decl_tag("bpf:stack-args:0:0:0:8")))
SEC(WRITER_SECTION_EXPAND(ENTRY_TARGET)) int ENTRY_TARGET(struct task_struct *p __arg_trusted)
{
 volatile int *pid = &p->pid;
 *pid = *pid;
 return 0;
}
#elif CASE == 41 || CASE == 42
/* The resident TCP state is unsigned. Keep the same word move in both bodies. */
struct sock { } __attribute__((preserve_access_index));
__attribute__((btf_decl_tag("bpf:stack-args:0:0:0:8")))
SEC("component/tcp_set_ca_state")
int state_word(struct sock *sk __arg_trusted, STATE_TYPE state)
{
 return state;
}
#elif CASE == 43
__attribute__((btf_decl_tag("bpf:stack-args:0:0:0:8")))
SEC("component/sched_clock_cpu") __u64 clock_index(__u8 cpu)
{
 return cpu;
}
#elif CASE == 40
/* Even an in-bounds read cannot justify an oversized entry window. */
struct window { __u64 words[16]; };
__attribute__((btf_decl_tag("bpf:stack-args:0:0:0:8")))
SEC("component/ext4_buffer_uptodate") int entry_window(struct window *p __arg_nonnull)
{
 return p->words[0] != 0;
}
#elif CASE == 7
/* B3 negative: a shared vmlinux field write without an allowlist row. */
SEC("kprobe/finish_task_switch") int policy_b3_write(void *ctx)
{
 WRITE_TASK_PID(bpf_get_current_task_btf());
 return 0;
}
#elif CASE == 8 || CASE == 38
/* This request requires a matching operator grant. Load only. */
__attribute__((btf_decl_tag("component.write/init_task/pid")))
SEC("kprobe/finish_task_switch") int policy_b3_allowed(void *ctx)
{
#if CASE == 38
 __u32 *pid = (__u32 *)((char *)bpf_get_current_task_btf() + TASK_PID_OFFSET);
 return __sync_val_compare_and_swap(pid, 0, 1);
#else
 WRITE_TASK_PID(bpf_get_current_task_btf());
 return 0;
#endif
}
#elif CASE == 9
/* Control: the identical write program under livepatch loads unchanged. */
SEC("kprobe/finish_task_switch") int policy_b3_livepatch(void *ctx)
{
 WRITE_TASK_PID(bpf_get_current_task_btf());
 return 0;
}
#elif CASE == 10 || CASE == 11 || CASE == 12
/* Keep a real subprogram edge. Only the component wrapper varies its tag.
 * The base kernel owns schedule_timeout's sleepability. */
#if CASE == 10
__attribute__((btf_decl_tag("fn:sleepable")))
#endif
static __noinline int wait_once(void)
{
 return schedule_timeout(1) < 0;
}
#if CASE == 12
SEC("syscall")
#else
SEC("kprobe/finish_task_switch")
#endif
int policy_wait(void *ctx)
{
 return wait_once();
}
#elif CASE >= 25 && CASE <= 27
/* The caller always supplies a writable word. Only the callee's declared
 * permission distinguishes the two otherwise identical store programs.
 */
#if CASE == 27
#define WORD_ACCESS
#else
#define WORD_ACCESS __attribute__((btf_decl_tag("arg:readonly")))
#endif
__noinline int access_word(__u64 *word __arg_nonnull WORD_ACCESS)
{
 __u64 previous = *word;

#if CASE != 25
 *word = previous + 1;
#endif
 return previous;
}

SEC("syscall") int policy_word(void *ctx)
{
 __u64 value = 0;

 return access_word(&value);
}
#elif CASE == 13 || CASE == 14
/* A failed operation must drop the lock just like the success path. */
SEC("syscall") int policy_cleanup(void *ctx)
{
 int failed = bpf_get_prandom_u32() & 1;

 console_lock();
 if (failed) {
#if CASE == 14
  console_unlock();
#endif
  return -1;
 }
 console_unlock();
 return 0;
}
#elif CASE >= 15 && CASE <= 17
/* The stock RCU kfunc checks apply to both profiles. */
extern void bpf_rcu_read_lock(void) __ksym;
extern void bpf_rcu_read_unlock(void) __ksym;

SEC("syscall") int policy_rcu(void *ctx)
{
#if CASE != 16
 bpf_rcu_read_lock();
#endif
#if CASE != 17
 bpf_rcu_read_unlock();
#endif
 return 0;
}
#elif CASE >= 22 && CASE <= 24
/* A packed parent link is an integer field even in a trusted node.
 * Reading the color needs no additional pointer contract.
 */
struct rb_node {
 unsigned long __rb_parent_color;
} __attribute__((preserve_access_index));

#if CASE == 24
__attribute__((btf_decl_tag("caller-validated")))
#endif
SEC("component.s/node_color")
__attribute__((btf_decl_tag("bpf:stack-args:0:0:0:8")))
int node_color(struct rb_node *node __arg_trusted)
{
 unsigned long link = node->__rb_parent_color;

#if CASE != 22
 struct rb_node *parent = (struct rb_node *)(link & ~3UL);

 if (!parent)
  return 0;
 link = parent->__rb_parent_color;
#endif
 return link & 1;
}
#elif CASE == 18
/* A declaration for a different field cannot authorize the pid write. */
__attribute__((btf_decl_tag("component.write/init_task/tgid")))
SEC("kprobe/finish_task_switch") int policy_b3_other(void *ctx)
{
 WRITE_TASK_PID(bpf_get_current_task_btf());
 return 0;
}
#elif CASE == 50 || CASE == 52
extern unsigned int get_random_u32(void) __ksym;
SEC("kprobe/finish_task_switch") int policy_external(void *ctx)
{
 typeof(&get_random_u32) target = get_random_u32;
#if CASE == 52
 asm volatile("" : "+r"(target));
#endif
 return target();
}
#elif CASE == 53 || CASE == 54
/* Same resident provider and arguments, different program permission. */
extern long copy_from_kernel_nofault(void *, const void *, unsigned long) __ksym;
#if CASE == 53
SEC("syscall")
#else
SEC("kprobe/finish_task_switch")
#endif
int policy_provider(void *ctx)
{
 __u64 value = 0;
 typeof(&copy_from_kernel_nofault) copy = copy_from_kernel_nofault;
 asm volatile("" : "+r"(copy));
 return copy(&value, 0, sizeof(value)) ? 0 : (int)value;
}
#elif CASE == 55
SEC("kprobe/finish_task_switch") int policy_indirect_sleep(void *ctx)
{
 typeof(&schedule_timeout) target = schedule_timeout;
 asm volatile("" : "+r"(target));
 return target(1) < 0;
}
#elif CASE == 51
struct {
 __uint(type, BPF_MAP_TYPE_PROG_ARRAY);
 __uint(max_entries, 1);
 __type(key, __u32);
 __type(value, __u32);
} targets SEC(".maps");
SEC("kprobe/finish_task_switch") int policy_tail(void *ctx)
{
 bpf_tail_call(ctx, &targets, 0);
 return 0;
}
#else
#error Unknown safety policy fixture
#endif
char LICENSE[] SEC("license") = "GPL";
