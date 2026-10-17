/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_VIEW_PROCESS_H
#define RT_FUNCTION_VIEW_PROCESS_H
#include <fcntl.h>
#include <linux/sched.h>
#include <sys/syscall.h>
#include <unistd.h>
/* Process-launch client for an already published view. Call before creating
 * threads: unshare makes this caller's descriptor table private, while all
 * other open file descriptions remain shared. Later cooperating updates use
 * function_view_update.h on that private table. Object consumers still validate
 * the view type and required export. Return selected, or -1 with errno.
 * Selection survives exec even when source already equals selected. */
static inline int rt_function_view_enter_flags(int source, int selected,
 unsigned long flags)
{
 int descriptor_flags;
 if (syscall(SYS_unshare, flags)) return -1;
 if (source != selected) return dup2(source, selected);
 descriptor_flags = fcntl(selected, F_GETFD);
 if (descriptor_flags < 0 || fcntl(selected, F_SETFD, descriptor_flags & ~FD_CLOEXEC)) return -1;
 return selected;
}
static inline int rt_function_view_enter(int source, int selected)
{return rt_function_view_enter_flags(source,selected,CLONE_FILES);}
/* Entry for a component whose state belongs to a private address space. Stock
 * unshare checks reject a thread group or an mm shared with another process
 * before copying files or changing the selector. Linux does not copy a shared
 * mm here: a CLONE_VM launch child must exec first, then enter privately.
 * This checks entry-time ownership only. Call before threads, and do not later
 * share the mm across independently updating process views. Existing objects
 * keep their own operations until an explicit object update.
 */
static inline int rt_function_view_enter_private(int source, int selected)
{return rt_function_view_enter_flags(source,selected,CLONE_FILES|CLONE_VM);}
#endif
