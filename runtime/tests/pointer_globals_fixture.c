// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/percpu.h>

struct cell_record { unsigned long value; struct cell_record *next; };
static struct cell_record tail = { .value = 23 };
static struct cell_record first = { .value = 17, .next = &tail };
struct cell_record *cell_head = &first;
struct module *cell_module = THIS_MODULE;
struct cell_record *cell_null;
struct cell_record *cell_invalid = (void *)1;
struct cell_record *cell_array[2][2] = {{&first, &tail}, {&tail, &first}};
static unsigned long number = 31;
unsigned long *cell_number = &number;
void *cell_void = &number;
DEFINE_PER_CPU(struct cell_record *, cell_cpu_head);
static int callback(void){return 41;}
int (*cell_fn)(void)=callback;
int (*cell_fn_null)(void);
struct cell_record __attribute__((btf_type_tag("user"))) *cell_user=&first;
struct cell_record __attribute__((btf_type_tag("percpu"))) *cell_percpu_target=&first;
static int __init cell_init(void)
{
 int cpu;
 for_each_possible_cpu(cpu)per_cpu(cell_cpu_head,cpu)=&first;
 return 0;
}
static void __exit cell_exit(void){}
module_init(cell_init);
module_exit(cell_exit);
MODULE_LICENSE("GPL");
