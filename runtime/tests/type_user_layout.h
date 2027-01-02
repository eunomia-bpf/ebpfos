/* SPDX-License-Identifier: MIT */
#ifndef TYPE_USER_LAYOUT_H
#define TYPE_USER_LAYOUT_H
#ifdef RT_LAYOUT_NEW
struct rt_layout {unsigned long a,b;};
#else
struct rt_layout {unsigned a,b;unsigned long spare;};
#endif
#endif
