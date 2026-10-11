/* SPDX-License-Identifier: GPL-2.0-only */
struct shared_state {
#ifdef REORDERED
 __u64 marker, counter;
#else
 __u64 counter, marker;
#endif
 __u64 sum, calls;
};
