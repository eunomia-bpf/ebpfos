// SPDX-License-Identifier: GPL-2.0
/* Initial-namespace specialization; retain other namespace and fault paths. */
#include <linux/cred.h>
#include <linux/syscalls.h>
#include <linux/user_namespace.h>
#include <linux/uaccess.h>
#include <linux/highuid.h>
static noinline gid_t component_convert_gid(struct user_namespace *ns, kgid_t gid)
{
 /* init_user_ns has the immutable [0, U32_MAX) identity GID mapping.
  * Preserve from_kgid_munged's unmapped-ID handling as well. */
 if (ns == &init_user_ns) {
  gid_t value = __kgid_val(gid);
  return value == (gid_t)-1 ? overflowgid : value;
 }
 return from_kgid_munged(ns, gid);
}
SYSCALL_DEFINE2(getgroups, int, gidsetsize, gid_t __user *, grouplist)
{
 const struct cred *cred = current_cred();
 if (gidsetsize < 0) return -EINVAL;
 const struct group_info *info = cred->group_info;
 int count = info->ngroups;
 if (!gidsetsize) return count;
 if (count > gidsetsize) return -EINVAL;
 struct user_namespace *ns = current_user_ns();
 unsigned int pairs = (unsigned int)count / 2;
 for (unsigned int pair = 0; pair < pairs; ++pair) {
  unsigned int start = pair * 2;
  _Static_assert(sizeof(gid_t) == 4, "pair encoding requires32-bit gid_t");
#if __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error "this component version requires little-endian user GIDs"
#endif
  gid_t first = component_convert_gid(ns, info->gid[start]);
  gid_t second = component_convert_gid(ns, info->gid[start + 1]);
  u64 pair_ids = (u64)first | ((u64)second << 32);
  if (put_user(pair_ids, (u64 __user *)(grouplist + start))) {
   /* Preserve Linux's scalar prefix when a pair straddles a fault. */
   if (put_user(first, grouplist + start)) return -EFAULT;
   if (put_user(second, grouplist + start + 1)) return -EFAULT;
  }
 }
 if (count & 1) {
  gid_t last = component_convert_gid(ns, info->gid[count - 1]);
  if (put_user(last, grouplist + count - 1)) return -EFAULT;
 }
 return count;
}
