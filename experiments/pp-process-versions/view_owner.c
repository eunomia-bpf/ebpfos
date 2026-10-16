// SPDX-License-Identifier: GPL-2.0-only
/* Build the unmodified kernel implementation as a module for the retained
 * #63 KVM image. Only these cold metadata reader addresses need adaptation.
 */
#include <linux/module.h>
#include <linux/filter.h>
#include <linux/btf.h>
#include <linux/mm.h>
static unsigned long name_address,btf_address;
module_param(name_address,ulong,0400);
module_param(btf_address,ulong,0400);
static const char *pp_name(const struct btf *b,u32 offset)
{return ((const char *(*)(const struct btf *,u32))name_address)(b,offset);}
static const struct btf_type *pp_skip(const struct btf *b,u32 id,u32 *result)
{
 const struct btf_type *t=btf_type_by_id(b,id);
 while(t&&(BTF_INFO_KIND(t->info)==BTF_KIND_CONST||BTF_INFO_KIND(t->info)==BTF_KIND_VOLATILE||BTF_INFO_KIND(t->info)==BTF_KIND_RESTRICT||btf_type_is_typedef(t)||btf_type_is_type_tag(t))){id=t->type;t=btf_type_by_id(b,id);}
 if(result)*result=id;
 return t;
}
#define btf_name_by_offset pp_name
#define btf_type_skip_modifiers pp_skip
#define bpf_get_btf_vmlinux() ((struct btf *(*)(void))btf_address)()
#include "function_views.c"
#undef bpf_get_btf_vmlinux
#undef btf_type_skip_modifiers
#undef btf_name_by_offset
/* Separate native oracle. File leases pin this module and these two entries;
 * the product implementation contains no fixture or alternate policy body. */
int pp_native_deny(struct vm_area_struct *v,unsigned long a);
int pp_native_allow(struct vm_area_struct *v,unsigned long a);
noinline int pp_native_deny(struct vm_area_struct *v,unsigned long a)
{asm volatile(""::"r"(v),"r"(a):"memory");return -EINVAL;}
noinline int pp_native_allow(struct vm_area_struct *v,unsigned long a)
{asm volatile(""::"r"(v),"r"(a):"memory");return 0;}
EXPORT_SYMBOL_GPL(pp_native_deny);
EXPORT_SYMBOL_GPL(pp_native_allow);
static int __init pp_owner_init(void){return name_address&&btf_address?view_init():-EINVAL;}
static void __exit pp_owner_exit(void){}
module_init(pp_owner_init);module_exit(pp_owner_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Common process function-table owner KVM carrier");
