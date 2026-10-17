/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/bpf.h>
#include <stddef.h>
#include "abi.h"
#include "steps.h"
struct { int (*type)[BPF_MAP_TYPE_HASH]; int (*max_entries)[1]; __u32 *key; struct shared_state *value; } state __attribute__((section(".maps")));
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct undo_record *value; } journal __attribute__((section(".maps")));
struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct observations *value; } report __attribute__((section(".maps")));
static void *(*lookup)(void *, const void *) = (void *(*)(void *, const void *))BPF_FUNC_map_lookup_elem;
static long (*update)(void *, const void *, const void *, __u64) = (long (*)(void *, const void *, const void *, __u64))BPF_FUNC_map_update_elem;
static long (*remove_key)(void *, const void *) = (long (*)(void *, const void *))BPF_FUNC_map_delete_elem;
__attribute__((section("tc"), used)) unsigned component(struct __sk_buff *ctx) {
 __u32 key = 0;
 struct observations *r = lookup(&report, &key);
 struct undo_record *j = lookup(&journal, &key);
 if (!r || !j) return 0;
 r->operation = ctx->mark;
 r->execution_cpu = ((__u32 (*)(void))BPF_FUNC_get_smp_processor_id)();
 r->error = 0;
 if (ctx->mark == CREATE || ctx->mark == FULL_INSERT) {
  struct shared_state fresh = {ctx->cb[0], ctx->cb[1], 0, 0, ctx->cb[2]};
  key = ctx->mark == FULL_INSERT ? 1 : 0;
  r->error = update(&state, &key, &fresh, BPF_NOEXIST);
  if (!r->error) r->creates++;
  else if (ctx->mark == FULL_INSERT) r->failed_inserts++;
  return 0;
 }
 if (ctx->mark == DELETE) {
  r->error = remove_key(&state, &key);
  if (!r->error) r->deletes++;
  return 0;
 }
 if (ctx->mark == CHECK || ctx->mark == APPLY) {
  if (!j->active) return 0;
  key = j->key;
  struct shared_state *s = lookup(&state, &key);
  if (!s) { r->error = -2; return 0; }
  if (ctx->mark == CHECK) step_check(s, j, r);
  else step_apply(s, j, r, ctx->cb[0]);
  return 0;
 }
 struct shared_state *s = lookup(&state, &key);
 if (!s) { r->error = -2; return 0; }
 if (ctx->mark == CALL) step_call(s, r, ctx->cb[0]);
 else if (ctx->mark == MIGRATE) step_migrate(s, j, r);
 return 0;
}
__attribute__((section("license"), used)) char component_license[] = "GPL";
