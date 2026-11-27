/* SPDX-License-Identifier: GPL-2.0-only */
/* Component state is owned by standard BPF maps. No Linux heap pointer is
 * persisted in a map value and subsequently reinterpreted by this source. */
enum rc_kind { RC_GET, RC_SET, RC_OTHER };
struct rc_request {
 unsigned long epoch;
 unsigned int length;
 enum rc_kind kind;
 unsigned char key[RC_KEY];
};
struct rc_key { unsigned int length; unsigned char data[RC_KEY]; };
struct rc_entry {
 unsigned long epoch;
 unsigned int reply_length;
 unsigned char data[RC_VALUE + 32];
};
struct rc_connection {
 unsigned int pending, head, tail, input_length, output_length;
 unsigned int fast_length, fast_sent, fast_request;
 struct rc_request requests[RC_PENDING];
 unsigned char input[RC_FRAME], output[RC_FRAME], peek[RC_FRAME];
 unsigned char fast[RC_VALUE + 32];
 struct rc_entry scratch;
};
struct rc_shared {
 unsigned int initialized;
 struct mutex mutex;
 unsigned long epoch, writers;
 bool disabled;
};
/* Ordinary replaceable C definitions survive the existing unit extractor as
 * GLOBAL_ALLOCATED map declarations. libbpf pinning must share their IDs. */
struct {
 int (*type)[BPF_MAP_TYPE_ARRAY];
 int (*max_entries)[1];
 unsigned int *key;
 struct rc_shared *value;
 int (*pinning)[1];
} uc1_redis_state __attribute__((weak, visibility("default"), section(".maps"), used));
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
struct {
 int (*type)[BPF_MAP_TYPE_LRU_HASH];
 int (*max_entries)[RC_BYTES / (sizeof(struct rc_key) + sizeof(struct rc_entry))];
 struct rc_key *key;
 struct rc_entry *value;
 int (*pinning)[1];
} uc1_redis_cache __attribute__((weak, visibility("default"), section(".maps"), used));

static inline struct rc_shared *rc_state(void)
{
 unsigned int key = 0;
 struct rc_shared *s = ((void *(*)(const void *, const void *))
  (unsigned long)BPF_FUNC_map_lookup_elem)(&uc1_redis_state, &key);
 if (!s) return NULL;
 if (cmpxchg(&s->initialized, 0, 1) == 0) {
  __mutex_init(&s->mutex, "uc1_redis_mutex", NULL);
  smp_store_release(&s->initialized, 2);
 } else {
  while (smp_load_acquire(&s->initialized) != 2) cpu_relax();
 }
 return s;
}
#define uc1_redis_mutex (s->mutex)
#define uc1_redis_epoch (s->epoch)
#define uc1_redis_writers (s->writers)
#define uc1_redis_disabled (s->disabled)

static inline void rc_invalidate(struct rc_shared *s) { s->epoch++; }
static inline void rc_disable(struct rc_shared *s) { rc_invalidate(s); s->disabled = true; }

static inline struct rc_connection *rc_connection(struct rc_shared *s, struct sock *sk, bool create)
{
 u64 key = sock_gen_cookie(sk);
 struct rc_connection *c = ((void *(*)(const void *, const void *))
  (unsigned long)BPF_FUNC_map_lookup_elem)(&uc1_redis_sock, &key);
 if (!c && create) {
  unsigned int zero = 0;
  const struct rc_connection *empty = ((void *(*)(const void *, const void *))
   (unsigned long)BPF_FUNC_map_lookup_elem)(&uc1_redis_zero, &zero);
  if (empty) {
   ((long (*)(const void *, const void *, const void *, unsigned long))
    (unsigned long)BPF_FUNC_map_update_elem)(&uc1_redis_sock, &key, empty, BPF_NOEXIST);
   c = ((void *(*)(const void *, const void *))(unsigned long)BPF_FUNC_map_lookup_elem)
    (&uc1_redis_sock, &key);
  }
 }
 if (!c && create) rc_disable(s);
 return c;
}

static inline struct rc_entry *rc_lookup(struct rc_shared *s, const unsigned char *p, unsigned int n)
{
 struct rc_key key = {};
 struct rc_entry *e;
 if (n > RC_KEY) return NULL;
 key.length = n;
 memcpy(key.data, p, n);
 e = ((void *(*)(const void *, const void *))(unsigned long)BPF_FUNC_map_lookup_elem)
  (&uc1_redis_cache, &key);
 /* The fast path serves only a present, current, small reply. */
 if (!e || e->epoch != s->epoch || !e->reply_length || e->reply_length > RC_VALUE + 32) return NULL;
 return e;
}

static inline void rc_fill(struct rc_shared *s, struct rc_connection *c,
 struct rc_request *r, const unsigned char *reply, unsigned int n)
{
 struct rc_key key = {};
 unsigned int at = 1;
 int value;
 if (!n || n > sizeof(c->scratch.data) || r->length > RC_KEY ||
  reply[0] != '$' || rc_number(reply, n, &at, &value) != 1 ||
  value < 0 || value > RC_VALUE || n != at + value + 2) return;
 key.length = r->length;
 memcpy(key.data, r->key, r->length);
 c->scratch.epoch = s->epoch;
 c->scratch.reply_length = n;
 memcpy(c->scratch.data, reply, n);
 /* Failure just leaves a miss; it cannot fabricate a Redis value. The LRU
  * map bounds payload capacity, excluding kernel map bookkeeping. */
 ((long (*)(const void *, const void *, const void *, unsigned long))
  (unsigned long)BPF_FUNC_map_update_elem)(&uc1_redis_cache, &key, &c->scratch, BPF_ANY);
}

static inline int rc_classify(const struct rc_command *cmd)
{
 if (cmd->count == 2 && rc_word(cmd->arg[0], cmd->size[0], "GET")) return RC_GET;
 if (cmd->count == 3 && rc_word(cmd->arg[0], cmd->size[0], "SET")) return RC_SET;
 if ((cmd->count == 1 && rc_word(cmd->arg[0], cmd->size[0], "PING")) ||
  (cmd->count == 4 && rc_word(cmd->arg[0], cmd->size[0], "CLIENT") &&
   rc_word(cmd->arg[1], cmd->size[1], "SETINFO"))) return RC_OTHER;
 return -1;
}

static inline void rc_input(struct rc_shared *s, struct rc_connection *c,
 const unsigned char *p, unsigned int n)
{
 if (n > RC_FRAME - c->input_length) { rc_disable(s); return; }
 memcpy(c->input + c->input_length, p, n);
 c->input_length += n;
 while (c->input_length) {
  struct rc_command cmd;
  struct rc_request *r;
  int length = rc_command_frame(c->input, c->input_length, &cmd), kind;
  if (length <= 0 || c->pending == RC_PENDING) { rc_disable(s); return; }
  kind = rc_classify(&cmd);
  if (kind < 0 || (kind != RC_OTHER && cmd.size[1] > RC_KEY)) { rc_disable(s); return; }
  r = &c->requests[c->tail++ & (RC_PENDING - 1)];
  r->kind = kind;
  r->length = 0;
  if (kind != RC_OTHER) {
   r->length = cmd.size[1];
   memcpy(r->key, cmd.arg[1], r->length);
  }
  if (kind != RC_GET) { rc_invalidate(s); s->writers++; }
  r->epoch = s->epoch;
  c->pending++;
  c->input_length -= length;
  memmove(c->input, c->input + length, c->input_length);
 }
}

static inline void rc_output(struct rc_shared *s, struct rc_connection *c,
 const unsigned char *p, unsigned int n)
{
 if (n > RC_FRAME - c->output_length) { rc_disable(s); return; }
 memcpy(c->output + c->output_length, p, n);
 c->output_length += n;
 while (c->output_length) {
  struct rc_request *r;
  int length = rc_reply_frame(c->output, c->output_length);
  if (!length) return;
  if (length < 0 || !c->pending) { rc_disable(s); return; }
  r = &c->requests[c->head++ & (RC_PENDING - 1)];
  if (r->kind != RC_GET) s->writers--;
  else if (!s->writers && r->epoch == s->epoch) rc_fill(s, c, r, c->output, length);
  c->pending--;
  c->output_length -= length;
  memmove(c->output, c->output + length, c->output_length);
 }
}

static inline bool rc_server(struct sock *sk)
{
 return (sk->sk_family == AF_INET || sk->sk_family == AF_INET6) && inet_sk(sk)->inet_num == 6379;
}

static inline void rc_forget(struct rc_shared *s, struct sock *sk)
{
 struct rc_connection *c;
 mutex_lock(&s->mutex);
 c = rc_connection(s, sk, false);
 if (c) {
  unsigned int i;
  for (i = 0; i < RC_PENDING; i++) {
   if (i == c->pending) break;
   if (c->requests[(c->head + i) & (RC_PENDING - 1)].kind != RC_GET) rc_disable(s);
  }
  u64 key = sock_gen_cookie(sk);
  ((long (*)(const void *, const void *))(unsigned long)BPF_FUNC_map_delete_elem)
   (&uc1_redis_sock, &key);
 }
 mutex_unlock(&s->mutex);
}
