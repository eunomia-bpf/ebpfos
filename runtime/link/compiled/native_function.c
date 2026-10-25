/* SPDX-License-Identifier: GPL-2.0-only */
#include "native_function.h"
int ebpfos_native_function_apply(struct ebpfos_tracing_binding *binding,
 struct ebpfos_native_function_request *request)
{
 if(!binding||!request)return -22;
 if(binding->epoch!=request->epoch){request->result=-116;return 0;}
 switch(request->operation) {
 case EBPFOS_NATIVE_FUNCTION_BIND:
  request->result=ebpfos_tracing_bind(binding,request->program_fd,request->attachment_type);break;
 case EBPFOS_NATIVE_FUNCTION_UPDATE:
  request->result=ebpfos_tracing_update(binding,request->program_fd,request->epoch);break;
 case EBPFOS_NATIVE_FUNCTION_REMOVE:
  request->result=ebpfos_tracing_remove(binding,request->epoch);break;
 default:request->result=-22;break;
 }
 return 0;
}
