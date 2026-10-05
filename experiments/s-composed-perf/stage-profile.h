/* SPDX-License-Identifier: GPL-2.0-only */
/* Experiment instrumentation, inserted only into an owned source snapshot. */
#ifndef S_STAGE_PROFILE_H
#define S_STAGE_PROFILE_H
#include <linux/jump_label.h>
#include <linux/percpu.h>
#include <asm/tsc.h>
struct s_stage_sample { u64 stamp[14]; };
DECLARE_STATIC_KEY_FALSE(s_stage_enabled);
DECLARE_PER_CPU(struct s_stage_sample *, s_stage_current);
/* Experiment-only baseline: add back the removed reference pair. Read-only
 * boot parameter keeps acquisition/release mode fixed for a whole guest.
 */
extern bool s_binding_refs;
extern bool s_root_lookup;
extern bool s_zero_scope;
extern bool s_gate_mb;
extern bool s_root_count;
extern bool s_outline_scope;
extern bool s_runtime_select;
extern bool s_front_count;
extern bool s_all_scope_fields;
extern bool s_nested_root;
extern bool s_outline_irq;
DECLARE_STATIC_KEY_FALSE(s_scope_enabled);
void s_scope_hold(const char *symbol);
static __always_inline void s_stage_mark(unsigned int stage)
{
	struct s_stage_sample *sample;
	if (!static_branch_unlikely(&s_stage_enabled))
		return;
	sample = this_cpu_read(s_stage_current);
	if (sample && !sample->stamp[stage])
		sample->stamp[stage] = rdtsc_ordered();
}
#endif
