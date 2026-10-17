// SPDX-License-Identifier: GPL-2.0
/* Native boot carrier; the existing verifier, JIT and call registrations run. */
#include <linux/bpf.h>
#include <linux/bpf_verifier.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/cred.h>
#include <linux/filter.h>
#include <linux/init.h>
#include <linux/interrupt.h>
#include <linux/ktime.h>
#include <linux/sched.h>
#include <linux/slab.h>
#include <linux/user_namespace.h>

BTF_ID_LIST(px3_rcu_ids)
BTF_ID(func, bpf_rcu_read_lock)
BTF_ID(func, bpf_rcu_read_unlock)
extern char __start_BTF[], __stop_BTF[];

struct px3_reloc { unsigned instruction; unsigned symbol; };
struct px3_component {
 const char *name;
 const unsigned char *code;
 unsigned size;
 const struct px3_reloc *relocs;
 unsigned reloc_count;
};
#include "component-bytes.h"

void __init px3_boot_probe(const char *stage);

static int __init verify(const struct px3_component *component,
                         struct bpf_prog **result)
{
 union bpf_attr attr = {};
 struct bpf_prog *prog;
 unsigned i;
 int err;
 attr.prog_type = BPF_PROG_TYPE_SOCKET_FILTER;
 attr.insn_cnt = component->size / sizeof(struct bpf_insn);
 attr.log_level = BPF_LOG_LEVEL1;
 prog = bpf_prog_alloc(bpf_prog_size(attr.insn_cnt), GFP_KERNEL);
 if (!prog)
  return -ENOMEM;
 prog->type = attr.prog_type;
 prog->len = attr.insn_cnt;
 prog->gpl_compatible = 1;
 prog->aux->user = get_current_user();
 atomic64_set(&prog->aux->refcnt, 1);
 memcpy(prog->insnsi, component->code, component->size);
 /* Normal ELF kfunc relocation: bind the symbol to this image's BTF ID.
  * No source instruction is removed or rearranged. */
 for (i = 0; i < component->reloc_count; i++) {
  const struct px3_reloc *reloc = &component->relocs[i];
  struct bpf_insn *insn = &prog->insnsi[reloc->instruction];
  insn->src_reg = BPF_PSEUDO_KFUNC_CALL;
  insn->imm = px3_rcu_ids[reloc->symbol];
 }
 err = bpf_check(&prog, &attr, KERNEL_BPFPTR(&attr), sizeof(attr));
 *result = prog;
 return err;
}

void __init px3_boot_probe(const char *stage)
{
 struct btf *btf = bpf_get_btf_vmlinux();
 unsigned i;
 pr_info("PX3_BTF_STAGE stage=%s pid=%d online=%u irqs_disabled=%u slab=%u btf_error=%ld btf_bytes=%lu btf_types=%u lock_id=%u unlock_id=%u boot_ns=%llu\n",
         stage, current->pid, num_online_cpus(), irqs_disabled(),
         slab_is_available(), IS_ERR(btf) ? PTR_ERR(btf) : btf ? 0L : -ENOENT,
         (unsigned long)(__stop_BTF - __start_BTF),
         IS_ERR_OR_NULL(btf) ? 0 : btf_nr_types(btf),
         px3_rcu_ids[0], px3_rcu_ids[1], ktime_get_ns());
 for (i = 0; i < ARRAY_SIZE(components); i++) {
  struct bpf_prog *prog = NULL;
  unsigned value = 0, jited = 0, jit_bytes = 0, verified = 0;
  int before = preempt_count(), irq_before = irqs_disabled();
  int err;
  pr_info("PX3_BTF_CHECK stage=%s component=%s\n", stage, components[i].name);
  err = verify(&components[i], &prog);
  if (!err) {
   jited = prog->jited;
   jit_bytes = prog->jited_len;
   verified = prog->aux->verified_insns;
   preempt_disable();
   value = bpf_prog_run(prog, NULL);
   preempt_enable();
  }
  pr_info("PX3_BTF_RESULT stage=%s component=%s error=%d value=%u jited=%u jit_bytes=%u verified=%u preempt_delta=%d irq_changed=%u\n",
          stage, components[i].name, err, value, jited, jit_bytes, verified,
          preempt_count() - before, irqs_disabled() != irq_before);
  if (prog)
   bpf_prog_put(prog);
 }
}

static int __init at_early(void) { px3_boot_probe("early"); return 0; }
static int __init at_pure(void) { px3_boot_probe("pure"); return 0; }
static int __init at_core(void) { px3_boot_probe("core"); return 0; }
static int __init at_late(void) { px3_boot_probe("late"); return 0; }
early_initcall(at_early);
pure_initcall(at_pure);
core_initcall(at_core);
late_initcall(at_late);
