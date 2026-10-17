// SPDX-License-Identifier: GPL-2.0
/* Built into an isolated native test kernel; no verifier changes. */
#include <linux/bpf.h>
#include <linux/filter.h>
#include <linux/fdtable.h>
#include <linux/init.h>
#include <linux/interrupt.h>
#include <linux/ktime.h>
#include <linux/sched.h>
#include <linux/slab.h>
#include "component-bytes.h"

int kern_sys_bpf(int cmd, union bpf_attr *attr, unsigned int size);
void __init px3_boot_probe(const char *stage);

static int __init load(const unsigned char *code, unsigned size, u64 *elapsed)
{
 union bpf_attr attr = {};
 u64 start;
 int fd;
 attr.prog_type = BPF_PROG_TYPE_SOCKET_FILTER;
 attr.insn_cnt = size / sizeof(struct bpf_insn);
 attr.insns = (unsigned long)code;
 attr.license = (unsigned long)"GPL";
 start = ktime_get_ns();
 fd = kern_sys_bpf(BPF_PROG_LOAD, &attr, sizeof(attr));
 *elapsed = ktime_get_ns() - start;
 return fd;
}

void __init px3_boot_probe(const char *stage)
{
 struct bpf_prog *prog;
 u64 load_ns, reject_ns;
 unsigned value = 0, jited = 0, jit_bytes = 0;
 int fd, rejected, close_status = 0;
 pr_info("PX3_BOOT_BEGIN stage=%s pid=%d comm=%s online=%u irqs_disabled=%u gfp=%x slab=%u\n",
         stage, current->pid, current->comm, num_online_cpus(),
         irqs_disabled(), gfp_allowed_mask, slab_is_available());
 fd = load(good_code, sizeof(good_code), &load_ns);
 if (fd >= 0) {
  prog = bpf_prog_get_type(fd, BPF_PROG_TYPE_SOCKET_FILTER);
  if (IS_ERR(prog)) {
   pr_err("PX3_BOOT_GET stage=%s error=%ld\n", stage, PTR_ERR(prog));
  } else {
   jited = prog->jited;
   jit_bytes = prog->jited_len;
   preempt_disable();
   value = bpf_prog_run(prog, NULL);
   preempt_enable();
   bpf_prog_put(prog);
  }
  close_status = close_fd(fd);
 }
 rejected = load(bad_code, sizeof(bad_code), &reject_ns);
 if (rejected >= 0)
  close_fd(rejected);
 pr_info("PX3_BOOT_RESULT stage=%s fd=%d value=%u jited=%u jit_bytes=%u load_ns=%llu bad_fd=%d reject_ns=%llu close=%d\n",
         stage, fd, value, jited, jit_bytes, load_ns, rejected, reject_ns,
         close_status);
}

static int __init at_early(void) { px3_boot_probe("early"); return 0; }
static int __init at_pure(void) { px3_boot_probe("pure"); return 0; }
static int __init at_core(void) { px3_boot_probe("core"); return 0; }
static int __init at_late(void) { px3_boot_probe("late"); return 0; }
early_initcall(at_early);
pure_initcall(at_pure);
core_initcall(at_core);
late_initcall(at_late);
