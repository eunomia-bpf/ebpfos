/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
typedef unsigned long side_word;
#ifdef SIDE_RETAINED
struct side_guard;
struct side_cookie {side_word magic,inverse;};
#endif
struct side_object {
#if defined(SIDE_CORE_LAYOUT) && SIDE_CORE_LAYOUT
 side_word other;
#endif
#ifdef SIDE_ADDED
#ifdef SIDE_BAD_WIDTH
 unsigned extra;
#elif defined(SIDE_NEW_TYPEDEF)
 unsigned long long extra;
#else
 side_word extra;
#endif
#endif
 side_word value;
#ifdef SIDE_RETAINED
 struct side_guard *guard;
 struct side_cookie cookie;
#endif
#if defined(SIDE_CORE_LAYOUT) && !SIDE_CORE_LAYOUT
 side_word other;
#endif
};
struct side_object rt_side_state = {
#ifdef SIDE_ADDED
 .extra=7, .value=999
#elif defined(SIDE_CORE_LAYOUT) && SIDE_CORE_LAYOUT
 .value=999, .other=999
#else
 .value=5
#ifdef SIDE_CORE_LAYOUT
 , .other=19
#endif
#endif
};
#ifndef SIDE_STEP
#define SIDE_STEP 2
#endif
#ifdef SIDE_POINTER_READ
#define SIDE_RESULT(value) ((value)+(rt_side_state.guard!=0))
#else
#define SIDE_RESULT(value) (value)
#endif
SIDE_ENTRY side_word rt_side_add(side_word x)
{
#ifndef SIDE_NO_WRITE
 __atomic_fetch_add(&rt_side_state.value,x,__ATOMIC_SEQ_CST);
#endif
#ifdef SIDE_ADDED
 rt_side_state.extra+=SIDE_STEP*x;
 return SIDE_RESULT(rt_side_state.value+rt_side_state.extra);
#elif defined(SIDE_CORE_LAYOUT) && SIDE_CORE_LAYOUT
 return SIDE_RESULT(rt_side_state.value+3*rt_side_state.other);
#else
 return SIDE_RESULT(rt_side_state.value);
#endif
}
SIDE_ENTRY side_word rt_side_read(side_word x)
{
 (void)x;
#ifdef SIDE_ADDED
 return SIDE_RESULT(rt_side_state.value+rt_side_state.extra);
#elif defined(SIDE_CORE_LAYOUT) && SIDE_CORE_LAYOUT
 return SIDE_RESULT(rt_side_state.value+3*rt_side_state.other);
#else
 return SIDE_RESULT(rt_side_state.value);
#endif
}
