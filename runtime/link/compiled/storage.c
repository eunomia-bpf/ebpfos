/* SPDX-License-Identifier: GPL-2.0-only */
#include "storage.h"
#include "load.h"
#include <linux/errno.h>
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long ebpfos_test_sys_bpf(unsigned int,void *,unsigned int);
#else
static long (*ebpfos_test_sys_bpf)(unsigned int,void *,unsigned int)=(void *)166;
#endif
int ebpfos_storage_acquire(struct ebpfos_storage_owner *owner,struct ebpfos_storage_reference *reference,unsigned int map_id)
{
 if(!owner || !reference || !map_id)return -EINVAL;
 if(reference->handle)return -EBUSY;
 if(owner->next_handle==~0ULL)return -EOVERFLOW;
 union bpf_attr attr={0};attr.map_id=map_id;
 int fd=ebpfos_test_sys_bpf(BPF_MAP_GET_FD_BY_ID,&attr,sizeof(attr));
 if(fd<0)return fd;
 reference->handle=++owner->next_handle;reference->fd=fd;reference->map_id=map_id;
 return 0;
}
int ebpfos_storage_release(struct ebpfos_storage_reference *reference,ebpfos_u64 expected_handle)
{
 if(!reference)return -EINVAL;
 if(!expected_handle || reference->handle!=expected_handle)return -ESTALE;
 int error=ebpfos_program_close(reference->fd);
 if(!error){reference->handle=0;reference->fd=0;reference->map_id=0;}
 return error;
}
