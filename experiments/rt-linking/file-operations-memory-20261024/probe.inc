/* Test-only allocation observation, appended to the frozen file_views.c. */
#include <linux/atomic.h>
#include <linux/vmalloc.h>
static atomic64_t test_live_tables,test_live_bytes,test_allocations,test_frees;
void ebpfos_test_table_alloc(void *pointer)
{
 atomic64_inc(&test_live_tables);atomic64_add(ksize(pointer),&test_live_bytes);
 atomic64_inc(&test_allocations);
}
void ebpfos_test_table_free(void *pointer)
{
 if(!pointer)return;
 atomic64_dec(&test_live_tables);atomic64_sub(ksize(pointer),&test_live_bytes);
 atomic64_inc(&test_frees);
}
void ebpfos_test_file_memory(struct file *file,struct memory_probe *probe)
{
 if(file && file->f_op->release==bound_file_release){
  struct bound_file_operations *bound=container_of(file->f_op,struct bound_file_operations,operations);
  const struct ebpfos_function_view *view=ebpfos_function_view_data(bound->view);
  probe->table=(unsigned long)bound;probe->view=(unsigned long)bound->view;
  probe->table_bytes=ksize(bound);
  probe->view_bytes=is_vmalloc_addr(view)?0:ksize(view);
  probe->generation=view->generation;probe->members=view->count;
 }
 probe->live_tables=atomic64_read(&test_live_tables);
 probe->live_bytes=atomic64_read(&test_live_bytes);
 probe->allocations=atomic64_read(&test_allocations);
 probe->frees=atomic64_read(&test_frees);
}
