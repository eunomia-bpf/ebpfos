static long task_rule_resolve(const struct pt_regs *regs, unsigned int nr)
{
 struct ebpfos_task_rule *binding;
 struct ebpfos_rule_decision *decision;
 struct bpf_kernel_rule_ctx context;
 /* Same resolution and view binding as the image. A task whose decision supplies
  * no system-call table of its own dispatches through sys_call_table itself:
  * no per-task table is allocated or copied. */
 ebpfos_rule_context(&context, 0, 0);
 decision = ebpfos_rule_resolve(&context, GFP_KERNEL);
 if (IS_ERR(decision)) return PTR_ERR(decision);
#ifdef CONFIG_EBPFOS_AUTOBIND
 {
  int error = ebpfos_rule_bind_view(decision);
  if (error) {ebpfos_rule_decision_put(decision);return error;}
 }
#endif
 if (!ebpfos_rule_task_choices(decision)) {
  ebpfos_rule_decision_put(decision);
  WRITE_ONCE(current->ebpfos_syscalls, sys_call_table);
  return sys_call_table[nr](regs);
 }
 binding = kzalloc(sizeof(*binding), GFP_KERNEL);
 if (!binding) {ebpfos_rule_decision_put(decision);return -ENOMEM;}
 memcpy(binding->table, sys_call_table, sizeof(binding->table));
 ebpfos_rule_task_table(decision, binding->table);
 binding->decision = decision;
 current->ebpfos_task_rule = binding;
 WRITE_ONCE(current->ebpfos_syscalls, binding->table);
 return binding->table[nr](regs);
}
