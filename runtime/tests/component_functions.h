/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef STEP_A
#define STEP_A 1
#endif
#ifndef STEP_B
#define STEP_B 2
#endif
BODY long rt_component_a(long value) { return value + STEP_A; }
#ifdef WRONG_RETURN
BODY int rt_component_b(long value) { return value + STEP_B; }
#else
BODY long rt_component_b(long value) { return value + STEP_B; }
#endif
