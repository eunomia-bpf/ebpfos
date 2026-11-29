/* Frozen Native inlines pointer_change into this visitor. Replace the
 * visitor too, with its proposed helper imported by the same component.
 * bpf_kernel_rule_link_create retains a real call to this entry in Native.
 * The selection, loop, ownership and error propagation below are unchanged.
 */
int bpf_operations_visit_changes(const struct bpf_operations_set *set,
 bpf_operations_visit_change visit, void *data)
{
 u32 i, j;
 int error;
 for (i = 0; set && i < set->count; ++i) {
  struct ebpfos_operations *ops = container_of(set->maps[i], struct ebpfos_operations, map);
  for (j = 0; j < ops->field_count; ++j) if (ops->programs[j]) {
   u32 at = ops->fields[j].offset;
   if (IS_ENABLED(CONFIG_EBPFOS_AUTOBIND))
    error = ebpfos_ptview_pointer_change((unsigned long)ops->original + at, ops->table + at, visit, data);
   else error = visit((unsigned long)ops->original + at, ops->table + at, sizeof(void *), data);
   if (error) return error;
  }
 }
 return 0;
}
