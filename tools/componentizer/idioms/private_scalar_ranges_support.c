/* SPDX-License-Identifier: GPL-2.0-only */
#include <stdint.h>
struct pair { uint32_t neighbor, value; };
void unknown_writer(struct pair *p) { p->value ^= 0xdeadbeefU; }
void expose_reader(uint32_t (*p)(struct pair *)) { (void)p; }
