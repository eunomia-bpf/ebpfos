/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef CALLX_TEST_TYPES_H
#define CALLX_TEST_TYPES_H
struct callx_test_node { unsigned long value; };
typedef unsigned long (*callx_test_sum)(unsigned long, unsigned long,
                                      unsigned long, unsigned long, unsigned long);
typedef unsigned long (*callx_test_small)(signed char,unsigned short,int,unsigned int,unsigned long);
typedef signed char (*callx_test_byte)(unsigned long);
struct callx_test_ops {
 callx_test_sum sum;
 unsigned long (*read)(const struct callx_test_node *);
 const struct callx_test_node *(*node)(unsigned long);
 callx_test_small small;
 callx_test_byte byte;
 unsigned long (*with_callback)(callx_test_sum,unsigned long);
};
struct callx_test_state { unsigned long input, result; };
#endif
