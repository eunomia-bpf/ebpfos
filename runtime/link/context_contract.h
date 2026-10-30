/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_CONTEXT_CONTRACT_H
#define RT_CONTEXT_CONTRACT_H
#include <stddef.h>

enum rt_context_kind { RT_CTX_TASK, RT_CTX_SOFTIRQ, RT_CTX_HARDIRQ, RT_CTX_NMI, RT_CTX_BOOT };
enum rt_context_resource_kind { RT_CTX_SPIN, RT_CTX_MUTEX, RT_CTX_RCU, RT_CTX_REF, RT_CTX_IRQ_SAVE, RT_CTX_SPIN_IRQ };
struct rt_context_resource {
 const char *name, *object;
 enum rt_context_resource_kind kind;
};
/* held has one byte per program resource: zero absent, one held. For an
 * IRQ-save token, one/two mean the saved IRQ state was enabled/disabled.
 * Names identify source resources, not components. Reference tokens denote
 * individual owned references; object identifies their shared allocation.
 * SPIN_IRQ is an IRQ-shared lock whose source protocol requires disabled
 * local interrupts throughout ownership, including across Native calls. */
struct rt_context_state {
 enum rt_context_kind kind;
 int sleepable, irq_disabled;
 const unsigned char *held;
 const size_t *irq_stack;
 size_t irq_depth;
};
enum rt_context_operation {
 RT_CTX_ACQUIRE, RT_CTX_RELEASE, RT_CTX_USE, RT_CTX_GET_REF,
 RT_CTX_SAVE_IRQ, RT_CTX_RESTORE_IRQ, RT_CTX_DISABLE_IRQ, RT_CTX_ENABLE_IRQ,
 RT_CTX_SLEEP, RT_CTX_CALL, RT_CTX_REQUIRE_IRQS_DISABLED, RT_CTX_REQUIRE_IRQS_ENABLED
};
struct rt_context_step {
 enum rt_context_operation operation;
 size_t resource, other; /* GET_REF: resource is new token, other is parent. */
 size_t callee;
};
struct rt_context_block {
 struct rt_context_state before;
 const struct rt_context_step *steps;
 size_t step_count;
 const size_t *successors;
 size_t successor_count; /* zero is a return, checked against function.after */
};
struct rt_context_function {
 const char *name;
 /* A token present at both boundaries remains held throughout the body.
  * Releasing it and acquiring another token does not preserve that scope. */
 struct rt_context_state before, after;
 const struct rt_context_block *blocks;
 size_t block_count;
 /* Opaque native primitives supply a trusted effect contract. Other Native
  * bodies use the same CFG certificate as eBPF bodies. This flag never
  * changes a loaded program's tier or establishes a verifier guarantee. */
 int external, may_sleep;
};
struct rt_context_entry {
 size_t function;
 struct rt_context_state before, after; /* Original caller's obligations. */
};
struct rt_context_program {
 const struct rt_context_resource *resources;
 size_t resource_count;
 const struct rt_context_function *functions;
 size_t function_count;
 const struct rt_context_entry *entries;
 size_t entry_count;
};
struct rt_context_error { const char *function, *reason; size_t block, step; };
/* A finite type certificate, checked after loading and before publication.
 * Complete source CFG/call coverage, resource identity and opaque Native
 * effects are obligations of its producer. No method consults this data. */
int rt_context_check(const struct rt_context_program *, struct rt_context_error *);
#endif
