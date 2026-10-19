// SPDX-License-Identifier: GPL-2.0
/* Gather converted IDs in a bounded stack buffer, then copy one batch. */
#include <linux/cred.h>
#include <linux/syscalls.h>
#include <linux/user_namespace.h>
#include <linux/uaccess.h>
static __always_inline gid_t component_convert_gid(struct user_namespace *ns, kgid_t gid)
{
 return from_kgid_munged(ns, gid);
}
/* Keep the address-observed scratch object's complete lifetime in one call.
 * The outer traversal carries no scratch pointer across loop callbacks. */
static noinline int component_copy_batch(gid_t __user *list,
                                        const struct group_info *info,
                                        struct user_namespace *ns,
                                        unsigned int start, bool unaligned)
{
 gid_t ids[8] = {};
 #pragma unroll
 for (unsigned int i = 0; i < ARRAY_SIZE(ids); ++i)
  ids[i] = component_convert_gid(ns, info->gid[start + i]);
 if (unaligned || copy_to_user(list + start, ids, sizeof(ids))) {
  /* raw_copy_to_user may return a short prefix. Finish the writable GIDs
   * in scalar order and report the first fault, as Linux does. */
  #pragma unroll
  for (unsigned int i = 0; i < ARRAY_SIZE(ids); ++i)
   if (put_user(ids[i], list + start + i)) return -EFAULT;
 }
 return 0;
}
static noinline int component_copy_tail(gid_t __user *list,
                                       const struct group_info *info,
                                       struct user_namespace *ns,
                                       unsigned int start, unsigned int count)
{
 #pragma unroll
 for (unsigned int i = 0; i < 8; ++i) {
  if (i >= count) break;
  gid_t gid = component_convert_gid(ns, info->gid[start + i]);
  if (put_user(gid, list + start + i)) return -EFAULT;
 }
 return 0;
}
static __always_inline int component_groups_to_user(gid_t __user *list,
                                                    const struct group_info *info)
{
 struct user_namespace *ns = current_user_ns();
 unsigned int count = info->ngroups;
 /* A byte copy can stop inside a GID at an unaligned page boundary. */
 bool unaligned = (unsigned long)list & (sizeof(gid_t) - 1);
 unsigned int batches = count / 8;
 for (unsigned int batch = 0; batch < batches; ++batch)
  if (component_copy_batch(list, info, ns, batch * 8, unaligned)) return -EFAULT;
 unsigned int tail = count % 8, start = count - tail;
 return component_copy_tail(list, info, ns, start, tail);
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
