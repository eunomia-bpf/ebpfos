// SPDX-License-Identifier: GPL-2.0
/* Native boot carrier using the existing verifier and JIT unchanged. */
#include <linux/bpf.h>
#include <linux/bpf_verifier.h>
#include <linux/cred.h>
#include <linux/filter.h>
#include <linux/init.h>
#include <linux/interrupt.h>
#include <linux/sched.h>
#include <linux/slab.h>
#include <linux/user_namespace.h>
#include "component-bytes.h"
static char selected[32] __initdata = "after_poking";
static struct bpf_prog *held[2] __initdata;
void __init px3_early_boot_probe(const char *stage);
static int __init select_stage(char *value)
{
 if (!value) return -EINVAL;
 strscpy(selected, value, sizeof(selected)); return 0;
}
early_param("px3_stage", select_stage);

static int __init verify(const char *name, const unsigned char *code, unsigned size,
                         struct bpf_prog **result)
{
 union bpf_attr attr = {};
 struct bpf_prog *prog;
 int err;
 attr.prog_type = BPF_PROG_TYPE_SOCKET_FILTER;
 attr.insn_cnt = size / sizeof(struct bpf_insn);
 attr.log_level = BPF_LOG_LEVEL1;
 pr_info("PX3_EARLY_STEP component=%s phase=allocate\n", name);
 prog = bpf_prog_alloc(bpf_prog_size(attr.insn_cnt), GFP_KERNEL);
 if (!prog) return -ENOMEM;
 *result = prog;
 prog->type = attr.prog_type; prog->len = attr.insn_cnt;
 prog->gpl_compatible = 1; prog->aux->user = get_current_user();
 atomic64_set(&prog->aux->refcnt, 1);
 memcpy(prog->insnsi, code, size);
 pr_info("PX3_EARLY_STEP component=%s phase=check\n", name);
 err = bpf_check(&prog, &attr, KERNEL_BPFPTR(&attr), sizeof(attr));
 *result = prog;
 return err;
}

void __init px3_early_boot_probe(const char *stage)
{
 unsigned value = 0, jited = 0, jit_bytes = 0, verified = 0;
 int error, bad_error, before, irq;
 if (strcmp(stage, selected)) return;
 pr_info("PX3_EARLY_BEGIN stage=%s pid=%d online=%u irq_disabled=%u slab=%u preempt=%u gfp=%u\n",
         stage, current->pid, num_online_cpus(), irqs_disabled(),
         slab_is_available(), preempt_count(), gfp_allowed_mask);
 before = preempt_count(); irq = irqs_disabled();
 error = verify("constant", good_code, sizeof(good_code), &held[0]);
 if (!error) {
  jited = held[0]->jited; jit_bytes = held[0]->jited_len;
  verified = held[0]->aux->verified_insns;
  preempt_disable(); value = bpf_prog_run(held[0], NULL); preempt_enable();
 }
 bad_error = verify("bad_pointer", bad_code, sizeof(bad_code), &held[1]);
 pr_info("PX3_EARLY_RESULT stage=%s error=%d value=%u jited=%u jit_bytes=%u verified=%u bad_error=%d preempt_delta=%d irq_changed=%u\n",
         stage, error, value, jited, jit_bytes, verified, bad_error,
         preempt_count()-before, irqs_disabled()!=irq);
 // Dropping a reference with IRQs disabled queues work. Keep these two
 // unpublished objects alive until normal boot has initialized that service.
}

static int __init release_programs(void)
{
 unsigned i, put = 0;
 for (i = 0; i < ARRAY_SIZE(held); i++) if (held[i]) {
  bpf_prog_put(held[i]); held[i] = NULL; put++;
 }
 pr_info("PX3_EARLY_RELEASE stage=%s put=%u pid=%d online=%u irq_disabled=%u\n",
         selected, put, current->pid, num_online_cpus(), irqs_disabled());
 return 0;
}
late_initcall(release_programs);
