// SPDX-License-Identifier: GPL-2.0-only
/* Cold additions to a retained image's native set. The generated definition
 * list contains only previously unregistered original BTF FUNC prototypes.
 * This deliberately supports sleepable syscall components only. */
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/init.h>

BTF_KFUNCS_START(ebpfos_sleepable_delta_ids)
#define NATIVE_FUNCTION(source, native, flags) BTF_ID_FLAGS(func, native, (flags) | KF_SLEEPABLE)
#define NATIVE_ALIAS(source, native)
#include <linux/ebpfos_native_set.def>
#undef NATIVE_FUNCTION
#undef NATIVE_ALIAS
BTF_KFUNCS_END(ebpfos_sleepable_delta_ids)

static int ebpfos_sleepable_delta_filter(const struct bpf_prog *prog, u32 id)
{
 if (!btf_id_set8_contains(&ebpfos_sleepable_delta_ids, id))
  return 0;
 return !prog || prog->type != BPF_PROG_TYPE_SYSCALL ||
        !prog->aux || !prog->aux->ebpfos_component;
}

static const struct btf_kfunc_id_set ebpfos_sleepable_delta_set = {
 .set = &ebpfos_sleepable_delta_ids,
 .filter = ebpfos_sleepable_delta_filter,
};

static int __init ebpfos_sleepable_delta_init(void)
{
 int rc = register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,
                                   &ebpfos_sleepable_delta_set);
 pr_info("sleepable native delta: count=%u registration=%d\n",
         ebpfos_sleepable_delta_ids.cnt, rc);
 return rc;
}
late_initcall(ebpfos_sleepable_delta_init);
