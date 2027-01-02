/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef F8_CONTEXT_FIXTURE_H
#define F8_CONTEXT_FIXTURE_H
#include <linux/types.h>
#include <linux/ioctl.h>
#define F8_TASK 1
#define F8_SOFTIRQ 2
#define F8_HARDIRQ 4
#define F8_IRQ_OFF 16
#define F8_LOCKED 32
#define F8_RCU 64
#define F8_LIVE_REF 128
#define F8_SELECTED 4096
#define F8_NONCE 65536
struct f8_sample {
 __u64 value;
 __s64 references_before, references_after;
 __u32 irq_before, irq_after;
};
struct f8_run { struct f8_sample samples[3]; __u64 native_before, native_after; };
#define F8_RUN _IOR('F',0xb8,struct f8_run)
#endif
