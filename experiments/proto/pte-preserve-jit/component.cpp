// SPDX-License-Identifier: GPL-2.0-only
#include "abi.h"
struct Leaf { volatile PteWord bits; };
static PteWord (*pid_tgid)() = reinterpret_cast<PteWord (*)()>(14);
extern "C" {
Counts counts;
__attribute__((section("fentry/ptep_clear_flush"), used))
int preserve(PteWord *ctx) {
 if ((pid_tgid() >> 32) != counts.pid) return 0;
 PteWord address = ctx[1];
 if (address < counts.start || address >= counts.end) return 0;
 auto *leaf = reinterpret_cast<Leaf *>(ctx[2]);
 PteWord before = leaf->bits;
 leaf->bits = before;
 PteWord after = leaf->bits;
 counts.calls++;
 counts.changed += before != after;
 counts.not_present += !(before & 1);
 counts.writable += !!(before & 2);
 return 0;
}
__attribute__((section("license"), used)) char component_license[] = "GPL";
}
