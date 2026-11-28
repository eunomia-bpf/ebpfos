/* SPDX-License-Identifier: GPL-2.0-only */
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

/* Additional fields reuse sent/consumed only as logical ID/origin; the active
 * state layout remains the existing 600-byte diagnostic interface. */
enum rc_reason {
 RC_STATE=1, RC_URGENT, RC_SHUTDOWN, RC_ERROR, RC_OFFSET, RC_SHORT,
 RC_FIN, RC_COPY, RC_SHAPE, RC_MISS, RC_MEMORY, RC_ALLOC, RC_WMEM,
 RC_REMAINDER, RC_OWNED, RC_MISSING, RC_WITHDRAW, RC_CLOSE
};
struct rc_control { u32 enabled, reserved; };
struct rc_event {
 u64 id, hits;
 u32 reason, origin, local_port, remote_port, state, reserved;
 unsigned char request[RC_GET_BYTES];
 u32 padding;
};
struct {
 int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1];
 u32 *key; struct rc_control *value; int (*pinning)[1];
} uc1_red_ctrl __attribute__((weak, visibility("default"), section(".maps"), used));
struct {
 int (*type)[BPF_MAP_TYPE_HASH]; int (*map_flags)[BPF_F_NO_PREALLOC];
 int (*max_entries)[RC_BYTES / sizeof(struct rc_event)];
 u64 *key; struct rc_event *value; int (*pinning)[1];
} uc1_red_events __attribute__((weak, visibility("default"), section(".maps"), used));
struct {
 int (*type)[BPF_MAP_TYPE_HASH]; int (*map_flags)[BPF_F_NO_PREALLOC];
 int (*max_entries)[RC_BYTES / sizeof(struct rc_connection)];
 u64 *key; u32 *value; int (*pinning)[1];
} uc1_red_block __attribute__((weak, visibility("default"), section(".maps"), used));
static inline struct rc_control *rc_control(void)
{
 u32 zero=0;
 return ((void *(*)(const void *,const void *))(unsigned long)BPF_FUNC_map_lookup_elem)(&uc1_red_ctrl,&zero);
}
static inline int rc_enabled(void)
{
 struct rc_control *control=rc_control();
 return control && READ_ONCE(control->enabled);
}
static inline int rc_blocked(struct sock *sk)
{
 u64 key=(unsigned long)sk;
 return !!((void *(*)(const void *,const void *))(unsigned long)BPF_FUNC_map_lookup_elem)(&uc1_red_block,&key);
}
static inline void rc_clear_block(struct sock *sk)
{
 u64 key=(unsigned long)sk;
 ((long (*)(const void *,const void *))(unsigned long)BPF_FUNC_map_delete_elem)(&uc1_red_block,&key);
}

/* Sequence is separate from the control-plane value so an enable/disable
 * map update cannot overwrite a concurrent program-side ID increment. */
struct {
 int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1];
 u32 *key; u64 *value; int (*pinning)[1];
} uc1_red_seq __attribute__((weak, visibility("default"), section(".maps"), used));
static inline u64 *rc_sequence(void)
{
 u32 zero=0;
 return ((void *(*)(const void *,const void *))(unsigned long)BPF_FUNC_map_lookup_elem)(&uc1_red_seq,&zero);
}
