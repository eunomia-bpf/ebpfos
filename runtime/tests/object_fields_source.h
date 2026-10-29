/* SPDX-License-Identifier: GPL-2.0-only */
/* Source input shared by the original, candidate and separate Native oracle. */
#ifndef DF_LOGICAL
#define DF_LOGICAL 0
#endif
#ifndef DF_RATE
#define DF_RATE 2
#endif
#ifndef DF_ADDITIONS
#define DF_ADDITIONS 1
#endif
#ifndef DF_MIXED
#define DF_MIXED 0
#endif
#ifndef RT_DF_SOURCE_TYPES_H
#define RT_DF_SOURCE_TYPES_H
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
#if DF_MIXED
struct rt_df_shared {
#if DF_LOGICAL
	volatile unsigned long extra;
#endif
	unsigned long value;
};
#ifdef DF_SHARED_DEFINE
struct rt_df_shared rt_df_shared = {
	.value = 7,
#if DF_LOGICAL
	.extra = 17,
#endif
};
#else
extern struct rt_df_shared rt_df_shared;
#endif
#endif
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
#if DF_MIXED
	rt_df_shared.value += amount;
#if DF_LOGICAL && DF_ADDITIONS
	rt_df_shared.extra += 3 * amount;
#endif
#endif
#if DF_LOGICAL && DF_ADDITIONS
	state->extra += DF_RATE * amount;
	return state->value + state->extra + (state->guard != 0);
#else
	return state->value + (state->guard != 0);
#endif
}
#endif
