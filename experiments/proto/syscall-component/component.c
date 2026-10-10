// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
__attribute__((section("socket"),used))
unsigned component(struct __sk_buff *context) {return ((context->len*33)^7)&0x7fffffff;}
__attribute__((section("license"),used)) char component_license[]="GPL";
