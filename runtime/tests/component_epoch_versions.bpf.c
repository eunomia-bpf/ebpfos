// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
/* Native descriptors use the real resident functions and their BTF; these
 * placeholder bytecode roots are never executed as adapters. */
#ifndef CALLBACKS
#ifdef SECOND
SEC("component.native/v_epoch_sum/owned_epoch_fixture:v_epoch_sum_v2")
#else
SEC("component.native/v_epoch_sum/owned_epoch_fixture:v_epoch_sum_v1")
#endif
int sum(void *context) { return 0; }
#ifdef SECOND
SEC("component.native/v_epoch_add/owned_epoch_fixture:v_epoch_add_v2")
#else
SEC("component.native/v_epoch_add/owned_epoch_fixture:v_epoch_add_v1")
#endif
int add(void *context) { return 0; }
#else
SEC("component.native/v_epoch_forward/owned_epoch_fixture:v_epoch_forward")
int forward(void *context) { return 0; }
SEC("component.native/v_epoch_reverse/owned_epoch_fixture:v_epoch_reverse")
int reverse(void *context) { return 0; }
#endif
char LICENSE[] SEC("license") = "GPL";
