/* SPDX-License-Identifier: GPL-2.0 */
#include <linux/bpf.h>
#include <sys/syscall.h>
struct bpf_object;
static bool aw_in_view;
static const char *aw_view_cgroup="/sys/fs/cgroup/agent-view";
static int aw_move(bool view)
{
 char path[4096];int fd,rc,saved;
 snprintf(path,sizeof(path),"%s/cgroup.procs",view?aw_view_cgroup:"/sys/fs/cgroup/agent-stock");
 fd=open(path,O_WRONLY|O_CLOEXEC);if(fd<0)return -1;
 rc=write(fd,"0",1)==1?0:-1;saved=errno;close(fd);errno=saved;
 if(!rc)aw_in_view=view;return rc;
}
__attribute__((constructor)) static void aw_before_main(void)
{ if(aw_move(false)){perror("fixture scope");_exit(126);} }
static int aw_map_open(const char *name)
{
 char path[128];union bpf_attr attr={};snprintf(path,sizeof(path),"/sys/fs/bpf/%s",name);
 attr.pathname=(unsigned long)path;return syscall(SYS_bpf,BPF_OBJ_GET,&attr,sizeof(attr));
}
static int aw_apply(unsigned op,unsigned target_fd)
{
 unsigned key=0,value[2]={op,target_fd};union bpf_attr attr={};
 bool before=aw_in_view;struct stat st;int fd=-1,rc=-1,saved;
 if(!before && aw_move(true))return -1;
 fd=aw_map_open("uc_aw_command");if(fd<0)goto out;
 attr.map_fd=fd;attr.key=(unsigned long)&key;attr.value=(unsigned long)value;
 if(syscall(SYS_bpf,BPF_MAP_UPDATE_ELEM,&attr,sizeof(attr)))goto out;
 if(stat("/tmp",&st))goto out;
 if(syscall(SYS_bpf,BPF_MAP_LOOKUP_ELEM,&attr,sizeof(attr)))goto out;
 if(value[0]){errno=EPROTO;goto out;}rc=0;
out:
 saved=errno;if(fd>=0)close(fd);
 if(!before && aw_move(false))return -1;errno=saved;return rc;
}
static int aw_read_counter(unsigned key,__u64 *value)
{
 union bpf_attr attr={};int fd=aw_map_open("uc_aw_counters"),rc,saved;
 if(fd<0)return -1;attr.map_fd=fd;attr.key=(unsigned long)&key;attr.value=(unsigned long)value;
 rc=syscall(SYS_bpf,BPF_MAP_LOOKUP_ELEM,&attr,sizeof(attr));saved=errno;close(fd);errno=saved;return rc;
}
