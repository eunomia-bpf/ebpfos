// SPDX-License-Identifier: GPL-2.0
/* Native boot carrier calling the kernel's existing verifier and JIT. */
#include <linux/bpf.h>
#include <linux/cred.h>
#include <linux/filter.h>
#include <linux/fdtable.h>
#include <linux/init.h>
#include <linux/interrupt.h>
#include <linux/ktime.h>
#include <linux/sched.h>
#include <linux/slab.h>
#include <linux/user_namespace.h>
#include "component-bytes.h"

int kern_sys_bpf(int cmd, union bpf_attr *attr, unsigned int size);
void __init px3_boot_probe(const char *stage);

static int __init verify(const unsigned char *code, unsigned size,
                         struct bpf_prog **result, u64 *elapsed)
{
 union bpf_attr attr = {};
 struct bpf_prog *prog;
 u64 start = ktime_get_ns();
 int err;
 attr.prog_type = BPF_PROG_TYPE_SOCKET_FILTER;
 attr.insn_cnt = size / sizeof(struct bpf_insn);
 prog = bpf_prog_alloc(bpf_prog_size(attr.insn_cnt), GFP_KERNEL);
 if (!prog)
  return -ENOMEM;
 prog->type = attr.prog_type;
 prog->len = attr.insn_cnt;
 prog->gpl_compatible = 1;
 prog->aux->user = get_current_user();
 atomic64_set(&prog->aux->refcnt, 1);
 memcpy(prog->insns, code, size);
 /* bpf_check includes stock runtime selection/JIT and text publication.
  * No maps, attachments, BTF, helpers or program-ID/FD publication here. */
 err = bpf_check(&prog, &attr, KERNEL_BPFPTR(&attr), sizeof(attr));
 *elapsed = ktime_get_ns() - start;
 *result = prog;
 return err;
}

void __init px3_boot_probe(const char *stage)
{
 struct bpf_prog *good = NULL, *bad = NULL;
 u64 load_ns = 0, reject_ns = 0;
 unsigned value = 0, jited = 0, jit_bytes = 0, verified = 0;
 int err, rejected;
 pr_info("PX3_BOOT_BEGIN stage=%s pid=%d comm=%s online=%u irqs_disabled=%u gfp=%x slab=%u boot_ns=%llu\n",
         stage, current->pid, current->comm, num_online_cpus(),
         irqs_disabled(), gfp_allowed_mask, slab_is_available(), ktime_get_ns());
 err = verify(good_code, sizeof(good_code), &good, &load_ns);
 if (!err) {
  jited = good->jited;
  jit_bytes = good->jited_len;
  verified = good->aux->verified_insns;
  preempt_disable();
  value = bpf_prog_run(good, NULL);
  preempt_enable();
 }
 rejected = verify(bad_code, sizeof(bad_code), &bad, &reject_ns);
 pr_info("PX3_BOOT_RESULT stage=%s error=%d value=%u jited=%u jit_bytes=%u verified=%u load_ns=%llu bad_error=%d reject_ns=%llu\n",
         stage, err, value, jited, jit_bytes, verified, load_ns, rejected, reject_ns);
 if (good)
  bpf_prog_put(good);
 if (bad)
  bpf_prog_put(bad);
}

static int __init at_early(void) { px3_boot_probe("early"); return 0; }
static int __init at_pure(void) { px3_boot_probe("pure"); return 0; }
static int __init at_core(void) { px3_boot_probe("core"); return 0; }
static int __init at_late(void)
{
 union bpf_attr attr = {};
 int fd;
 px3_boot_probe("late");
 attr.prog_type = BPF_PROG_TYPE_SOCKET_FILTER;
 attr.insn_cnt = sizeof(good_code) / sizeof(struct bpf_insn);
 attr.insns = (unsigned long)good_code;
 attr.license = (unsigned long)"GPL";
 fd = kern_sys_bpf(BPF_PROG_LOAD, &attr, sizeof(attr));
 pr_info("PX3_BOOT_FD stage=late fd=%d close=%d\n", fd,
         fd < 0 ? -1 : close_fd(fd));
 return 0;
}
early_initcall(at_early);
pure_initcall(at_pure);
core_initcall(at_core);
late_initcall(at_late);
