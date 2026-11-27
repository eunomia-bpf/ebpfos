/* SPDX-License-Identifier: GPL-2.0-only */
/* Included in the flat proposed tcp.c, after tcp_sendmsg_locked. All entry
 * objects declare the same pinned array map. Existing libbpf must reuse its
 * single allocation; that identity still needs a real loader observation.
 */
enum rc_kind { RC_GET, RC_SET, RC_OTHER };
struct rc_request {
	struct list_head link;
	unsigned long epoch;
	unsigned int length;
	enum rc_kind kind;
	unsigned char key[RC_KEY];
};
struct rc_connection {
	struct rb_node node;
	struct sock *sk;
	struct list_head requests;
	unsigned int pending, input_length, output_length;
	unsigned int fast_length, fast_sent, fast_request;
	unsigned char input[RC_FRAME], output[RC_FRAME], peek[RC_FRAME];
	unsigned char fast[RC_VALUE + 32];
};
struct rc_entry {
	struct rb_node node;
	struct list_head lru;
	unsigned int key_length, reply_length;
	unsigned char data[];
};

struct rc_shared {
	unsigned int initialized;
	struct mutex mutex;
	struct rb_root connections, cache;
	struct list_head lru;
	unsigned long epoch, bytes, writers;
	bool disabled;
};

/* Standard BTF map declaration. No new compiler role or Native symbol is
 * asserted for this storage. LIBBPF_PIN_BY_NAME is 1 in the existing libbpf.
 */
struct {
	int (*type)[BPF_MAP_TYPE_ARRAY];
	int (*max_entries)[1];
	unsigned int *key;
	struct rc_shared *value;
	int (*pinning)[1];
} uc1_redis_state __attribute__((weak, visibility("default"), section(".maps"), used));

static inline struct rc_shared *rc_state(void)
{
	unsigned int key = 0;
	struct rc_shared *s = ((void *(*)(const void *, const void *))
		(unsigned long)BPF_FUNC_map_lookup_elem)(&uc1_redis_state, &key);
	if (!s) return NULL;
	if (cmpxchg(&s->initialized, 0, 1) == 0) {
		/* Frozen DEBUG_LOCK_ALLOC/DEBUG_MUTEXES are both disabled;
		 * __mutex_init is the source's ordinary inline initializer. */
		__mutex_init(&s->mutex, "uc1_redis_mutex", NULL);
		INIT_LIST_HEAD(&s->lru);
		smp_store_release(&s->initialized, 2);
	} else {
		/* Never let an unobserved writer bypass a concurrent first-use
		 * initialization and subsequently race a newly enabled cache. */
		while (smp_load_acquire(&s->initialized) != 2) cpu_relax();
	}
	return s;
}

#define uc1_redis_mutex (s->mutex)
#define uc1_redis_connections (s->connections)
#define uc1_redis_cache (s->cache)
#define uc1_redis_lru (s->lru)
#define uc1_redis_epoch (s->epoch)
#define uc1_redis_bytes (s->bytes)
#define uc1_redis_writers (s->writers)
#define uc1_redis_disabled (s->disabled)

static inline void rc_drop_entry(struct rc_shared *s, struct rc_entry *e)
{
	rb_erase(&e->node, &uc1_redis_cache);
	list_del(&e->lru);
	uc1_redis_bytes -= sizeof(*e) + e->key_length + e->reply_length;
	kfree(e);
}

static inline void rc_invalidate(struct rc_shared *s)
{
	uc1_redis_epoch++;
	while (!list_empty(&uc1_redis_lru))
		rc_drop_entry(s, list_first_entry(&uc1_redis_lru, struct rc_entry, lru));
}

static inline void rc_disable(struct rc_shared *s)
{
	rc_invalidate(s);
	uc1_redis_disabled = true;
}

static inline struct rc_connection *rc_connection(struct rc_shared *s, struct sock *sk, bool create)
{
	struct rb_node **link = &uc1_redis_connections.rb_node, *parent = NULL;
	struct rc_connection *c;
	while (*link) {
		parent = *link;
		c = rb_entry(parent, struct rc_connection, node);
		if (sk == c->sk) return c;
		link = (unsigned long)sk < (unsigned long)c->sk ? &parent->rb_left : &parent->rb_right;
	}
	if (!create) return NULL;
	c = kzalloc(sizeof(*c), GFP_KERNEL);
	if (!c) { rc_disable(s); return NULL; }
	c->sk = sk;
	INIT_LIST_HEAD(&c->requests);
	rb_link_node(&c->node, parent, link);
	rb_insert_color(&c->node, &uc1_redis_connections);
	return c;
}

static inline int rc_compare(struct rc_entry *e, const unsigned char *key, unsigned int n)
{
	int order = memcmp(key, e->data, min(n, e->key_length));
	return order ? order : (n > e->key_length) - (n < e->key_length);
}

static inline struct rc_entry *rc_lookup(struct rc_shared *s, const unsigned char *key, unsigned int n)
{
	struct rb_node *node = uc1_redis_cache.rb_node;
	while (node) {
		struct rc_entry *e = rb_entry(node, struct rc_entry, node);
		int order = rc_compare(e, key, n);
		if (!order) return e;
		node = order < 0 ? node->rb_left : node->rb_right;
	}
	return NULL;
}

static inline void rc_fill(struct rc_shared *s, struct rc_request *r, const unsigned char *reply, unsigned int n)
{
	struct rb_node **link, *parent = NULL;
	struct rc_entry *e;
	unsigned int at = 1;
	unsigned long bytes;
	int value;
	if (reply[0] != '$' || rc_number(reply, n, &at, &value) != 1 ||
	    value < 0 || value > RC_VALUE || n != at + value + 2) return;
	e = rc_lookup(s, r->key, r->length);
	if (e) rc_drop_entry(s, e);
	bytes = sizeof(*e) + r->length + n;
	while (uc1_redis_bytes + bytes > RC_BYTES && !list_empty(&uc1_redis_lru))
		rc_drop_entry(s, list_first_entry(&uc1_redis_lru, struct rc_entry, lru));
	e = kmalloc(bytes, GFP_KERNEL);
	if (!e) return;
	e->key_length = r->length;
	e->reply_length = n;
	memcpy(e->data, r->key, r->length);
	memcpy(e->data + r->length, reply, n);
	link = &uc1_redis_cache.rb_node;
	while (*link) {
		parent = *link;
		link = rc_compare(rb_entry(parent, struct rc_entry, node), r->key, r->length) < 0 ?
			&parent->rb_left : &parent->rb_right;
	}
	rb_link_node(&e->node, parent, link);
	rb_insert_color(&e->node, &uc1_redis_cache);
	list_add_tail(&e->lru, &uc1_redis_lru);
	uc1_redis_bytes += bytes;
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

/* Feed only bytes actually returned to Redis. The shared mutex prevents
 * another connection's accelerated GET between delivery and invalidation.
 */
static inline void rc_input(struct rc_shared *s, struct rc_connection *c, const unsigned char *p, unsigned int n)
{
	if (n > RC_FRAME - c->input_length) { rc_disable(s); return; }
	memcpy(c->input + c->input_length, p, n);
	c->input_length += n;
	while (c->input_length) {
		struct rc_command cmd;
		struct rc_request *r;
		int length = rc_command_frame(c->input, c->input_length, &cmd), kind;
		if (!length) {
			/* An incomplete command may already be a mutation. Do not
			 * cache across bytes not yet classified. Resume only after
			 * closing/restarting this candidate; never guess a boundary. */
			rc_disable(s); return;
		}
		if (length < 0 || c->pending == RC_PENDING) { rc_disable(s); return; }
		kind = rc_classify(&cmd);
		if (kind < 0 || (kind != RC_OTHER && cmd.size[1] > RC_KEY)) { rc_disable(s); return; }
		r = kzalloc(sizeof(*r), GFP_KERNEL);
		if (!r) { rc_disable(s); return; }
		r->kind = kind;
		if (kind != RC_OTHER) {
			r->length = cmd.size[1];
			memcpy(r->key, cmd.arg[1], r->length);
		}
		if (kind != RC_GET) { rc_invalidate(s); uc1_redis_writers++; }
		r->epoch = uc1_redis_epoch;
		list_add_tail(&r->link, &c->requests);
		c->pending++;
		c->input_length -= length;
		memmove(c->input, c->input + length, c->input_length);
	}
}

/* Feed only bytes actually accepted by TCP, including short write prefixes.
 * A pending request remains a per-connection barrier until the entire reply
 * is enqueued, so a cache reply cannot overtake Redis's own earlier reply.
 */
static inline void rc_output(struct rc_shared *s, struct rc_connection *c, const unsigned char *p, unsigned int n)
{
	if (n > RC_FRAME - c->output_length) { rc_disable(s); return; }
	memcpy(c->output + c->output_length, p, n);
	c->output_length += n;
	while (c->output_length) {
		struct rc_request *r;
		int length = rc_reply_frame(c->output, c->output_length);
		if (!length) return;
		if (length < 0 || list_empty(&c->requests)) { rc_disable(s); return; }
		r = list_first_entry(&c->requests, struct rc_request, link);
		if (r->kind != RC_GET) uc1_redis_writers--;
		else if (!uc1_redis_writers && r->epoch == uc1_redis_epoch)
			rc_fill(s, r, c->output, length);
		list_del(&r->link);
		c->pending--;
		kfree(r);
		c->output_length -= length;
		memmove(c->output, c->output + length, c->output_length);
	}
}

static inline bool rc_server(struct sock *sk)
{
	return (sk->sk_family == AF_INET || sk->sk_family == AF_INET6) &&
	       inet_sk(sk)->inet_num == 6379;
}

static inline void rc_forget(struct rc_shared *s, struct sock *sk)
{
	struct rc_connection *c;
	mutex_lock(&uc1_redis_mutex);
	c = rc_connection(s, sk, false);
	if (c) {
		while (!list_empty(&c->requests)) {
			struct rc_request *r = list_first_entry(&c->requests, struct rc_request, link);
			/* A disconnected writer may still have been applied by
			 * Redis; do not infer its completion from close(). */
			if (r->kind != RC_GET) rc_disable(s);
			list_del(&r->link); kfree(r);
		}
		rb_erase(&c->node, &uc1_redis_connections);
		kfree(c);
	}
	if (RB_EMPTY_ROOT(&uc1_redis_connections)) rc_invalidate(s);
	mutex_unlock(&uc1_redis_mutex);
}
