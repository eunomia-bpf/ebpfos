// SPDX-License-Identifier: GPL-2.0-only
#include "context_admission.h"
int rt_entry_link_context(int btf_fd,const uint32_t *targets,const int *programs,uint32_t count,
 const struct rt_context_program *certificate,struct rt_context_error *error)
{
 if(rt_context_check(certificate,error))return -1;
 return rt_entry_link_create(btf_fd,targets,programs,count);
}
int rt_kernel_rule_link_context(int program,const struct bpf_kernel_rule_version *versions,uint32_t count,
 const struct rt_context_program *certificate,struct rt_context_error *error)
{
 if(rt_context_check(certificate,error))return -1;
 return rt_kernel_rule_link(program,versions,count, 0);
}
