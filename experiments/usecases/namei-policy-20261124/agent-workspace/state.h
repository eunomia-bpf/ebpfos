/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/bpf.h>
#include <linux/mount.h>
#include <linux/file.h>
/* Workers join before target changes. command 1 pins the caller's O_PATH
 * directory FD; command 2 releases the pin on the next lookup. No userspace
 * kernel address is supplied, read or persisted. */
struct aw_target { struct path path, parents[3]; };
struct aw_command { u32 command; u32 target_fd; };
struct {
 int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1];
 u32 *key; struct aw_target *value; int (*pinning)[1];
} uc_aw_target __attribute__((weak,visibility("default"),section(".maps"),used));
struct {
 int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1];
 u32 *key; struct aw_command *value; int (*pinning)[1];
} uc_aw_command __attribute__((weak,visibility("default"),section(".maps"),used));
/* Preserve the retained policy's seven counters, not a new checker. */
struct {
 int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[7];
 u32 *key; u64 *value; int (*pinning)[1];
} uc_aw_counters __attribute__((weak,visibility("default"),section(".maps"),used));
static inline void aw_count(u32 key)
{
 u64 *p = ((void *(*)(const void *,const void *))
  (unsigned long)BPF_FUNC_map_lookup_elem)(&uc_aw_counters,&key);
 if (p) __sync_fetch_and_add(p,1);
}
static inline struct aw_target *aw_targets(void)
{
 u32 zero=0;
 return ((void *(*)(const void *,const void *))
  (unsigned long)BPF_FUNC_map_lookup_elem)(&uc_aw_target,&zero);
}
static inline bool aw_scope(const struct path *path)
{
 struct aw_target *target=aw_targets();
 bool any=false;
 if (!target) return false;
 for (int i=0;i<3;i++) {
  const struct path *p=&target->parents[i];
  if (!p->dentry) continue;
  any=true;
  if (p->dentry==path->dentry && p->mnt==path->mnt) return true;
 }
 return !any;
}
static inline bool aw_hidden(const char *s, int n)
{
 return n == 11 && s[0]=='d' && s[1]=='e' && s[2]=='l' && s[3]=='e' &&
  s[4]=='t' && s[5]=='e' && s[6]=='d' && s[7]=='.' && s[8]=='t' &&
  s[9]=='x' && s[10]=='t';
}
struct aw_directory { struct dir_context ctx; struct dir_context *original; bool policy; };
static noinline bool aw_actor(struct dir_context *ctx, const char *name,
 int len, loff_t offset, u64 ino, unsigned int type)
{
 struct aw_directory *view = container_of(ctx, struct aw_directory, ctx);
 struct dir_context *original = view->original;
 bool more;
 if (view->policy) {
  aw_count(0);aw_count(2);
  if (aw_hidden(name,len)) {aw_count(5);return true;}
  aw_count(6);
 }
 original->pos = ctx->pos;
 more = original->actor(original, name, len, offset, ino, type);
 ctx->pos = original->pos;
 ctx->count = original->count;
 return more;
}
