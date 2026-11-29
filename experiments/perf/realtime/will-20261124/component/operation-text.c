/* Frozen Native inlines pointer_change into this visitor. Replace the
 * visitor too, with its proposed helper imported by the same component.
 * bpf_kernel_rule_link_create retains a real call to this entry in Native.
 * Resolve the original executable from the component's existing immutable
 * source-export tag. A live operation slot is mutable data, not an immutable
 * function identity; rereading it here can pass zero or a non-text value to
 * ptview_prepare. The existing method loader already uses component.entry/
 * for source-callable identity. Keep slot selection and proposed bytes, but
 * pass a local copy of that source address to the same instruction encoder.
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
   if (IS_ENABLED(CONFIG_EBPFOS_AUTOBIND)) {
    struct bpf_prog_aux *aux = ops->programs[j]->aux;
    const struct btf_type *root = btf_type_by_id(aux->btf, aux->func_info[0].type_id);
    const char *name = btf_find_decl_tag_value(aux->btf, root, -1, "component.entry/");
    unsigned long original = ebpfos_ptview_symbol(name);
    error = ebpfos_ptview_pointer_change((unsigned long)&original, ops->table + at, visit, data);
   }
   else error = visit((unsigned long)ops->original + at, ops->table + at, sizeof(void *), data);
   if (error) return error;
  }
 }
 return 0;
}
