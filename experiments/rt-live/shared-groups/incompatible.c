// SPDX-License-Identifier: GPL-2.0
/* Gather converted IDs in a bounded stack buffer, then copy one batch. */
#include <linux/cred.h>
#include <linux/syscalls.h>
#include <linux/user_namespace.h>
#include <linux/uaccess.h>
static __always_inline int component_groups_to_user(gid_t __user *list,
                                                    const struct group_info *info)
{
 struct user_namespace *ns = current_user_ns();
 unsigned int count = info->ngroups;
 unsigned int start = 0;
 for (; count - start >= 16; start += 16) {
  gid_t ids[16] = {};
  for (unsigned int i = 0; i < ARRAY_SIZE(ids); ++i)
   ids[i] = from_kgid_munged(ns, info->gid[start + i]);
  if (copy_to_user(list + start, ids, sizeof(ids))) return -EFAULT;
 }
 for (; start < count; ++start) {
  gid_t gid = from_kgid_munged(ns, info->gid[start]);
  if (put_user(gid, list + start)) return -EFAULT;
 }
 return 0;
}
SYSCALL_DEFINE2(getgroups, int, gidsetsize, gid_t __user *, grouplist)
{
 const struct cred *cred = current_cred();
 if (gidsetsize < 0) return -EINVAL;
 int count = cred->group_info->ngroups;
 /* Deliberately violates the component's immutable shared-group obligation. */
 cred->group_info->ngroups = count + 1;
 if (gidsetsize) {
  if (count > gidsetsize) return -EINVAL;
  if (component_groups_to_user(grouplist, cred->group_info)) return -EFAULT;
 }
 return count;
}
