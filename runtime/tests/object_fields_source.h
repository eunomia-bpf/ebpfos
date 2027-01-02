/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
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
#ifndef DF_OFFSETS
#define DF_OFFSETS 0
#endif
#ifndef RT_DF_SOURCE_TYPES_H
#define RT_DF_SOURCE_TYPES_H
struct rt_df_cookie {unsigned long first, second;};
struct rt_df_owner {unsigned long prefix; void *private_data; unsigned long suffix;};
#if DF_LOGICAL
struct rt_df_state {
#if DF_ADDITIONS
	volatile unsigned long extra;
#endif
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
#if DF_OFFSETS
struct rt_df_offsets {
#if DF_LOGICAL
	volatile unsigned long b;
	unsigned long a;
#else
	unsigned long a;
	volatile unsigned long b;
#endif
};
#ifdef DF_SHARED_DEFINE
struct rt_df_offsets rt_df_offsets = {.a = 19, .b = 23};
#else
extern struct rt_df_offsets rt_df_offsets;
#endif
#endif
#endif
#ifndef DF_TYPES_ONLY
#if DF_OFFSETS && !defined(RT_DF_OFFSET_HELPER_BODY)
#define RT_DF_OFFSET_HELPER_BODY
#ifndef DF_OFFSET_HELPER
#define DF_OFFSET_HELPER rt_df_offset_native
#endif
void DF_OFFSET_HELPER(struct rt_df_offsets *p, unsigned long n);
__attribute__((__noinline__)) void DF_OFFSET_HELPER(struct rt_df_offsets *p, unsigned long n)
{
	__atomic_fetch_add(&p->a, n, __ATOMIC_SEQ_CST);
	p->b += 2 * n;
}
#endif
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
#if DF_OFFSETS
	DF_OFFSET_HELPER(&rt_df_offsets, amount);
	rt_df_offsets.a += amount;
#endif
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
