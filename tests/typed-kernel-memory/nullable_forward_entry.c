// SPDX-License-Identifier: GPL-2.0-only OR MIT
struct task_struct;
typedef unsigned short umode_t;
typedef struct { unsigned int val; } kuid_t;
typedef struct { unsigned int val; } kgid_t;
extern void task_dump_owner(struct task_struct *,umode_t,kuid_t *,kgid_t *);
struct NullableContext {unsigned long input,present;};
__attribute__((noinline)) unsigned long nullable_owner(struct task_struct *task,unsigned long input)
{
#ifdef NULLABLE_SAVED_ADDRESS
 struct task_struct *volatile saved=task;
#endif
 if(!task)return input^0x51;
 kuid_t uid={0};kgid_t gid={0};task_dump_owner(task,0,&uid,&gid);
 return input^((unsigned long)uid.val<<32)^gid.val;
}
__attribute__((noinline)) unsigned long nullable_outer(struct task_struct *task,unsigned long input)
{return nullable_owner(task,input);}
__attribute__((section("syscall"),used)) int nullable_entry(struct NullableContext *ctx)
{
#ifdef NULLABLE_BAD_SCALAR
 struct task_struct *task=(struct task_struct *)7;
#else
 struct task_struct *task=((struct task_struct *(*)(void))(unsigned long)158)();
#endif
 return nullable_outer((ctx->present&1) ? task : (struct task_struct *)0,ctx->input);
}
char nullable_license[] __attribute__((section("license"),used))="GPL";
