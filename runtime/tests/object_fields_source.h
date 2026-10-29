/* SPDX-License-Identifier: GPL-2.0-only */
/* Source input shared by the original, candidate and separate Native oracle. */
#ifndef DF_LOGICAL
#define DF_LOGICAL 0
#endif
#ifndef DF_RATE
#define DF_RATE 2
#endif
struct rt_df_cookie {unsigned long first, second;};
struct rt_df_owner {unsigned long prefix; void *private_data; unsigned long suffix;};
#if DF_LOGICAL
struct rt_df_state {
	volatile unsigned long extra;
	struct rt_df_cookie untouched;
	unsigned long value;
	int *guard;
};
#else
struct rt_df_state {int *guard; unsigned long value; struct rt_df_cookie untouched;};
#endif
#ifndef DF_TYPES_ONLY
#ifndef DF_METHOD
#define DF_METHOD rt_df_step_native
#endif
#ifndef DF_ATTRIBUTE
#define DF_ATTRIBUTE __attribute__((__noinline__))
#endif
unsigned long DF_METHOD(struct rt_df_owner *owner, unsigned long amount);
DF_ATTRIBUTE unsigned long DF_METHOD(struct rt_df_owner *owner, unsigned long amount)
{
	struct rt_df_state *state = owner->private_data;
	__atomic_fetch_add(&state->value, amount, __ATOMIC_SEQ_CST);
#if DF_LOGICAL
	state->extra += DF_RATE * amount;
	return state->value + state->extra + (state->guard != 0);
#else
	return state->value + (state->guard != 0);
#endif
}
#endif
