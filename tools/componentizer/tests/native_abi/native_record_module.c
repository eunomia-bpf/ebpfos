// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>
#include "native_record.h"
extern const char hex_asc[17];
__bpf_kfunc_start_defs();
__bpf_kfunc struct byte_first p_nr_first(word x)
{ const char *p=x&8?0:hex_asc;return (struct byte_first){p?p+(x&1?2:3):0,x*7}; }
static struct byte_first alternate_first(word x) { return p_nr_first(x^NATIVE_RECORD_BIAS); }
__bpf_kfunc struct byte_second p_nr_second(word x)
{ const char *p=x&8?0:hex_asc;return (struct byte_second){x*11,p}; }
static struct byte_second alternate_second(word x) { return p_nr_second(x^NATIVE_RECORD_BIAS); }
__bpf_kfunc struct byte_only p_nr_only(word x)
{ const char *p=x&8?0:hex_asc;return (struct byte_only){p?p+4:0}; }
static struct byte_only alternate_only(word x) { return p_nr_only(x^NATIVE_RECORD_BIAS); }
__bpf_kfunc struct byte_both p_nr_both(word x)
{ const char *p=x&8?0:hex_asc;return (struct byte_both){p?p+1:0,p?p+2:0}; }
static struct byte_both alternate_both(word x) { return p_nr_both(x^NATIVE_RECORD_BIAS); }
__bpf_kfunc struct byte_wide p_nr_wide(word x)
{ const char *p=x&8?0:hex_asc;return (struct byte_wide){p,x*13,(x+1)*17}; }
static struct byte_wide alternate_wide(word x) { return p_nr_wide(x^NATIVE_RECORD_BIAS); }
__bpf_kfunc struct byte_array p_nr_array(word x)
{ const char *p=x&8?0:hex_asc;return (struct byte_array){{p?p+1:0,p?p+2:0,p?p+3:0},x}; }
static struct byte_array alternate_array(word x) { return p_nr_array(x^NATIVE_RECORD_BIAS); }
__bpf_kfunc struct byte_prefix p_nr_prefix(word x)
{ const char *p=x&8?0:hex_asc;return (struct byte_prefix){x*13,p,(x+1)*17}; }
static struct byte_prefix alternate_prefix(word x) { return p_nr_prefix(x^NATIVE_RECORD_BIAS); }
static const struct native_record_ops first={p_nr_first,p_nr_second,p_nr_only,p_nr_both,p_nr_wide,p_nr_array,p_nr_prefix};
static const struct native_record_ops second={alternate_first,alternate_second,alternate_only,alternate_both,alternate_wide,alternate_array,alternate_prefix};
__bpf_kfunc const struct native_record_ops *p_nr_operations(word x) { return x&1?&second:&first; }
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(native_record_ids)
BTF_ID_FLAGS(func,p_nr_first)
BTF_ID_FLAGS(func,p_nr_second)
BTF_ID_FLAGS(func,p_nr_only)
BTF_ID_FLAGS(func,p_nr_both)
BTF_ID_FLAGS(func,p_nr_wide)
BTF_ID_FLAGS(func,p_nr_array)
BTF_ID_FLAGS(func,p_nr_prefix)
BTF_ID_FLAGS(func,p_nr_operations)
BTF_KFUNCS_END(native_record_ids)
static const struct btf_kfunc_id_set record_set={.owner=THIS_MODULE,.set=&native_record_ids};
static int __init record_init(void) { return register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&record_set); }
static void __exit record_exit(void) { }
module_init(record_init);module_exit(record_exit);
MODULE_LICENSE("GPL");
