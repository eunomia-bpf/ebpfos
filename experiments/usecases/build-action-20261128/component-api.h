/* SPDX-License-Identifier: GPL-2.0 */
#include <sys/syscall.h>
static int ba_bpf(enum bpf_cmd cmd, union bpf_attr *attr)
{ return syscall(SYS_bpf,cmd,attr,sizeof(*attr)); }
static int bpf_map_update_elem(int fd,const void *key,const void *value,unsigned long long flags)
{ union bpf_attr a={.map_fd=fd,.key=(unsigned long)key,.value=(unsigned long)value,.flags=flags};return ba_bpf(BPF_MAP_UPDATE_ELEM,&a); }
static int bpf_map_lookup_elem(int fd,const void *key,void *value)
{ union bpf_attr a={.map_fd=fd,.key=(unsigned long)key,.value=(unsigned long)value};return ba_bpf(BPF_MAP_LOOKUP_ELEM,&a); }
static int bpf_map_delete_elem(int fd,const void *key)
{ union bpf_attr a={.map_fd=fd,.key=(unsigned long)key};return ba_bpf(BPF_MAP_DELETE_ELEM,&a); }
static int bpf_map_get_next_key(int fd,const void *key,void *next)
{ union bpf_attr a={.map_fd=fd,.key=(unsigned long)key,.next_key=(unsigned long)next};return ba_bpf(BPF_MAP_GET_NEXT_KEY,&a); }
static struct {char name[64];int fd;} ba_open_maps[8];
static unsigned ba_map_count;
static int ba_map(const char *name)
{
 for(unsigned i=0;i<ba_map_count;i++)if(!strcmp(name,ba_open_maps[i].name))return ba_open_maps[i].fd;
 char path[128];snprintf(path,sizeof(path),"/sys/fs/bpf/%s",name);
 union bpf_attr a={.pathname=(unsigned long)path};int fd=ba_bpf(BPF_OBJ_GET,&a);
 if(fd<0)return -errno;
 snprintf(ba_open_maps[ba_map_count].name,64,"%s",name);ba_open_maps[ba_map_count++].fd=fd;return fd;
}
struct ba_target_key {uint64_t cgroup;uint32_t id,reserved;};
struct ba_command {uint64_t cgroup;uint32_t op,fd,id;int32_t result;};
static int ba_apply(uint64_t cg,unsigned op,unsigned target_fd,unsigned id)
{
 uint32_t owner=getpid();struct ba_command value={cg,op,target_fd,id,0};struct stat st;
 int fd=ba_map("ba_commands"),ret=0;if(fd<0)return fd;
 if(bpf_map_update_elem(fd,&owner,&value,BPF_ANY))return -errno;
 if(stat("/tmp",&st))ret=-errno;
 else if(bpf_map_lookup_elem(fd,&owner,&value))ret=-errno;
 else ret=value.op?-EPROTO:value.result;
 int saved=errno;bpf_map_delete_elem(fd,&owner);errno=saved;return ret;
}
