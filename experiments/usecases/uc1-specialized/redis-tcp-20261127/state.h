/* SPDX-License-Identifier: GPL-2.0-only */
/* Fixed GET snapshot. Table bytes are fetched from Redis before publication;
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
/* Caller holds the original socket lock. A delegated request blocks future
 * acceleration on this connection, so replies cannot overtake Redis output.
 * An accelerated request stays queued until its entire reply has been sent. */
static inline int rc_get(struct sock *sk, size_t len, int flags,
 struct scm_timestamping_internal *tss, int *cmsg_flags, int *result)
{
 struct rc_connection *c = rc_connection(sk);
 struct msghdr probe = {};
 struct kvec vector;
 struct rc_key key;
 struct rc_entry *entry;
 int ret;
 if (!c || c->blocked) return 0;
 if (!c->pending) {
  if (flags != MSG_DONTWAIT || len < RC_GET_BYTES) { c->blocked = 1; return 0; }
  vector.iov_base = c->request; vector.iov_len = RC_GET_BYTES;
  iov_iter_kvec(&probe.msg_iter, ITER_DEST, &vector, 1, RC_GET_BYTES);
  ret = tcp_recvmsg_locked(sk, &probe, RC_GET_BYTES,
   MSG_DONTWAIT | MSG_PEEK, tss, cmsg_flags);
  if (ret <= 0) { *result = ret; return 1; }
  if (ret != RC_GET_BYTES ||
   __builtin_memcmp(c->request, "*2\r\n$3\r\nGET\r\n$16\r\n", 18) ||
   c->request[34] != '\r' || c->request[35] != '\n') {
   c->blocked = 1; return 0;
  }
  __builtin_memcpy(key.data, c->request + 18, RC_KEY_BYTES);
  entry = ((void *(*)(const void *, const void *))
   (unsigned long)BPF_FUNC_map_lookup_elem)(&uc1_redis_cache, &key);
  if (!entry) { c->blocked = 1; return 0; }
  __builtin_memcpy(c->reply, entry->data, RC_REPLY_BYTES);
  c->pending = 1;
 }
 if (flags != MSG_DONTWAIT || !len) { *result = len ? -EAGAIN : 0; return 1; }
 if (c->sent != RC_REPLY_BYTES) {
  struct msghdr response = { .msg_flags = MSG_DONTWAIT | MSG_NOSIGNAL };
  /* Masks are identities for the internal progress ranges, not loop caps. */
  vector.iov_base = c->reply + (c->sent & 511);
  vector.iov_len = RC_REPLY_BYTES - c->sent;
  iov_iter_kvec(&response.msg_iter, ITER_SOURCE, &vector, 1, vector.iov_len);
  ret = tcp_sendmsg_locked(sk, &response, vector.iov_len);
  if (ret > 0) c->sent += ret;
  if (c->sent != RC_REPLY_BYTES) { *result = ret < 0 ? ret : -EAGAIN; return 1; }
 }
 vector.iov_base = c->request + (c->consumed & 63);
 vector.iov_len = RC_GET_BYTES - c->consumed;
 iov_iter_kvec(&probe.msg_iter, ITER_DEST, &vector, 1, vector.iov_len);
 ret = tcp_recvmsg_locked(sk, &probe, vector.iov_len, MSG_DONTWAIT, tss, cmsg_flags);
 if (ret > 0) c->consumed += ret;
 if (c->consumed == RC_GET_BYTES) {
  c->pending = c->sent = c->consumed = 0;
  c->hits++;
 }
 *result = ret < 0 ? ret : -EAGAIN;
 return 1;
}
