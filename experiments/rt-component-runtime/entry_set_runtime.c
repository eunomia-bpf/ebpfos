/* SPDX-License-Identifier: GPL-2.0-only */
/* Independent compiled handover: no call or data relocation into the runtime
 * program being replaced. Stable metadata and descriptor ownership live here. */
#include "entry_set_runtime.h"
struct rt_runtime_owner rt_runtime_owner;
__attribute__((section("syscall"),used)) int rt_runtime_manager(const struct rt_runtime_request *request)
{
 if(!request || request->index>1)return -22;
 struct rt_runtime_owner *data=&rt_runtime_owner;
 struct ebpfos_program_reference *reference=&data->references[request->index];
 long long result=-22;
 switch(request->operation){
 case RT_RUNTIME_LOAD:result=ebpfos_program_reference_load(&data->owner,reference,&data->description,data->instructions,data->functions);break;
 case RT_RUNTIME_SELECT:
  ebpfos_link_begin(&data->selection,&data->required,1);
  result=ebpfos_link_consider(&data->selection,&data->contracts[request->index],reference->handle);
  if(!result)result=ebpfos_link_finish(&data->selection);break;
 case RT_RUNTIME_PUBLISH:result=ebpfos_program_reference_publish(&data->inventory,&data->binding,&data->scan,&data->selection,reference);break;
 case RT_RUNTIME_GATE:result=ebpfos_execution_close(&data->inventory,&data->binding);break;
 case RT_RUNTIME_SCAN:{
  long long generation=ebpfos_execution_snapshot(&data->inventory);if(generation<0){result=generation;break;}
  result=request->expected?ebpfos_drain_begin(&data->scan,request->expected,2,generation):ebpfos_drain_begin_absent(&data->scan,2,generation);
  for(unsigned i=0;i<2 && !result;++i)result=ebpfos_drain_consider(&data->scan,&data->slots[i].record,generation);
  if(!result)result=ebpfos_drain_finish(&data->scan,ebpfos_execution_snapshot(&data->inventory));break;
 }
 case RT_RUNTIME_ENTER:result=ebpfos_execution_begin_bound(&data->inventory,&data->slots[request->index],&data->binding,EBPFOS_TASK_SEGMENT);break;
 case RT_RUNTIME_CHANGE:result=ebpfos_execution_change(&data->inventory,&data->slots[request->index],request->expected,request->from,request->to);break;
 case RT_RUNTIME_RELEASE:result=ebpfos_program_reference_release(&data->inventory,&data->binding,&data->scan,reference,request->expected);break;
 case RT_RUNTIME_REMOVE:result=ebpfos_program_reference_remove(&data->inventory,&data->binding,&data->scan,reference,request->expected);break;
 }
 data->result=result;return 0;
}
char rt_runtime_license[] __attribute__((section("license"),used))="GPL";
