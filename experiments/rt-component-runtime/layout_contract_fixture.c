/* SPDX-License-Identifier: GPL-2.0-only */
/* BTF layout diagnostic only; neither body substitutes for a Linux export. */
typedef unsigned int __u32;
typedef __u32 u32;
struct minmax_sample {
#ifdef REORDERED
 u32 v, t;
#else
 u32 t, v;
#endif
};
struct minmax { struct minmax_sample s[3]; };
u32 minmax_running_min(struct minmax *m, u32 win, u32 t, u32 meas)
{
 return m->s[0].v + win + t + meas;
}
