// SPDX-License-Identifier: GPL-2.0
/* Linux kernel/groups.c getgroups, with the helper kept in this component. */
#include <linux/cred.h>
#include <linux/syscalls.h>
#include <linux/user_namespace.h>
#include <linux/uaccess.h>
static __always_inline int component_groups_to_user(gid_t __user *list,
                                                    const struct group_info *info)
{
 struct user_namespace *ns = current_user_ns();
 for (unsigned int i = 0; i < info->ngroups; ++i) {
  gid_t gid = from_kgid_munged(ns, info->gid[i]);
  if (put_user(gid, list + i)) return -EFAULT;
 }
 return 0;
}
SYSCALL_DEFINE2(getgroups, int, gidsetsize, gid_t __user *, grouplist)
{
 const struct cred *cred = current_cred();
 if (gidsetsize < 0) return -EINVAL;
 int count = cred->group_info->ngroups;
 if (gidsetsize) {
  if (count > gidsetsize) return -EINVAL;
  if (component_groups_to_user(grouplist, cred->group_info)) return -EFAULT;
 }
 return count;
}
