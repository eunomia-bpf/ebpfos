/* SPDX-License-Identifier: GPL-2.0-only */
#include "load_fixture.h"
#define SEC(s) __attribute__((section(s),used))
struct rt_load_data rt_load_data;
SEC("syscall") int rt_load_manager(const struct rt_load_request *request)
{
 int result;
 if(request->operation==1)result=ebpfos_program_close(request->fd);
 else if(request->operation==0){
  if(rt_load_data.description.instructions>1024 || rt_load_data.description.functions>32)return -22;
  result=ebpfos_program_load(&rt_load_data.description,rt_load_data.instructions,rt_load_data.functions);
 }else return -22;
 rt_load_data.result=result;return result;
}
char rt_load_license[] SEC("license")="GPL";
