// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Host-only checkpoint boundary; no native caller adapter or argument helper.
 * The section exercises the retained loop pass's fixture context, not a
 * production entry contract or a verifier pointer-trust claim.
 */
#include "step_entry.h"

#ifdef SCALAR_RESULT
extern uint64_t retry(volatile uint64_t *, volatile uint64_t *, uint64_t,
		      uint64_t);
#else
extern void retry(volatile uint64_t *, volatile uint64_t *, uint64_t);
#endif

__attribute__((section("raw_tracepoint")))
int step_fixture_entry(struct step_context *ctx)
{
#ifdef SCALAR_RESULT
	step_fixture_publish(retry(ctx->a, ctx->b, ctx->seed, ctx->stop));
#else
	retry(ctx->a, ctx->b, ctx->seed);
#endif
	return 0;
}
