/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/bpf.h>
#include <linux/file.h>
#include <linux/mount.h>
#include <linux/kdev_t.h>
/* Same key ABI, map capacities and counters as the retained action policy. */
struct bas_key { u32 event,name_len;u64 cgroup_id,parent_dev,parent_ino;u8 name[64]; };
#define BAS_MAP(name,kind,capacity,keytype,valuetype) struct { int (*type)[kind];int (*max_entries)[capacity];keytype *key;valuetype *value;int (*pinning)[1]; } name __attribute__((weak,visibility("default"),section(".maps"),used))
BAS_MAP(build_action_views,BPF_MAP_TYPE_HASH,256,struct bas_key,u32);
BAS_MAP(build_action_roots,BPF_MAP_TYPE_HASH,256,struct bas_key,u32);
BAS_MAP(build_action_declared_inputs,BPF_MAP_TYPE_HASH,8192,struct bas_key,u32);
BAS_MAP(build_action_sandboxing_counters,BPF_MAP_TYPE_ARRAY,9,u32,u64);
struct bas_target_key {u64 cgroup_id;u32 id,reserved;};
struct bas_target {struct path path;};
struct bas_command {u64 cgroup_id;u32 op,fd,target_id;s32 result;};
/* Only the controller TGID has a command row: another task cannot consume
 * its O_PATH descriptor. All selected path pins are cleared after actions join. */
BAS_MAP(ba_commands,BPF_MAP_TYPE_HASH,256,u32,struct bas_command);
BAS_MAP(ba_targets,BPF_MAP_TYPE_HASH,256,struct bas_target_key,struct bas_target);
static inline void *bas_find(const void *map,const void *key)
{return ((void *(*)(const void *,const void *))(unsigned long)BPF_FUNC_map_lookup_elem)(map,key);}
static inline long bas_update(const void *map,const void *key,const void *value)
{return ((long (*)(const void *,const void *,const void *,u64))(unsigned long)BPF_FUNC_map_update_elem)(map,key,value,BPF_ANY);}
static inline long bas_delete(const void *map,const void *key)
{return ((long (*)(const void *,const void *))(unsigned long)BPF_FUNC_map_delete_elem)(map,key);}
static inline u64 bas_cgroup(void)
{return ((u64 (*)(void))(unsigned long)BPF_FUNC_get_current_cgroup_id)();}
static inline u32 bas_tgid(void)
{return ((u64 (*)(void))(unsigned long)BPF_FUNC_get_current_pid_tgid)()>>32;}
static inline void bas_count(u32 key)
{u64 *p=bas_find(&build_action_sandboxing_counters,&key);if(p)__sync_fetch_and_add(p,1);}
static inline void bas_parent(struct bas_key *key,struct inode *parent,u64 group)
{key->cgroup_id=group;key->parent_dev=huge_encode_dev(parent->i_sb->s_dev);key->parent_ino=parent->i_ino;}
static inline void bas_name(struct bas_key *key,const unsigned char *name,u32 len)
{
 key->name_len=len;
#pragma clang loop unroll(full)
 for(int i=0;i<64;i++)key->name[i]=i<len?name[i]:0;
}
/* Roots and declared entries use event=0 exactly as the original policy. */
static inline bool bas_root(const struct bas_key *key)
{u32 *p=bas_find(&build_action_roots,key);return p&&*p;}
static inline bool bas_declared(const struct bas_key *key)
{u32 *p=bas_find(&build_action_declared_inputs,key);return p&&*p;}
struct bas_directory {struct dir_context ctx;struct dir_context *original;struct bas_key root;bool filtered;};
static noinline bool bas_actor(struct dir_context *ctx,const char *name,int len,loff_t offset,u64 ino,unsigned int type)
{
 struct bas_directory *view=container_of(ctx,struct bas_directory,ctx);struct dir_context *original=view->original;bool more;
 bas_count(0);bas_count(2);
 if(view->filtered){
  struct bas_key key=view->root;bas_name(&key,name,len);
  if(!bas_declared(&key)){bas_count(7);return true;}bas_count(5);
 }else bas_count(8);
 original->pos=ctx->pos;more=original->actor(original,name,len,offset,ino,type);
 ctx->pos=original->pos;ctx->count=original->count;return more;
}
