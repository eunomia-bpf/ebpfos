/* SPDX-License-Identifier: GPL-2.0-only */
/* Selected wire template; mutable Memcached invalidates it once per arm. */
#ifndef RC_MEMCACHED_MUTABLE
#define RC_MEMCACHED_MUTABLE 0
#endif
#define RC_BYTES (64UL * 1024 * 1024)
struct rc_config {
 u32 request_len, response_len, date_offset, pad;
 unsigned char request[512], response[8192], weekdays[21], months[36], padding[3];
};
struct rc_connection { u32 blocked, pending; u64 hits; u64 seen; u32 deleg, wseq; unsigned char request[512]; };
struct rc_stats { u64 hits, bytes; };
struct {
 int (*type)[BPF_MAP_TYPE_ARRAY];
#if !RC_MEMCACHED_MUTABLE
 int (*map_flags)[BPF_F_RDONLY_PROG];
#endif
 int (*max_entries)[1];
 unsigned int *key;
 struct rc_config *value;
 int (*pinning)[1];
} uc1_http_config __attribute__((weak, visibility("default"), section(".maps"), used));
struct {
 int (*type)[BPF_MAP_TYPE_PERCPU_ARRAY];
 int (*max_entries)[1];
 unsigned int *key;
 struct rc_stats *value;
 int (*pinning)[1];
} uc1_http_stats __attribute__((weak, visibility("default"), section(".maps"), used));
struct {
 int (*type)[BPF_MAP_TYPE_HASH];
 int (*map_flags)[BPF_F_NO_PREALLOC];
 int (*max_entries)[RC_BYTES / sizeof(struct rc_connection)];
 u64 *key;
 struct rc_connection *value;
 int (*pinning)[1];
} uc1_http_sock __attribute__((weak, visibility("default"), section(".maps"), used));
struct {
 int (*type)[BPF_MAP_TYPE_ARRAY];
 int (*max_entries)[1];
 unsigned int *key;
 struct rc_connection *value;
 int (*pinning)[1];
} uc1_http_zero __attribute__((weak, visibility("default"), section(".maps"), used));
static inline struct rc_connection *rc_connection(struct sock *sk)
{
 u64 key = (unsigned long)sk;
 unsigned int zero = 0;
 struct rc_connection *c = ((void *(*)(const void *, const void *))
  (unsigned long)BPF_FUNC_map_lookup_elem)(&uc1_http_sock, &key);
 if (!c) {
  const struct rc_connection *empty = ((void *(*)(const void *, const void *))
   (unsigned long)BPF_FUNC_map_lookup_elem)(&uc1_http_zero, &zero);
  if (!empty) return NULL;
  ((long (*)(const void *, const void *, const void *, unsigned long))
   (unsigned long)BPF_FUNC_map_update_elem)(&uc1_http_sock, &key, empty, BPF_NOEXIST);
  c = ((void *(*)(const void *, const void *))
   (unsigned long)BPF_FUNC_map_lookup_elem)(&uc1_http_sock, &key);
 }
 return c;
}
