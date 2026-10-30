// SPDX-License-Identifier: GPL-2.0-only
#include <linux/compiler.h>
unsigned long f8_native_probe(void);
unsigned long f8_task(unsigned long);
unsigned long f8_softirq(unsigned long);
unsigned long f8_hardirq(unsigned long);
#define BODY __attribute__((__noinline__,optnone)) __visible
BODY unsigned long f8_task(unsigned long nonce) { return f8_native_probe()+nonce; }
BODY unsigned long f8_softirq(unsigned long nonce) { return f8_native_probe()+nonce; }
BODY unsigned long f8_hardirq(unsigned long nonce) { return f8_native_probe()+nonce; }
