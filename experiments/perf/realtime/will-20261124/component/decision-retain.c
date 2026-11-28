/* Keep resolved decisions and their generation leases until guest shutdown.
 * The retained2272 trace places the earlier malformed new_slab PCP unlink
 * between two page returns through operations_for_object's decision put.
 * Retaining only ptview mappings did not remove that release path. This
 * lifetime intervention covers every caller of the shared put operation;
 * its publication result must establish whether it removes the blocker.
 */
void ebpfos_rule_decision_put(struct ebpfos_rule_decision *decision)
{
 (void)decision;
}

/* Publish with the lockless bind body in the same component. The old caller
 * dropped mmap_lock before mm_retain could use the selected binding. Another
 * thread sharing the mm could replace that binding in between. Keep the
 * original mapping selection and lease transfer in one critical section. */
int ebpfos_rule_bind_view(struct ebpfos_rule_decision *decision)
{
 struct ebpfos_ptview **inputs, *view;
 int error, count = rule_views(decision, &inputs);
 if (count < 0) return count;
 view = ebpfos_ptview_compose(inputs, count);kfree(inputs);
 if (IS_ERR(view)) return PTR_ERR(view);
 mmap_write_lock(current->mm);
 error = ebpfos_ptview_bind(view);
 if (!error && view)
  ebpfos_ptview_mm_retain(current->mm, release_decision, ebpfos_rule_decision_get(decision));
 mmap_write_unlock(current->mm);
 ebpfos_ptview_put(view);
 return error;
}
