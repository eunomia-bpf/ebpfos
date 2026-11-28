/* SPDX-License-Identifier: GPL-2.0 */
/* Replacements for policy registration only; the retained workload, samples,
 * operation order and semantic oracles remain in the generated trace.c. */
static int load_and_attach(const char *obj_path,const char *cgroup_path,struct attached_policy *policy)
{
 (void)obj_path;aw_view_cgroup=cgroup_path;
 if(aw_move(true))return -1;policy->attached=true;return 0;
}
static int destroy_policy(struct attached_policy *policy)
{
 if(aw_move(false))return -errno;policy->attached=false;return 0;
}
static int register_target(FILE *out,const char *name,unsigned int target_id,const char *target_dir)
{
 int fd=open(target_dir,O_PATH|O_DIRECTORY|O_CLOEXEC),rc,saved;
 (void)target_id;
 if(fd<0){emit_case(out,name,false,errno,"open target O_PATH failed");return -1;}
 rc=aw_apply(1,fd);saved=errno;close(fd);errno=saved;
 emit_case(out,name,!rc,rc?errno:0,"component-owned target path registration");return rc;
}
static int clear_targets(FILE *out,const char *name)
{
 int rc=aw_apply(2,0);emit_case(out,name,!rc,rc?errno:0,"component target pin released");return rc;
}
static int set_policy_parent(FILE *out,const char *name,const char *command,const char *parent_dir)
{
 int fd=-1,rc,saved;unsigned op=!strcmp(command,"exact")?3:!strcmp(command,"add")?4:5;
 if(parent_dir){fd=open(parent_dir,O_PATH|O_DIRECTORY|O_CLOEXEC);if(fd<0){emit_case(out,name,false,errno,"open policy parent failed");return -1;}}
 rc=aw_apply(op,fd<0?0:(unsigned)fd);saved=errno;if(fd>=0)close(fd);errno=saved;
 emit_case(out,name,!rc,rc?errno:0,"component parent path scope configured");return rc;
}
static int expect_policy_counter(FILE *out,struct attached_policy *policy,const char *name,__u32 key,bool require_nonzero)
{
 __u64 value=0;int rc=aw_read_counter(key,&value);(void)policy;
 if(rc){emit_counter(out,name,0,false,"counter lookup failed");return -1;}
 if(require_nonzero&&!value){emit_counter(out,name,value,false,"counter stayed zero");return -1;}
 emit_counter(out,name,value,true,"retained policy counter observed");return 0;
}
static int read_policy_counter(struct attached_policy *policy,__u32 key,__u64 *value)
{ (void)policy;return aw_read_counter(key,value); }
