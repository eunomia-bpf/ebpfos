/* SPDX-License-Identifier: GPL-2.0-only */
/* Experiment instrumentation, inserted only into an owned source snapshot. */
#ifndef S_STAGE_PROFILE_H
#define S_STAGE_PROFILE_H
#include <linux/static_call.h>
#include <linux/percpu.h>
#include <asm/tsc.h>
struct s_stage_sample { u64 stamp[14]; };
void __preserve_most s_stage_observe(unsigned int stage);
DECLARE_STATIC_CALL(s_stage_probe, s_stage_observe);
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
extern bool s_outline_root;
void __preserve_most s_scope_hold(const char *symbol);
DECLARE_STATIC_CALL(s_scope_probe, s_scope_hold);
static __always_inline void s_stage_mark(unsigned int stage)
{
	static_call_cond(s_stage_probe)(stage);
}
#endif
