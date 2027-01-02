// SPDX-License-Identifier: GPL-2.0-only OR MIT
#ifdef BPF_SOURCE
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#define ENTRY SEC("syscall")
#define GETTER __attribute__((noinline))
#else
#include <linux/module.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#define ENTRY static __attribute__((__used__,__noinline__))
#define GETTER __bpf_kfunc
#endif
struct ranged_native { unsigned int limit; };
static const struct ranged_native source_object = {7};
static const struct ranged_native * const source_pointer = &source_object;
const struct ranged_native *bpf_field_fixture_get(void);
GETTER const struct ranged_native *bpf_field_fixture_get(void)
{
 return *(const struct ranged_native * const volatile *)&source_pointer;
}
ENTRY int control(void)
{
 const struct ranged_native *p=bpf_field_fixture_get();
 volatile unsigned int local[8]={0};
 unsigned int n=*(const volatile unsigned int *)&p->limit;
 unsigned int result=local[n];
#pragma clang loop unroll(disable)
 for (unsigned int i=0;i<n;i++)
  result+=*(const volatile unsigned int *)&p->limit;
 return result;
}
#ifdef BPF_SOURCE
char LICENSE[] SEC("license")="GPL";
#else
BTF_KFUNCS_START(field_fixture_ids)
BTF_ID_FLAGS(func,bpf_field_fixture_get)
BTF_KFUNCS_END(field_fixture_ids)
static const struct btf_kfunc_id_set field_fixture_set={.owner=THIS_MODULE,.set=&field_fixture_ids};
static unsigned int native_result;
module_param(native_result,uint,0444);
static int __init field_fixture_init(void)
{
 native_result=control();
 return register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&field_fixture_set);
}
static void __exit field_fixture_exit(void) {}
module_init(field_fixture_init);
module_exit(field_fixture_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Source field-bound verifier fixture");
#endif
