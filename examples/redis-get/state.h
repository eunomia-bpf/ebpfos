/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/* Receive-side fixed GET snapshot. Table bytes are fetched from Redis before publication;
 * this first specialization is a read-only DB0 workload, not a coherent cache
 * for concurrent writers. Socket state is serialized by the existing lock. */
#define RC_GET_BYTES 36
#define RC_KEY_BYTES 16
#define RC_REPLY_BYTES 264
#define RC_BYTES (64UL * 1024 * 1024)
struct rc_key { unsigned char data[RC_KEY_BYTES]; };
struct rc_entry { unsigned char data[RC_REPLY_BYTES]; };
struct rc_connection {
 unsigned int blocked, pending, sent, consumed;
 unsigned long hits;
 unsigned char request[64], reply[512];
};
struct {
 int (*type)[BPF_MAP_TYPE_HASH];
 int (*map_flags)[BPF_F_NO_PREALLOC | BPF_F_RDONLY_PROG];
 int (*max_entries)[RC_BYTES / (sizeof(struct rc_key) + sizeof(struct rc_entry))];
 struct rc_key *key;
 struct rc_entry *value;
 int (*pinning)[1];
} uc1_redis_cache __attribute__((weak, visibility("default"), section(".maps"), used));
struct {
 int (*type)[BPF_MAP_TYPE_HASH];
 int (*map_flags)[BPF_F_NO_PREALLOC];
 int (*max_entries)[RC_BYTES / sizeof(struct rc_connection)];
 u64 *key;
 struct rc_connection *value;
 int (*pinning)[1];
} uc1_redis_sock __attribute__((weak, visibility("default"), section(".maps"), used));
struct {
 int (*type)[BPF_MAP_TYPE_ARRAY];
 int (*max_entries)[1];
 unsigned int *key;
 struct rc_connection *value;
 int (*pinning)[1];
} uc1_redis_zero __attribute__((weak, visibility("default"), section(".maps"), used));
static inline struct rc_connection *rc_connection(struct sock *sk)
{
 u64 key = (unsigned long)sk;
 unsigned int zero = 0;
 struct rc_connection *c = ((void *(*)(const void *, const void *))
  (unsigned long)BPF_FUNC_map_lookup_elem)(&uc1_redis_sock, &key);
 if (!c) {
  const struct rc_connection *empty = ((void *(*)(const void *, const void *))
   (unsigned long)BPF_FUNC_map_lookup_elem)(&uc1_redis_zero, &zero);
  if (!empty) return NULL;
  ((long (*)(const void *, const void *, const void *, unsigned long))
   (unsigned long)BPF_FUNC_map_update_elem)(&uc1_redis_sock, &key, empty, BPF_NOEXIST);
  c = ((void *(*)(const void *, const void *))
   (unsigned long)BPF_FUNC_map_lookup_elem)(&uc1_redis_sock, &key);
 }
 return c;
}
