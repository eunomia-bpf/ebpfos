/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef AOT_NATIVE_RESULT_CONTROL_H
#define AOT_NATIVE_RESULT_CONTROL_H
struct result_context { unsigned long selector, data[4]; };
unsigned native_result_case(struct result_context *context);
#endif
