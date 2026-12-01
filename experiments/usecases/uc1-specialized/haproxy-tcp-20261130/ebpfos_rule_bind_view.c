/* SPDX-License-Identifier: GPL-2.0-only */
int ebpfos_rule_bind_view(struct ebpfos_rule_decision *decision)
{
 struct ebpfos_ptview **inputs, *view;
 u32 i, count = 0;
 int error;
 /* rule_views, with the generation pointer tested before it is read */
 inputs = kcalloc(decision->count, sizeof(*inputs), GFP_KERNEL);
 if (decision->count && !inputs) return -ENOMEM;
 for (i = 0; i < decision->count; ++i) {
  struct rule_choice *choice = &decision->choices[i];
  struct rule_generation *generation = choice->generation;
  u32 selected = choice->selection;
  if (!generation || !selected || selected > generation->count) continue;
  if (generation->versions[selected - 1].view) inputs[count++] = generation->versions[selected - 1].view;
 }
 view = ebpfos_ptview_compose(inputs, count);kfree(inputs);
 if (IS_ERR(view)) return PTR_ERR(view);
 error = ebpfos_ptview_bind(view);
 /* The image inlines its own copy of the lease swap here, with no lock: threads
  * of one process bind together at their first system call, read the same
  * previous lease and each release it. The swap now goes through the out-of-line
  * ebpfos_ptview_mm_retain (component version: one step under the mm write lock,
  * one release per lease). The release callback is the image's own function,
  * resolved by name, never an address a component stores. */
 if (!error && view)
  ebpfos_ptview_mm_retain(current->mm, (void (*)(void *))ebpfos_ptview_symbol("release_decision"),
   ebpfos_rule_decision_get(decision));
 ebpfos_ptview_put(view);
 return error;
}
