/* SPDX-License-Identifier: GPL-2.0 */
#include <linux/bpf.h>
#include <sched.h>
#include <sys/mount.h>
#include <sys/sysmacros.h>
struct bpf_object;
static bool aw_in_view,aw_namespace,aw_mounted;
static const char *aw_view_cgroup="/sys/fs/cgroup/agent-view";
static char aw_parent[4096],aw_logical[4096],aw_lower[4096],aw_control[4096];
static int aw_unmount(void)
{
 if(aw_mounted && umount(aw_logical))return -1;
 aw_mounted=false;return 0;
}
static int aw_move(bool view)
{
 char path[4096];int fd,rc,saved;
 if(!view && aw_unmount())return -1;
 if(view && !aw_namespace) {
  if(unshare(CLONE_NEWNS)||mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL))return -1;
  aw_namespace=true;
 }
 snprintf(path,sizeof(path),"%s/cgroup.procs",view?aw_view_cgroup:"/sys/fs/cgroup/agent-stock");
 fd=open(path,O_WRONLY|O_CLOEXEC);if(fd<0)return -1;
 rc=write(fd,"0",1)==1?0:-1;saved=errno;close(fd);errno=saved;
 if(!rc)aw_in_view=view;return rc;
}
__attribute__((constructor)) static void aw_before_main(void)
{ if(aw_move(false)){perror("fixture scope");_exit(126);} }
static int aw_fd_path(unsigned fd,char *path,size_t size)
{
 char link[64];ssize_t len;snprintf(link,sizeof(link),"/proc/self/fd/%u",fd);
 len=readlink(link,path,size-1);if(len<0)return -1;
 if((size_t)len>=size-1){errno=ENAMETOOLONG;return -1;}path[len]=0;return 0;
}
static int aw_mount_target(const char *target)
{
 char upper[4096],work[4096],hidden[4096],options[16384];int fresh=!aw_lower[0];
 if(aw_unmount())return -1;
 if(!aw_parent[0]){errno=EINVAL;return -1;}
 snprintf(aw_logical,sizeof(aw_logical),"%s/ws",aw_parent);
 snprintf(aw_control,sizeof(aw_control),"/tmp/workspace-overlay-control-%ld",(long)getpid());
 if(mkdir(aw_control,0755)&&errno!=EEXIST)return -1;
 if(fresh) {
  snprintf(aw_lower,sizeof(aw_lower),"%s",target);
  snprintf(upper,sizeof(upper),"%s/base-upper",aw_control);
  if(mkdir(upper,0755)&&errno!=EEXIST)return -1;
 } else snprintf(upper,sizeof(upper),"%s",target);
 snprintf(work,sizeof(work),"%s/%s-work",aw_control,fresh?"base":"upper");
 if(mkdir(work,0755)&&errno!=EEXIST)return -1;
 snprintf(hidden,sizeof(hidden),"%s/deleted.txt",upper);
 if(unlink(hidden)&&errno!=ENOENT)return -1;
 if(mknod(hidden,S_IFCHR|0600,makedev(0,0)))return -1;
 snprintf(options,sizeof(options),"lowerdir=%s,upperdir=%s,workdir=%s",aw_lower,upper,work);
 if(mount("overlay",aw_logical,"overlay",0,options))return -1;
 aw_mounted=true;
 FILE *out=fopen("/output/overlay-mountinfo.log","a"),*in=fopen("/proc/self/mountinfo","r");
 if(out){fprintf(out,"target=%s requested=%s\n",target,options);if(in){char line[8192];while(fgets(line,sizeof(line),in))fputs(line,out);}fclose(out);}if(in)fclose(in);
 return 0;
}
static int aw_apply(unsigned op,unsigned target_fd)
{
 char path[4096];
 if(op==2){if(aw_unmount())return -1;aw_lower[0]=0;return 0;}
 if(op==5){aw_parent[0]=0;return 0;}
 if(aw_fd_path(target_fd,path,sizeof(path)))return -1;
 if(op==3){snprintf(aw_parent,sizeof(aw_parent),"%s",path);return 0;}
 if(op==4)return 0; /* Mount coverage is the logical workspace, not raw backing aliases. */
 return aw_mount_target(path);
}
static int aw_read_counter(unsigned key,__u64 *value)
{ (void)key;(void)value;errno=ENODATA;return -1; }
