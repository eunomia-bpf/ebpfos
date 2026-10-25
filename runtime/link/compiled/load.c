/* SPDX-License-Identifier: GPL-2.0-only */
#include "load.h"
#include <linux/bpf.h>
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long ebpfos_test_sys_bpf(unsigned int,void *,unsigned int);
extern long ebpfos_test_sys_close(unsigned int);
#else
static long (*ebpfos_test_sys_bpf)(unsigned int,void *,unsigned int)=(void *)166;
static long (*ebpfos_test_sys_close)(unsigned int)=(void *)168;
#endif
int ebpfos_program_load(const struct ebpfos_program_description *description,
 const struct bpf_insn *instructions,const struct bpf_func_info *functions)
{
 return ebpfos_program_load_attached(description,instructions,functions,0);
}
int ebpfos_program_load_attached(const struct ebpfos_program_description *description,
 const struct bpf_insn *instructions,const struct bpf_func_info *functions,
 const struct ebpfos_program_attachment *attachment)
{
 return ebpfos_program_load_fields(description,instructions,functions,attachment,0,0);
}
int ebpfos_program_load_fields(const struct ebpfos_program_description *description,
 const struct bpf_insn *instructions,const struct bpf_func_info *functions,
 const struct ebpfos_program_attachment *attachment,
 const struct bpf_ebpfos_field_access *fields,unsigned int count)
{
 if((!fields)!=(!count))return -22;
 if(!description || !instructions || !description->instructions)return -22;
 union bpf_attr attr={0};
 attr.ebpfos_field_accesses=(unsigned long)fields;attr.ebpfos_field_access_cnt=count;
 attr.prog_type=description->type;attr.prog_flags=description->flags;
 attr.insn_cnt=description->instructions;attr.insns=(unsigned long)instructions;
 attr.license=(unsigned long)"GPL";attr.prog_btf_fd=description->btf_fd;
 attr.func_info=(unsigned long)functions;attr.func_info_cnt=description->functions;
 attr.func_info_rec_size=sizeof(struct bpf_func_info);
 attr.log_buf=description->log_user_address;attr.log_size=description->log_size;attr.log_level=description->log_level;
 if(attachment){attr.expected_attach_type=attachment->expected_type;
  attr.attach_btf_id=attachment->btf_id;attr.attach_btf_obj_fd=attachment->attach_fd;}
 return ebpfos_test_sys_bpf(BPF_PROG_LOAD,&attr,sizeof(attr));
}
int ebpfos_program_attach_tracing(unsigned int program_fd,
 unsigned int expected_type,unsigned long long cookie)
{
 union bpf_attr attr={0};
 attr.link_create.prog_fd=program_fd;attr.link_create.attach_type=expected_type;
 attr.link_create.tracing.cookie=cookie;
 return ebpfos_test_sys_bpf(BPF_LINK_CREATE,&attr,sizeof(attr));
}
int ebpfos_program_close(unsigned int fd)
{ return ebpfos_test_sys_close(fd); }
int ebpfos_program_attach_extension(unsigned int program_fd,
 unsigned int target_fd,unsigned int target_btf_id)
{
 union bpf_attr attr={0};
 attr.link_create.prog_fd=program_fd;
 attr.link_create.target_fd=target_fd;
 attr.link_create.target_btf_id=target_btf_id;
 return ebpfos_test_sys_bpf(BPF_LINK_CREATE,&attr,sizeof(attr));
}
int ebpfos_program_update_tracing(unsigned int link_fd,unsigned int new_program_fd,
 unsigned int old_program_fd)
{
 union bpf_attr attr={0};
 attr.link_update.link_fd=link_fd;attr.link_update.new_prog_fd=new_program_fd;
 attr.link_update.old_prog_fd=old_program_fd;attr.link_update.flags=BPF_F_REPLACE;
 return ebpfos_test_sys_bpf(BPF_LINK_UPDATE,&attr,sizeof(attr));
}
int ebpfos_program_detach_tracing(unsigned int link_fd)
{ return ebpfos_program_detach_link(link_fd); }
int ebpfos_program_detach_link(unsigned int link_fd)
{
 union bpf_attr attr={0};attr.link_detach.link_fd=link_fd;
 return ebpfos_test_sys_bpf(BPF_LINK_DETACH,&attr,sizeof(attr));
}
