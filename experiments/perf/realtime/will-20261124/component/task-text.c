/* Keep the task visitor and its address-taken collector in one compiled
 * component. The body, selection and error propagation are unchanged from
 * the frozen source. This removes the remaining Native-to-component callback
 * boundary during deferred change collection; runtime attribution of the
 * CPA zero-PTE address still requires the scoped execution result.
 */
int ebpfos_rule_task_visit_changes(struct ebpfos_task_view_request *request,
 ebpfos_ptview_visit visit, void *opaque)
{
 struct task_view *view;
 unsigned int i;
 int error;
 if (!request) return 0;
 view = request->next->private_data;
 for (i = 0; i < view->text_count; ++i) {
  error = visit(view->text[i].ip, view->text[i].bytes, sizeof(view->text[i].bytes), opaque);
  if (error) return error;
 }
 return 0;
}
