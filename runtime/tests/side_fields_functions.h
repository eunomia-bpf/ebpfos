/* SPDX-License-Identifier: GPL-2.0-only */
typedef unsigned long side_word;
struct side_object {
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
};
struct side_object rt_side_state = {
#ifdef SIDE_ADDED
 .extra=7, .value=999
#else
 .value=5
#endif
};
#ifndef SIDE_STEP
#define SIDE_STEP 2
#endif
SIDE_ENTRY side_word rt_side_add(side_word x)
{
#ifndef SIDE_NO_WRITE
 __atomic_fetch_add(&rt_side_state.value,x,__ATOMIC_SEQ_CST);
#endif
#ifdef SIDE_ADDED
 rt_side_state.extra+=SIDE_STEP*x;
 return rt_side_state.value+rt_side_state.extra;
#else
 return rt_side_state.value;
#endif
}
SIDE_ENTRY side_word rt_side_read(side_word x)
{
 (void)x;
#ifdef SIDE_ADDED
 return rt_side_state.value+rt_side_state.extra;
#else
 return rt_side_state.value;
#endif
}
