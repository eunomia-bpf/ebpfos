// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Address-only forwarding: the existing native prototype owns the object type.
struct task_struct;
typedef unsigned short umode_t;
typedef struct { unsigned int val; } kuid_t;
typedef struct { unsigned int val; } kgid_t;
extern void task_dump_owner(struct task_struct *, umode_t, kuid_t *, kgid_t *);
struct FixtureContext {unsigned long input;};
__attribute__((noinline)) unsigned long owner_forward(struct task_struct *task, unsigned long input)
{
 kuid_t uid={0}; kgid_t gid={0};
 task_dump_owner(task, 0, &uid, &gid);
 return input ^ ((unsigned long)uid.val << 32) ^ gid.val;
}
#ifdef TRUSTED_UNTRUSTED_CALLER
__attribute__((noinline)) unsigned long untrusted_forward(
 struct task_struct *task __attribute__((btf_decl_tag("arg:untrusted"))), unsigned long input)
{
 return owner_forward(task,input);
}
#endif
__attribute__((section("syscall"),used)) int trusted_entry(struct FixtureContext *ctx)
{
#ifdef TRUSTED_INVALID_ADDRESS
 struct task_struct *task=(struct task_struct *)(unsigned long)TRUSTED_INVALID_ADDRESS;
#else
 struct task_struct *task=((struct task_struct *(*)(void))(unsigned long)158)();
#endif
#ifdef TRUSTED_UNTRUSTED_CALLER
 return untrusted_forward(task,ctx->input);
#else
 return owner_forward(task,ctx->input);
#endif
}
char trusted_license[] __attribute__((section("license"),used))="GPL";
