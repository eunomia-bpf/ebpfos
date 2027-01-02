// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/btf.h>
#include <linux/module.h>

/* No function below declares a native memory-interface tag. The ordinary
 * native compiler derives it from each complete eligible definition. */
struct native_memory_pair { unsigned long first, second; };
struct native_memory_node { struct native_memory_node *next; };
extern unsigned long native_memory_unknown(const unsigned long *p);
__bpf_kfunc unsigned long native_memory_scalar(unsigned long x) { return x * 17 + 3; }
__bpf_kfunc unsigned long native_memory_word(const unsigned long *p) { return *p; }
__bpf_kfunc unsigned long native_memory_record(const struct native_memory_pair *p) { return p->second; }
__bpf_kfunc unsigned long native_memory_byte(const unsigned char *p) { return p[0]; }
__bpf_kfunc unsigned long native_memory_oversized(const unsigned char *p) { return p[1]; }
__bpf_kfunc unsigned long native_memory_variable(const unsigned char *p, unsigned long n) { return p[n]; }
__bpf_kfunc void native_memory_write(unsigned long *p, unsigned long x) { *p = x; }
__bpf_kfunc unsigned long native_memory_atomic(const unsigned long *p) { return __atomic_load_n(p, __ATOMIC_ACQUIRE); }
__bpf_kfunc unsigned long native_memory_pointer(const struct native_memory_node *p) { return p->next != NULL; }
__bpf_kfunc unsigned long native_memory_forward(const unsigned long *p) { return native_memory_unknown(p); }
__bpf_kfunc unsigned long native_memory_protocol(unsigned long x)
 __attribute__((btf_decl_tag("provider_protocol")));
__bpf_kfunc unsigned long native_memory_protocol(unsigned long x) { return x + 1; }
__bpf_kfunc unsigned long native_memory_parameter(const unsigned long *p
 __attribute__((btf_decl_tag("arg:untrusted")))) { return *p; }
__bpf_kfunc unsigned long native_memory_user(const unsigned long
 __attribute__((btf_type_tag("user"))) *p) { return *p; }
__bpf_kfunc unsigned long native_memory_size_role(const unsigned long *p,
 unsigned long count__sz) { return *p; }
static const unsigned char bounded_values[8] = {3, 5, 7, 11, 13, 17, 19, 23};
__bpf_kfunc __attribute__((btf_decl_tag("native:memory_contract")))
unsigned long native_memory_limited(unsigned long value
 __attribute__((btf_decl_tag("arg:max:7")))) { return bounded_values[value]; }
static const unsigned long ignored_value = 43;
__bpf_kfunc unsigned long native_memory_ignored(void *unused)
{ return native_memory_unknown(&ignored_value); }
__bpf_kfunc unsigned long native_memory_unused_global(void *unused)
{ return READ_ONCE(ignored_value); }
__bpf_kfunc unsigned long native_memory_mixed(const unsigned long *p, void *unused)
{ return *p; }
__bpf_kfunc unsigned long native_memory_opaque_asm(void *unused)
{
 unsigned long value;
 asm volatile("movq (%%rdi), %0" : "=r"(value) : : "memory");
 return value;
}
/* Source-call composition uses the same definitions, without registrations or
 * hand-written provider tags. Keep calls visible through Native optimization. */
__bpf_kfunc unsigned long native_memory_chain(const struct native_memory_pair *p)
{ return native_memory_word(&p->second) + 1; }
__bpf_kfunc unsigned long native_memory_nested(const struct native_memory_pair *p)
{ return native_memory_chain(p) + 1; }
__bpf_kfunc unsigned long native_memory_chain_short(const unsigned char *p)
{ return native_memory_word((const unsigned long *)p); }
__bpf_kfunc unsigned long native_memory_chain_past(const struct native_memory_pair *p)
{ return native_memory_word(&p->second + 1); }
__bpf_kfunc unsigned long native_memory_chain_opaque(void *unused)
{ return native_memory_opaque_asm(NULL); }
__bpf_kfunc unsigned long native_memory_chain_unknown(const unsigned long *p)
{ return native_memory_forward(p); }
__attribute__((weak)) __bpf_kfunc unsigned long native_memory_weak(const unsigned long *p)
{ return *p; }
__bpf_kfunc unsigned long native_memory_chain_weak(const unsigned long *p)
{ return native_memory_weak(p); }
static int __init native_memory_init(void) { return 0; }
static void __exit native_memory_exit(void) {}
module_init(native_memory_init);
module_exit(native_memory_exit);
MODULE_LICENSE("GPL");
