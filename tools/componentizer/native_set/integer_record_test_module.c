// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>
#include "integer_record_test.h"

__bpf_kfunc_start_defs();
__bpf_kfunc struct record_byte record_byte(unsigned long x) { return (struct record_byte){x ^ 0x95}; }
__bpf_kfunc struct record_half record_half(unsigned long x) { return (struct record_half){x ^ 0xa593}; }
__bpf_kfunc struct record_word record_word(unsigned long x) { return (struct record_word){x ^ 0xa5931234}; }
__bpf_kfunc struct record_full record_full(unsigned long x) { return (struct record_full){x ^ 0xa5931234efab9876UL}; }
__bpf_kfunc struct record_bool record_bool(unsigned long x) { return (struct record_bool){(x & 7) == 3}; }
__bpf_kfunc struct record_nested record_nested(unsigned long x) { return (struct record_nested){{x}, x >> 32}; }
__bpf_kfunc struct record_array record_array(unsigned long x)
{
	struct record_array out;
	for (unsigned i = 0; i < 8; ++i) out.value[i] = x >> (i * 8);
	return out;
}
static struct record_pointer record_pointer(void) { return (struct record_pointer){NULL}; }
static const struct record_ops record_operations = { .full = record_full, .pointer = record_pointer };
__bpf_kfunc const struct record_ops *record_ops_get(void) { return &record_operations; }
__bpf_kfunc unsigned long record_consume(struct record_bool value) { return value.value; }
__bpf_kfunc unsigned long record_oracle(unsigned long x)
{
	return (unsigned char)(x ^ 0x95) + (unsigned short)(x ^ 0xa593) +
		(unsigned)(x ^ 0xa5931234) + (x ^ 0xa5931234efab9876UL) +
		((x & 7) == 3) + (unsigned short)x + (unsigned short)(x >> 32) +
		(unsigned char)x + (unsigned char)(x >> 56);
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(record_ids)
BTF_ID_FLAGS(func, record_byte)
BTF_ID_FLAGS(func, record_half)
BTF_ID_FLAGS(func, record_word)
BTF_ID_FLAGS(func, record_full)
BTF_ID_FLAGS(func, record_bool)
BTF_ID_FLAGS(func, record_nested)
BTF_ID_FLAGS(func, record_array)
BTF_ID_FLAGS(func, record_oracle)
BTF_ID_FLAGS(func, record_ops_get)
BTF_ID_FLAGS(func, record_consume)
BTF_KFUNCS_END(record_ids)
static const struct btf_kfunc_id_set record_set = { .owner = THIS_MODULE, .set = &record_ids };
static int __init record_init(void) { return register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL, &record_set); }
static void __exit record_exit(void) {}
module_init(record_init);
module_exit(record_exit);
MODULE_LICENSE("GPL");
