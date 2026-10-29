// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include "../link/kernel_rule.h"
#include "../link/cgroup_rule.h"
#include "../link/entry_bpf.h"
#include "handle_binding_fixture.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <unistd.h>

static FILE *checks;
static int control;
static const char payload[] = "shared-lower\n";
static void check(const char *name, long actual, long expected)
{
 fprintf(checks,"%s,%ld,%ld,%d\n",name,expected,actual,actual==expected);
 fflush(checks);
 if (actual!=expected) {fprintf(stderr,"%s: expected %ld got %ld errno=%d\n",name,expected,actual,errno);exit(1);}
}
static void transfer(int fd, void *data, size_t size, int sending)
{
 char *p=data;
 while(size) {
  ssize_t n=sending?write(fd,p,size):read(fd,p,size);
  if(n<=0) {perror("transfer");exit(2);}
  p+=n;size-=n;
 }
}
static void put(const char *path, const char *text)
{
 int fd=open(path,O_WRONLY|O_CREAT,0644);check("write_open",fd>=0,1);
 check("write_text",write(fd,text,strlen(text)),strlen(text));close(fd);
}
static struct handle_snapshot snapshot(int fd)
{
 struct handle_snapshot view={.fd=fd};
 check("handle_snapshot",ioctl(control,HANDLE_SNAPSHOT,&view),0);return view;
}
static int module_btf(void)
{
 __u32 id=0;
 while(!bpf_btf_get_next_id(id,&id)) {
  struct bpf_btf_info info={};char name[128];__u32 size=sizeof(info);
  int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;
  info.name=(uintptr_t)name;info.name_len=sizeof(name);
  if(!bpf_btf_get_info_by_fd(fd,&info,&size)&&!strcmp(name,"handle_binding_fixture"))return fd;
  close(fd);
 }
 return -1;
}
static int table(struct btf *base, int source, const char *type, const char *variable,
                 const char *field, int program)
{
 int tid=btf__find_by_name_kind(base,type,BTF_KIND_STRUCT);
 int vid=btf__find_by_name_kind(base,variable,BTF_KIND_VAR);
 check("real_table_type",tid>0,1);check("real_table_variable",vid>0,1);
 const struct btf_type *record=btf__type_by_id(base,tid);
 const struct btf_member *members=btf_members(record);
 unsigned char *values=calloc(1,record->size);check("table_values",values!=NULL,1);
 int found=0;
 for(unsigned i=0;i<btf_vlen(record);++i)
  if(!strcmp(btf__name_by_offset(base,members[i].name_off),field)) {
   uint64_t fd=program;memcpy(values+btf_member_bit_offset(record,i)/8,&fd,sizeof(fd));found=1;
  }
 check("real_table_field",found,1);
 int map=rt_operations_map_create(source,tid,vid,record->size,"handle_methods");
 check("operations_map",map>=0,1);
 uint32_t key=0;check("operations_populate",bpf_map_update_elem(map,&key,values,BPF_ANY),0);
 free(values);return map;
}
struct observation {
 struct handle_snapshot file, socket, accepted, listener, shared, old_file, old_socket, old_shared;
 unsigned long mount_ns, net_ns, pid_ns;
 int pid, file_ok, socket_ok, mmap_errno, sync_result, shared_value, shared_mmap_errno;
};
static unsigned long namespace_id(const char *name)
{
 char path[80];struct stat s;
 snprintf(path,sizeof(path),"/proc/self/ns/%s",name);
 check("namespace_stat",stat(path,&s),0);return s.st_ino;
}
static void container(int channel, int listener, int selected)
{
 /* cgroup membership is set before entering the child PID namespace. */
 char pid[32];snprintf(pid,sizeof(pid),"%d",getpid());
 put(selected?"/sys/fs/cgroup/selected/cgroup.procs":"/sys/fs/cgroup/cgroup.procs",pid);
 check("container_namespaces",unshare(CLONE_NEWNS|CLONE_NEWNET|CLONE_NEWPID|CLONE_NEWUTS),0);
 pid_t inner=fork();check("container_init_fork",inner>=0,1);
 if(inner) {int status;waitpid(inner,&status,0);_exit(WIFEXITED(status)?WEXITSTATUS(status):3);}
 check("container_private_mounts",mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL),0);
 check("container_proc_unmount",umount2("/proc",MNT_DETACH),0);
 check("container_proc",mount("proc","/proc","proc",0,NULL),0);
 char options[256];
 snprintf(options,sizeof(options),"lowerdir=/storage/lower,upperdir=/storage/%d/upper,workdir=/storage/%d/work,index=off",selected,selected);
 check("container_overlay",mount("overlay","/view","overlay",0,options),0);
 int old_file=-1,old_socket=-1,old_shared=-1;
 for(int phase=0;phase<2;++phase) {
  char command;transfer(channel,&command,1,0);
  struct observation o={};char buffer[sizeof(payload)]={};
  o.pid=getpid();o.mount_ns=namespace_id("mnt");o.net_ns=namespace_id("net");o.pid_ns=namespace_id("pid");
  int fd=open("/view/data",O_RDONLY);check("container_open",fd>=0,1);
  o.file=snapshot(fd);o.sync_result=fsync(fd);
  ssize_t size=read(fd,buffer,sizeof(buffer));
  o.file_ok=size==sizeof(payload)-1&&!memcmp(buffer,payload,sizeof(payload)-1);
  check("container_seek",lseek(fd,0,SEEK_SET),0);
  memset(buffer,0,sizeof(buffer));size=read(fd,buffer,sizeof(buffer));
  o.file_ok&=size==sizeof(payload)-1&&!memcmp(buffer,payload,sizeof(payload)-1);
  int fresh=socket(AF_UNIX,SOCK_STREAM,0);check("container_socket",fresh>=0,1);
  o.socket=snapshot(fresh);
  errno=0;void *mapping=mmap(NULL,4096,PROT_READ,MAP_SHARED,fresh,0);
  o.mmap_errno=mapping==MAP_FAILED?errno:0;
  if(mapping!=MAP_FAILED)munmap(mapping,4096);
  int common=socket(AF_MAX-1,SOCK_STREAM,0);check("shared_sock_handle",common>=0,1);
  o.shared=snapshot(common);
  socklen_t length=sizeof(o.shared_value);
  check("shared_sock_getsockopt",getsockopt(common,4242,0,&o.shared_value,&length),0);
  errno=0;mapping=mmap(NULL,4096,PROT_READ,MAP_SHARED,common,0);
  o.shared_mmap_errno=mapping==MAP_FAILED?errno:0;
  if(mapping!=MAP_FAILED)munmap(mapping,4096);
  o.listener=snapshot(listener);
  int accepted=accept(listener,NULL,NULL);check("container_accept",accepted>=0,1);
  o.accepted=snapshot(accepted);
  memset(buffer,0,sizeof(buffer));transfer(accepted,buffer,sizeof(payload)-1,0);
  o.socket_ok=!memcmp(buffer,payload,sizeof(payload)-1);
  transfer(accepted,buffer,sizeof(payload)-1,1);close(accepted);
  if(!phase) {old_file=fd;old_socket=fresh;old_shared=common;}
  else {
   o.old_file=snapshot(old_file);o.old_socket=snapshot(old_socket);
   o.old_shared=snapshot(old_shared);
   check("retained_file_sync",fsync(old_file),0);
   close(fd);close(fresh);close(common);close(old_file);close(old_socket);close(old_shared);
  }
  transfer(channel,&o,sizeof(o),1);
 }
 close(listener);close(channel);_exit(0);
}
int main(void)
{
 checks=fopen("/output/checks.csv","w");if(!checks)return 2;
 fputs("check,expected,actual,passed\n",checks);
 FILE *dev=fopen("/sys/class/misc/handle-binding/dev","r");unsigned major,minor;
 check("device_sysfs",dev!=NULL,1);check("device_numbers",fscanf(dev,"%u:%u",&major,&minor),2);fclose(dev);
 check("device_node",!mknod("/dev/handle-binding",S_IFCHR|0600,makedev(major,minor))||errno==EEXIST,1);
 control=open("/dev/handle-binding",O_RDWR);check("control_open",control>=0,1);
 check("cgroup_mount",mount("none","/sys/fs/cgroup","cgroup2",0,NULL),0);
 check("selected_group",mkdir("/sys/fs/cgroup/selected",0755),0);
 check("storage_mount",mount("tmpfs","/storage","tmpfs",0,NULL),0);
 const char *dirs[]={"/storage/lower","/storage/0","/storage/0/upper","/storage/0/work","/storage/1","/storage/1/upper","/storage/1/work"};
 for(unsigned i=0;i<sizeof(dirs)/sizeof(dirs[0]);++i)check("storage_dir",mkdir(dirs[i],0755),0);
 put("/storage/lower/data",payload);
 int lower=open("/storage/lower/data",O_RDONLY);check("lower_open",lower>=0,1);
 struct handle_snapshot shared=snapshot(lower);close(lower);
 struct btf *base=btf__parse("/sys/kernel/btf/vmlinux",NULL);
 check("base_btf",libbpf_get_error(base),0);
 struct btf *types=btf__parse_split("/sys/kernel/btf/handle_binding_fixture",base);
 check("module_types",libbpf_get_error(types),0);
 int btf=module_btf();check("module_btf_fd",btf>=0,1);
 const char *names[]={"handle_fsync","handle_mmap"};int programs[2],maps[3];
 for(int i=0;i<2;++i) {
  int id=btf__find_by_name_kind(types,names[i],BTF_KIND_FUNC);check("variant_function",id>0,1);
  programs[i]=rt_native_program_load(btf,id,names[i]);check("native_variant",programs[i]>=0,1);
 }
 maps[0]=table(base,0,"file_operations","ovl_file_operations","fsync",programs[0]);
 maps[1]=table(base,0,"proto_ops","unix_stream_ops","mmap",programs[1]);
 maps[2]=table(types,btf,"proto_ops","handle_shared_socket_ops","mmap",programs[1]);
 struct bpf_kernel_rule_version version={.operations_count=3,.operations_fds=(uintptr_t)maps};
 int group=open("/sys/fs/cgroup/selected",O_DIRECTORY);check("group_fd",group>=0,1);
 char log[65536]={};int link=rt_cgroup_rule_create(group,&version,1,log,sizeof(log));
 FILE *verifier=fopen("/output/rule-verifier.log","w");if(verifier){fputs(log,verifier);fclose(verifier);}
 check("verified_cgroup_rule",link>=0,1);
 char pid[32];snprintf(pid,sizeof(pid),"%d",getpid());put("/sys/fs/cgroup/selected/cgroup.procs",pid);
 int listener=socket(AF_UNIX,SOCK_STREAM,0);check("shared_listener",listener>=0,1);
 struct sockaddr_un address={.sun_family=AF_UNIX};strcpy(address.sun_path,"/storage/listener");
 check("listener_bind",bind(listener,(struct sockaddr *)&address,sizeof(address)),0);
 check("listener_listen",listen(listener,8),0);
 struct handle_snapshot listening=snapshot(listener);check("listener_selected",listening.socket_selected,1);
 put("/sys/fs/cgroup/cgroup.procs",pid);
 int channels[2][2];pid_t children[2];
 for(int i=0;i<2;++i) {
  check("control_pair",socketpair(AF_UNIX,SOCK_STREAM,0,channels[i]),0);
  children[i]=fork();check("container_fork",children[i]>=0,1);
  if(!children[i]){close(channels[i][0]);container(channels[i][1],listener,i);}
  close(channels[i][1]);
 }
 struct observation observations[2][2];
 for(int phase=0;phase<2;++phase) {
  if(phase)check("remove_rule",bpf_link_detach(link),0);
  for(int i=0;i<2;++i) {
   int client=socket(AF_UNIX,SOCK_STREAM,0);check("client_socket",client>=0,1);
   check("client_connect",connect(client,(struct sockaddr *)&address,sizeof(address)),0);
   transfer(client,(void *)payload,sizeof(payload)-1,1);
   char command='x';transfer(channels[i][0],&command,1,1);
   struct observation *o=&observations[phase][i];transfer(channels[i][0],o,sizeof(*o),0);
   char echo[sizeof(payload)]={};transfer(client,echo,sizeof(payload)-1,0);close(client);
   int selected=!phase&&i;
   check("overlay_handle_choice",o->file.file_selected,selected);
   check("socket_creation_choice",o->socket.socket_selected,selected);
   check("shared_sock_handle_choice",o->shared.socket_selected,selected);
   check("shared_sock_output",o->shared_value,37);
   check("shared_sock_mmap_output",o->shared_mmap_errno,ENODEV);
   check("accept_handle_choice",o->accepted.socket_selected,selected);
   check("overlay_read_output",o->file_ok,1);check("overlay_fsync_output",o->sync_result,0);
   check("socket_output",o->socket_ok,1);check("socket_echo",memcmp(echo,payload,sizeof(payload)-1),0);
   check("socket_mmap_output",o->mmap_errno,ENODEV);
   check("shared_lower_inode",o->file.data_inode,shared.data_inode);
   check("shared_listener_sock",o->listener.sock,listening.sock);
   check("inherited_listener_choice",o->listener.socket_selected,1);
   check("container_pid_one",o->pid,1);
   if(phase) {
    check("retained_file_choice",o->old_file.file_selected,i);
    check("retained_socket_choice",o->old_socket.socket_selected,i);
    check("retained_shared_sock_choice",o->old_shared.socket_selected,i);
   }
  }
 }
 check("separate_mount_namespaces",observations[0][0].mount_ns!=observations[0][1].mount_ns,1);
 check("separate_net_namespaces",observations[0][0].net_ns!=observations[0][1].net_ns,1);
 check("separate_pid_namespaces",observations[0][0].pid_ns!=observations[0][1].pid_ns,1);
 check("separate_file_handles",observations[0][0].file.handle!=observations[0][1].file.handle,1);
 check("same_underlying_sock",observations[0][0].shared.sock==observations[0][1].shared.sock&&observations[0][0].shared.sock!=0,1);
 for(int i=0;i<2;++i) {int status;check("wait_container",waitpid(children[i],&status,0),children[i]);check("container_exit",status,0);close(channels[i][0]);}
 close(listener);close(link);close(group);close(control);close(btf);
 for(int i=0;i<3;++i)close(maps[i]);
 for(int i=0;i<2;++i)close(programs[i]);
 btf__free(types);btf__free(base);fclose(checks);return 0;
}
