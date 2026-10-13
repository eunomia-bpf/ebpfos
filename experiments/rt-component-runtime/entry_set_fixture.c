/* SPDX-License-Identifier: GPL-2.0-only */
#include "entry_set_fixture.h"
#include <linux/errno.h>
struct rt_entry_set_data rt_entry_set_data;
__attribute__((section("syscall"),used)) int rt_entry_set_manager(const struct rt_entry_set_request *request)
{
 if(!request || request->index>1)return -EINVAL;
 struct rt_entry_set_data *data=&rt_entry_set_data;
 struct ebpfos_entry_set *set=request->active?&data->active:&data->loader.set;
 struct ebpfos_entry_set_member *member=request->active?&data->active_members[request->index]:&data->members[request->index];
 long long result=-EINVAL;
 switch(request->operation){
 case RT_SET_BEGIN:result=ebpfos_entry_set_begin(&data->loader,2);break;
 case RT_SET_LOAD:result=ebpfos_entry_set_load(&data->loader,member,&data->description,data->instructions,data->functions);break;
 case RT_SET_FINISH:result=ebpfos_entry_set_finish(set,request->expected);break;
 case RT_SET_SELECT:
  ebpfos_link_begin(&data->selection,&data->contract,1);
  result=ebpfos_link_consider(&data->selection,&data->contract,set->handle);
  if(!result)result=ebpfos_link_finish(&data->selection);break;
 case RT_SET_PUBLISH:result=ebpfos_entry_set_publish(set,&data->inventory,&data->binding,&data->scan,&data->selection);break;
 case RT_SET_SAVE:
  if(data->active.state || data->loader.set.state!=EBPFOS_SET_PUBLISHED){result=-EBUSY;break;}
  data->active=data->loader.set;data->active_members[0]=data->members[0];data->active_members[1]=data->members[1];
  data->loader.set=(struct ebpfos_entry_set){0};data->members[0]=(struct ebpfos_entry_set_member){0};data->members[1]=(struct ebpfos_entry_set_member){0};result=0;break;
 case RT_SET_CLOSE:result=ebpfos_entry_set_close(set,member,request->expected);break;
 case RT_SET_CLEAR:result=ebpfos_entry_set_clear(set,request->expected);break;
 case RT_SET_GATE:result=ebpfos_execution_close(&data->inventory,&data->binding);break;
 case RT_SET_REOPEN:result=ebpfos_execution_reopen(&data->inventory,&data->binding,request->expected);break;
 case RT_SET_SCAN:{
  long long generation=ebpfos_execution_snapshot(&data->inventory);if(generation<0){result=generation;break;}
  result=request->expected?ebpfos_drain_begin(&data->scan,request->expected,2,generation):ebpfos_drain_begin_absent(&data->scan,2,generation);
  for(unsigned i=0;i<2 && !result;++i)result=ebpfos_drain_consider(&data->scan,&data->slots[i].record,generation);
  if(!result)result=ebpfos_drain_finish(&data->scan,ebpfos_execution_snapshot(&data->inventory));break;
 }
 case RT_SET_RETIRE:result=ebpfos_entry_set_retire(set,&data->inventory,&data->binding,&data->scan,request->expected);break;
 case RT_SET_ENTER:result=ebpfos_execution_begin_bound(&data->inventory,&data->slots[request->index],&data->binding,EBPFOS_TASK_SEGMENT);break;
 case RT_SET_CHANGE:result=ebpfos_execution_change(&data->inventory,&data->slots[request->index],request->expected,request->from,request->to);break;
 }
 data->result=result;return 0;
}
char rt_entry_set_license[] __attribute__((section("license"),used))="GPL";
