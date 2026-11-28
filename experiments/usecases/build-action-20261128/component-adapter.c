/* SPDX-License-Identifier: GPL-2.0 */
int namei_ext_register_target(const char *cgroup_path,const char *target_dir,uint32_t target_id)
{
 uint64_t cg;int rc=namei_ext_cgroup_id(cgroup_path,&cg);if(rc)return rc;
 int fd=open(target_dir,O_PATH|O_DIRECTORY|O_CLOEXEC);if(fd<0)return -errno;
 rc=ba_apply(cg,1,fd,target_id);close(fd);return rc;
}
int namei_ext_clear_targets(const char *cgroup_path)
{
 uint64_t cg;int rc=namei_ext_cgroup_id(cgroup_path,&cg);if(rc)return rc;
 int fd=ba_map("ba_targets");if(fd<0)return fd;
 struct ba_target_key current,next,keys[256];const void *key=NULL;unsigned n=0;
 while(!bpf_map_get_next_key(fd,key,&next)){current=next;key=&current;if(next.cgroup==cg)keys[n++]=next;}
 if(errno!=ENOENT)return -errno;
 for(unsigned i=0;i<n;i++){rc=ba_apply(cg,2,0,keys[i].id);if(rc)return rc;}return 0;
}
int namei_ext_policy_load_attach(const char *obj_path,const char *cgroup_path,struct namei_ext_harness_policy *policy)
{ (void)obj_path;(void)cgroup_path;policy->attached=true;return 0; }
int namei_ext_policy_destroy(struct namei_ext_harness_policy *policy)
{ policy->attached=false;for(unsigned i=0;i<ba_map_count;i++)close(ba_open_maps[i].fd);ba_map_count=0;return 0; }
static int component_map_fd(struct namei_ext_harness_policy *policy,const char *map_name)
{ (void)policy;return ba_map(map_name); }
static int component_key_map_fd(struct namei_ext_harness_policy *policy,const char *map_name)
{
 int fd=component_map_fd(policy,map_name);if(fd<0)return fd;
 struct bpf_map_info info={};union bpf_attr a={.info={.bpf_fd=fd,.info_len=sizeof(info),.info=(unsigned long)&info}};
 if(ba_bpf(BPF_OBJ_GET_INFO_BY_FD,&a))return -errno;
 if(info.key_size!=sizeof(struct namei_ext_component_key)||info.value_size!=sizeof(uint32_t))return -EINVAL;return fd;
}

int namei_ext_cgroup_id(const char *path,uint64_t *id_out)
{ struct stat st;if(stat(path,&st))return -errno;*id_out=st.st_ino;return 0; }
