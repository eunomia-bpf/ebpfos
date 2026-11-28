/* SPDX-License-Identifier: GPL-2.0 */
static int start_sandboxfs(struct sandboxfs_process *process,const char *binary,const char *mountpoint,const char *stderr_path)
{
 (void)binary;(void)stderr_path;memset(process,0,sizeof(*process));process->pid=-1;process->input_fd=-1;process->output_fd=-1;
 if(unshare(CLONE_NEWNS)||mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL))return -errno;
 return format_string(process->mountpoint,sizeof(process->mountpoint),"%s",mountpoint);
}
static int sandboxfs_create(struct sandboxfs_process *process,const char *id,const char *lower,unsigned int scale)
{
 char selected[PATH_MAX],upper[PATH_MAX],work[PATH_MAX],view[PATH_MAX],source[PATH_MAX],target[PATH_MAX];
 char options[4*PATH_MAX];int rc;
 if((rc=format_string(selected,sizeof(selected),"%s/%s.selected",process->mountpoint,id))||
    (rc=format_string(upper,sizeof(upper),"%s/%s.upper",process->mountpoint,id))||
    (rc=format_string(work,sizeof(work),"%s/%s.work",process->mountpoint,id))||
    (rc=format_string(view,sizeof(view),"%s/%s",process->mountpoint,id)))return rc;
 if((rc=mkdir_one(selected))||(rc=mkdir_one(upper))||(rc=mkdir_one(work))||(rc=mkdir_one(view)))return rc;
 for(unsigned i=1;i<=scale;i++){
  if((rc=format_string(source,sizeof(source),"%s/declared-%06u.txt",lower,i))||
     (rc=format_string(target,sizeof(target),"%s/declared-%06u.txt",selected,i)))return rc;
  if(link(source,target))return -errno;
 }
 rc=format_string(options,sizeof(options),"lowerdir=%s,upperdir=%s,workdir=%s,uuid=null",selected,upper,work);
 if(rc)return rc;if(mount("overlay",view,"overlay",0,options))return -errno;return 0;
}
static int sandboxfs_destroy(struct sandboxfs_process *process,const char *id)
{
 char path[PATH_MAX];int rc=format_string(path,sizeof(path),"%s/%s",process->mountpoint,id);
 if(rc)return rc;return umount(path)?-errno:0;
}
static int stop_sandboxfs(struct sandboxfs_process *process)
{ (void)process;return 0; }
static int read_process_stats(pid_t pid,struct process_stats *stats)
{ (void)pid;memset(stats,0,sizeof(*stats));return 0; }
