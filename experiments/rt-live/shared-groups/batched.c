// SPDX-License-Identifier: GPL-2.0
/* Gather converted IDs in a bounded stack buffer, then copy one batch. */
#include <linux/cred.h>
#include <linux/syscalls.h>
#include <linux/user_namespace.h>
#include <linux/uaccess.h>
static noinline gid_t component_convert_gid(struct user_namespace *ns, kgid_t gid)
{
 return from_kgid_munged(ns, gid);
}
static __always_inline int component_groups_to_user(gid_t __user *list,
                                                    const struct group_info *info)
{
 struct user_namespace *ns = current_user_ns();
 unsigned int count = info->ngroups;
 unsigned int batches = count / 16;
 for (unsigned int batch = 0; batch < batches; ++batch) {
  unsigned int start = batch * 16;
  gid_t ids[16] = {};
  #pragma unroll
  for (unsigned int i = 0; i < ARRAY_SIZE(ids); ++i)
   ids[i] = component_convert_gid(ns, info->gid[start + i]);
  if (copy_to_user(list + start, ids, sizeof(ids))) return -EFAULT;
 }
 unsigned int tail = count % 16, start = count - tail;
 for (unsigned int i = 0; i < tail; ++i) {
  gid_t gid = component_convert_gid(ns, info->gid[start + i]);
  if (put_user(gid, list + start + i)) return -EFAULT;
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
