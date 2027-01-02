/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef STEP_A
#define STEP_A 1
#endif
#ifndef STEP_B
#define STEP_B 2
#endif
#ifdef COMPONENT_PRIVATE_HELPER
BODY long rt_member_helper(long value) { return value; }
#define MEMBER_VALUE(value) rt_member_helper(value)
#else
#define MEMBER_VALUE(value) (value)
#endif
BODY long rt_component_a(long value) { return MEMBER_VALUE(value) + STEP_A; }
#ifdef WRONG_RETURN
BODY int rt_component_b(long value) { return MEMBER_VALUE(value) + STEP_B; }
#else
BODY long rt_component_b(long value) { return MEMBER_VALUE(value) + STEP_B; }
#endif
#undef MEMBER_VALUE
