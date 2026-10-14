/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_BINPRM_LAYOUT_TYPES_H
#define RT_BINPRM_LAYOUT_TYPES_H
#include "binprm_component.h"
#include "binprm_types.h"
struct rt_binprm_record {struct linux_binprm state;};
struct rt_binprm_record_v2 {unsigned long long reserved;struct linux_binprm state;};
extern struct rt_binprm_record rt_binprm_layout_old;
extern struct rt_binprm_record_v2 rt_binprm_layout_new;
#ifdef RT_BINPRM_OBJECTS
extern struct rt_binprm_record rt_binprm_layout_old1,rt_binprm_layout_old2;
extern struct rt_binprm_record_v2 rt_binprm_layout_new1,rt_binprm_layout_new2;
#endif
int rt_migrate_forward(const struct rt_binprm_record *,struct rt_binprm_record_v2 *);
int rt_migrate_reverse(const struct rt_binprm_record_v2 *,struct rt_binprm_record *);
#define RT_BINPRM_INITIAL_STATE {.argmin=0x12345678UL,.vma_pages=37,.have_execfd=1,.secureexec=1,.is_check=1,.unsafe=9,.per_clear=3,.interp_flags=5,.execfd=-1,.exec=123,.buf="retained exec state"}
#endif
