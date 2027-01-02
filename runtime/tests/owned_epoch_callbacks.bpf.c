// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
/* The conversion remains a declared native boundary in this fixture. The
 * callback's own scalar argument contract and JIT body are statically checked. */
extern int bpf_v_epoch_forward(unsigned int action) __ksym;
extern int bpf_v_epoch_reverse(unsigned int action) __ksym;
unsigned long long callback_calls;
__attribute__((noinline)) int v_epoch_forward(unsigned int action)
{
 ++callback_calls;return bpf_v_epoch_forward(action);
}
__attribute__((noinline)) int v_epoch_reverse(unsigned int action)
{
 callback_calls+=100;return bpf_v_epoch_reverse(action);
}
SEC("component/v_epoch_forward") int forward(unsigned long *context)
{ return v_epoch_forward(context[0]); }
SEC("component/v_epoch_reverse") int reverse(unsigned long *context)
{ return v_epoch_reverse(context[0]); }
char LICENSE[] SEC("license")="GPL";
