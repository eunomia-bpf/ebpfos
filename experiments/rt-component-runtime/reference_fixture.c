/* SPDX-License-Identifier: GPL-2.0-only */
#include "reference_fixture.h"
#define SEC(s) __attribute__((section(s),used))
struct rt_reference_data rt_reference_data;
SEC("syscall") int rt_reference_manager(const struct rt_reference_request *request)
{
 if(request->index>=2)return -22;
 unsigned index=request->index;
 struct rt_reference_data *data=&rt_reference_data;
 long long result;
 switch(request->operation){
 case RT_REF_LOAD:
  if(data->load.description.instructions>1024 || data->load.description.functions>32)return -22;
  result=ebpfos_program_reference_load(&data->owner,&data->references[index],&data->load.description,data->load.instructions,data->load.functions);break;
 case RT_REF_INITIALIZE:
  if(data->binding.code_version || data->references[index].state!=EBPFOS_PROGRAM_PREPARED)return -22;
  /* Fixture bootstrap only. Later publication uses the complete cold scan. */
  data->binding.code_version=data->references[index].handle;
  data->references[index].state=EBPFOS_PROGRAM_PUBLISHED;result=0;break;
 case RT_REF_SELECT:
  ebpfos_link_begin(&data->selection,&data->contract,1);
  result=ebpfos_link_consider(&data->selection,&data->contract,data->references[index].handle);
  if(!result)result=ebpfos_link_finish(&data->selection);break;
 case RT_REF_CLOSE:result=ebpfos_execution_close(&data->inventory,&data->binding);break;
 case RT_REF_REOPEN:result=ebpfos_execution_reopen(&data->inventory,&data->binding,request->expected);break;
 case RT_REF_SCAN:{
  long long generation=ebpfos_execution_snapshot(&data->inventory);
  if(generation<0){result=generation;break;}
  result=ebpfos_drain_begin(&data->scan,request->expected,2,generation);
  for(unsigned i=0;i<2 && !result;++i)result=ebpfos_drain_consider(&data->scan,&data->slots[i].record,generation);
  if(!result)result=ebpfos_drain_finish(&data->scan,ebpfos_execution_snapshot(&data->inventory));break;
 }
 case RT_REF_PUBLISH:result=ebpfos_program_reference_publish(&data->inventory,&data->binding,&data->scan,&data->selection,&data->references[index]);break;
 case RT_REF_RELEASE:result=ebpfos_program_reference_release(&data->inventory,&data->binding,&data->scan,&data->references[index],request->expected);break;
 case RT_REF_REMOVE:result=ebpfos_program_reference_remove(&data->inventory,&data->binding,&data->scan,&data->references[index],request->expected);break;
 case RT_REF_BEGIN:result=ebpfos_execution_begin_bound(&data->inventory,&data->slots[index],&data->binding,EBPFOS_TASK_SEGMENT);break;
 case RT_REF_CHANGE:result=ebpfos_execution_change(&data->inventory,&data->slots[index],request->expected,request->from,request->to);break;
 default:return -22;
 }
 data->result=result;return 0;
}
char rt_reference_license[] SEC("license")="GPL";
