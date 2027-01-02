// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <asm/types.h>
typedef __u16 __be16;
typedef __u32 __be32;
typedef __u32 __wsum;
#include <bpf/bpf_helpers.h>
enum module_state { MODULE_STATE_LIVE };
struct module { enum module_state state; } __attribute__((preserve_access_index));
struct cell_record { unsigned long value; struct cell_record *next; };
extern struct cell_record *cell_head __ksym;
extern struct cell_record *cell_null __ksym;
extern struct cell_record *cell_invalid __ksym;
extern struct cell_record *cell_array[2][2] __ksym;
extern unsigned long *cell_number __ksym;
extern void *cell_void __ksym;
extern struct cell_record *cell_cpu_head __ksym;
extern int (*cell_fn)(void) __ksym;
extern int (*cell_fn_null)(void) __ksym;
extern struct cell_record *cell_user __ksym;
extern struct cell_record *cell_percpu_target __ksym;
extern struct module *cell_module __ksym;
#if CASE == 18
__attribute__((noinline)) int need_trust(struct module *p __attribute__((btf_decl_tag("arg:trusted")))) {return p->state+17;}
#endif
char LICENSE[] SEC("license")="GPL";
SEC("syscall") int check(unsigned long *ctx)
{
#if CASE == 0
 struct cell_record *p=cell_head;if(!p)return 0;return p->value;
#elif CASE == 1
 struct cell_record *p=cell_null;if(!p)return 0;return p->value;
#elif CASE == 2
 struct cell_record *p=cell_invalid;if(!p)return 99;return p->value;
#elif CASE == 3
 struct cell_record *p=cell_array[*ctx&1][(*ctx>>1)&1];if(!p)return 0;return p->value;
#elif CASE == 4
 unsigned long *p=cell_number;return *p;
#elif CASE == 5
 unsigned long *p=cell_void;return *p;
#elif CASE == 6
 struct cell_record **slot=bpf_per_cpu_ptr(&cell_cpu_head,bpf_get_smp_processor_id());
 if(!slot)return 0;struct cell_record *p=*slot;if(!p)return 0;return p->value;
#elif CASE == 7
 struct cell_record *p=cell_head;if(!p)return 0;struct cell_record *q=p->next;if(!q)return 0;return q->value;
#elif CASE == 8
 struct cell_record *p=cell_head;if(!p)return 0;p->value=99;return 0;
#elif CASE == 9
 cell_head=(void *)1;return 0;
#elif CASE == 10
 unsigned long bits=*(volatile unsigned int *)&cell_head;return ((struct cell_record *)bits)->value;
#elif CASE == 11
 return cell_head->value;
#elif CASE == 12
 unsigned long bits=*(volatile unsigned int *)&cell_head;return bits!=0;
#elif CASE == 13
 struct cell_record *p=cell_array[*ctx][0];if(!p)return 0;return p->value;
#elif CASE == 14
 return cell_fn!=0;
#elif CASE == 15
 return cell_fn_null!=0;
#elif CASE == 16
 struct cell_record *p=cell_user;if(!p)return 0;return p->value;
#elif CASE == 17
 struct cell_record *p=cell_percpu_target;if(!p)return 0;return p->value;
#elif CASE == 18
 struct module *p=cell_module;if(!p)return 0;return need_trust(p);
#elif CASE == 19
 struct module *p=cell_module;if(!p)return 0;return p->state+17;
#endif
}
