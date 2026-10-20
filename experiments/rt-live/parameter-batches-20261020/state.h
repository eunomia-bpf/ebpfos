// SPDX-License-Identifier: GPL-2.0-only
struct parameter_case {
 int start,end,initialization;
 unsigned visits,offset,slice;
 long long sum;
};
_Static_assert(sizeof(struct parameter_case)==32,"shared test value layout");
struct parameter_payload {unsigned char bytes[16];};
