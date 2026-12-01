/* SPDX-License-Identifier: GPL-2.0-only */
struct ebpfos_rule_decision;
void ebpfos_rule_decision_put(struct ebpfos_rule_decision *);
void ebpfos_ptview_mm_retain(struct mm_struct *mm, void (*release)(void *), void *lease)
{
 struct ptview_mm *binding;
 void *previous = NULL;

 /* The threads of one process bind at their first system call, together.
  * Reading the previous lease and storing the next one is one step under
  * the mm write lock that ebpfos_ptview_bind holds while it replaces and
  * frees a mapping, so each lease is released exactly once and the mapping
  * cannot be freed under this store. The only lease is a rule decision. */
 down_write(&mm->mmap_lock);
 binding = mm->context.ptview;
 if (binding) {
  if (binding->release)
   previous = binding->lease;
  binding->release = release;
  binding->lease = lease;
 }
 up_write(&mm->mmap_lock);
 if (!binding)
  ebpfos_rule_decision_put(lease);
 else if (previous)
  ebpfos_rule_decision_put(previous);
}
