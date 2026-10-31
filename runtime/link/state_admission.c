// SPDX-License-Identifier: GPL-2.0-only
#include "state_admission.h"
#include <errno.h>
#include <string.h>
int rt_state_families(const struct rt_state_family *families, size_t count,
                     struct rt_state_error *out)
{
 if (count && !families) {errno = EINVAL;return -1;}
 for (size_t k = 0; k < count; k++) {
  const struct rt_state_family *f = &families[k];
  if (!f->count || !f->versions) {errno = EINVAL;return -1;}
  const struct rt_state_contract *original = f->versions[0];
  /* Components can supply separate fragments for the same shared object.
   * Their writers must preserve one envelope, not independent local ones.
   * Earlier families have already passed validation, including their heads. */
  if (original && original->object)
   for (size_t j = 0; j < k; j++)
    if (!strcmp(original->object, families[j].versions[0]->object)) {
     original = families[j].versions[0];break;
    }
  /* Every writer stays within the original envelope, which implies every
   * peer's accepted states. Thus all peers preserve each other as well. */
  for (size_t i = 0; i < f->count; i++)
   if (rt_state_admit_peer(original, f->versions[i], out)) return -1;
 }
 return 0;
}
int rt_kernel_rule_link_state(int program, const struct bpf_kernel_rule_version *versions,
 uint32_t count, const struct rt_state_family *families, size_t family_count,
 struct rt_state_error *out)
{
 if (rt_state_families(families, family_count, out)) return -1;
 return rt_kernel_rule_link(program, versions, count, 0);
}
