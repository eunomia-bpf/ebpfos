/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_VIEW_PROCESS_H
#define RT_FUNCTION_VIEW_PROCESS_H
#include <fcntl.h>
#include <linux/sched.h>
#include <sys/syscall.h>
#include <unistd.h>
/* Process-launch client for an already published view. Call before creating
 * threads: unshare makes this caller's descriptor table private, while all
 * other open file descriptions remain shared. Later in-process updates may
 * use ordinary dup2 on that private table. Object consumers still validate
 * the view type and required export. Return selected, or -1 with errno.
 * Selection survives exec even when source already equals selected. */
static inline int rt_function_view_enter(int source, int selected)
{
 int flags;
 if (syscall(SYS_unshare, CLONE_FILES)) return -1;
 if (source != selected) return dup2(source, selected);
 flags = fcntl(selected, F_GETFD);
 if (flags < 0 || fcntl(selected, F_SETFD, flags & ~FD_CLOEXEC)) return -1;
 return selected;
}
#endif
