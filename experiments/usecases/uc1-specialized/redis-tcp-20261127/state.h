/* SPDX-License-Identifier: GPL-2.0-only */
/* Component state is owned by standard BPF maps. No Linux heap pointer is
 * persisted in a map value and subsequently reinterpreted by this source. */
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
};
struct rc_shared {
 unsigned int initialized;
 struct mutex mutex;
 unsigned long epoch, writers;
 bool disabled;
 struct rc_entry scratch;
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

static inline struct rc_entry *rc_lookup(struct rc_shared *s, const unsigned char *p, unsigned int n, unsigned int *reply_length)
{
 struct rc_key key = {};
 struct rc_entry *e;
 if (n > RC_KEY) return NULL;
 key.length = n;
 memcpy(key.data, p, n);
 e = ((void *(*)(const void *, const void *))(unsigned long)BPF_FUNC_map_lookup_elem)
  (&uc1_redis_cache, &key);
 /* The fast path serves only a present, current, small reply. */
 if (!e || e->epoch != s->epoch) return NULL;
 unsigned int length = e->reply_length;
 if (!length || length > RC_VALUE + 32) return NULL;
 *reply_length = length;
 return e;
}

/* One traversal of the existing 1..544-byte value selects its body or tail.
 * Masks describe the two address spans without a non-power-of-two modulo. */
struct rc_value_copy { unsigned char *to; const unsigned char *from; unsigned int begin; };
static __attribute__((__noinline__)) long rc_value_copy_step(unsigned int iteration, void *context)
{
 struct rc_value_copy *c = context;
 unsigned int at = c->begin + iteration;
 if (at & RC_VALUE) {
  unsigned int i = RC_VALUE + (at & 31);
  c->to[i] = c->from[i];
 } else {
  unsigned int i = at & (RC_VALUE - 1);
  c->to[i] = c->from[i];
 }
 return 0;
}
static inline void rc_copy_value(unsigned char *to, const unsigned char *from, unsigned int n)
{
 struct rc_value_copy copy = { .to = to, .from = from };
 rc_value_copy_step(0, &copy);
 copy.begin = 1;
 RC_LOOP(n - 1, rc_value_copy_step, &copy);
}

static inline void rc_fill(struct rc_shared *s,
 struct rc_request *r, const unsigned char *reply, unsigned int n)
{
 struct rc_key key = {};
 unsigned int at = 1, key_length = r->length;
 int value;
 if (!n || n > sizeof(s->scratch.data) || key_length > RC_KEY ||
  reply[0] != '$' || rc_number(reply, n, &at, &value) != 1 ||
  value < 0 || value > RC_VALUE || n != at + value + 2) return;
 key.length = key_length;
 memcpy(key.data, r->key, key_length);
 s->scratch.epoch = s->epoch;
 s->scratch.reply_length = n;
 rc_copy_value(s->scratch.data, reply, n);
 /* Failure just leaves a miss; it cannot fabricate a Redis value. The LRU
  * map bounds payload capacity, excluding kernel map bookkeeping. */
 ((long (*)(const void *, const void *, const void *, unsigned long))
  (unsigned long)BPF_FUNC_map_update_elem)(&uc1_redis_cache, &key, &s->scratch, BPF_ANY);
}

/* Both streams compact toward the start. Count copied bytes with a signed
 * difference instead of passing an unsigned subtraction to generic memmove;
 * the complete frame is within used bytes on every successful parse. */
struct rc_compact_scan { unsigned char *p; unsigned int consumed, begin; };
static __attribute__((__noinline__)) long rc_compact_step(unsigned int iteration, void *context)
{
 struct rc_compact_scan *c = context;
 unsigned int i = c->begin + iteration;
 c->p[rc_frame_index(i)] = c->p[rc_frame_index(c->consumed + i)];
 return 0;
}
static __attribute__((__noinline__)) unsigned int rc_compact(unsigned char *p, unsigned int used,
 unsigned int consumed)
{
 int remaining = (int)used - (int)consumed;
 struct rc_compact_scan scan = { .p = p, .consumed = consumed };
 if (remaining <= 0) return 0;
 rc_compact_step(0, &scan);
 scan.begin = 1;
 RC_LOOP(remaining - 1, rc_compact_step, &scan);
 return remaining;
}

static inline void rc_input(struct rc_shared *s, struct rc_connection *c,
 const unsigned char *p, unsigned int n)
{
 unsigned int used = c->input_length;
 if (n > RC_FRAME || used > RC_FRAME - n) { rc_disable(s); return; }
 memcpy(c->input + used, p, n);
 used += n;
 c->input_length = used;
 while (used) {
  struct rc_command cmd;
  struct rc_request *r;
  int length = rc_command_frame(c->input, used, &cmd), kind;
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
  used = rc_compact(c->input, used, length);
  c->input_length = used;
 }
}

/* Each successful reply consumes at least one byte from the staging window.
 * A single existing iterator traverses frames without a C back edge. */
struct rc_output_scan { struct rc_shared *shared; struct rc_connection *connection; };
static __attribute__((__noinline__)) long rc_output_step(unsigned int iteration, void *context)
{
 struct rc_output_scan *scan = context;
 struct rc_shared *s = scan->shared;
 struct rc_connection *c = scan->connection;
 unsigned int used = c->output_length;
 struct rc_request *r;
 int length;
 (void)iteration;
 if (!used) return 1;
 length = rc_reply_frame(c->output, used);
 if (!length) return 1;
 if (length < 0 || !c->pending) { rc_disable(s); return 1; }
 r = &c->requests[c->head++ & (RC_PENDING - 1)];
 if (r->kind != RC_GET) s->writers--;
 else if (!s->writers && r->epoch == s->epoch) rc_fill(s, r, c->output, length);
 c->pending--;
 used = rc_compact(c->output, used, length);
 c->output_length = used;
 return used ? 0 : 1;
}
static inline void rc_output(struct rc_shared *s, struct rc_connection *c,
 const unsigned char *p, unsigned int n)
{
 unsigned int used = c->output_length;
 struct rc_output_scan scan = { .shared = s, .connection = c };
 if (n > RC_FRAME || used > RC_FRAME - n) { rc_disable(s); return; }
 memcpy(c->output + used, p, n);
 used += n;
 c->output_length = used;
 if (used && !rc_output_step(0, &scan))
  RC_LOOP(used - 1, rc_output_step, &scan);
}

static inline bool rc_server(struct sock *sk)
{
 /* The version is bound only to the Redis server's cgroup. This retained
  * standalone process has no outbound TCP/replication connections; peer
  * clients are outside the scope. No port/family cast is needed. */
 (void)sk;
 return true;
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
