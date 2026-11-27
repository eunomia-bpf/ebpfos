/* SPDX-License-Identifier: GPL-2.0-only */
/* RESP2 stream framing, with binary bulk strings. 0 means incomplete;
 * -1 means outside this candidate's supported framing; positive is length.
 * These limits describe this cache, never truncate a Redis command/reply.
 */
#define RC_FRAME 4096
#define RC_KEY 128
#define RC_VALUE 512
#define RC_PENDING 64
#define RC_BYTES (64UL * 1024 * 1024)

enum rc_kind { RC_GET, RC_SET, RC_OTHER };

struct rc_command {
	const unsigned char *arg[4];
	unsigned int size[4], count;
};

/* Every caller supplies at most RC_FRAME bytes, and existing framing guards
 * establish index < n before each access. This address representation is
 * therefore the identity on reachable accesses; cursors and lengths never
 * wrap and no parsing/copying loop is capped. */
static inline __attribute__((always_inline)) unsigned int rc_frame_index(unsigned int index)
{
	return index & (RC_FRAME - 1);
}

/* Use the frozen kernel's existing bounded callback iterator. The host
 * protocol diagnostic supplies the same iterator's reachable-input semantics. */
#ifndef RC_LOOP
#define RC_LOOP(n, cb, ctx) \
 ((long (*)(unsigned int, long (*)(unsigned int, void *), void *, unsigned long)) \
  (unsigned long)BPF_FUNC_loop)((n), (cb), (ctx), 0)
#endif

/* Arbitrarily many leading zeros do not change the decimal accumulator. */
struct rc_zero_scan { const unsigned char *p; unsigned int n, at, begin; };
static __attribute__((__noinline__)) long rc_zero_step(unsigned int iteration, void *context)
{
 struct rc_zero_scan *c = context;
 unsigned int at = c->begin + iteration;
 if (at >= c->n || c->p[rc_frame_index(at)] != '0') return 1;
 c->at = at + 1;
 return 0;
}
struct rc_line_scan { const unsigned char *p; unsigned int n, at, begin; int status; };
static __attribute__((__noinline__)) long rc_line_step(unsigned int iteration, void *context)
{
 struct rc_line_scan *c = context;
 unsigned int at = c->begin + iteration;
 if (at < c->n && c->p[rc_frame_index(at)] != '\r') {
  c->at = at + 1;
  return 0;
 }
 if (at >= c->n || c->n - at < 2) return 1;
 if (c->p[rc_frame_index(at + 1)] != '\n') c->status = -1;
 else { c->at = at + 2; c->status = 1; }
 return 1;
}

static inline __attribute__((always_inline)) int rc_number(const unsigned char *p, unsigned int n,
			    unsigned int *at, int *value)
{
	unsigned int i = *at, v = 0;
	int negative = 0;
	if (i >= n) return 0;
	if (p[rc_frame_index(i)] == '-') { negative = 1; i++; }
	if (i >= n) return 0;
	if (p[rc_frame_index(i)] < '0' || p[rc_frame_index(i)] > '9') return -1;
 struct rc_zero_scan scan = { .p = p, .n = n, .at = i, .begin = i };
 if (!rc_zero_step(0, &scan)) {
  scan.begin = scan.at;
  RC_LOOP(n - 1, rc_zero_step, &scan);
 }
 i = scan.at;
 /* Once nonzero, five digits make v >= 10000. The existing v>4096
  * guard rejects a sixth digit; its delimiter still needs inspection. */
 #pragma unroll
 for (unsigned int digit = 0; digit < 6; digit++) {
  unsigned char byte;
  if (i >= n) return 0;
  byte = p[rc_frame_index(i)];
  if (byte >= '0' && byte <= '9') {
   if (v > RC_FRAME) return -1;
   v = v * 10 + byte - '0';
   i++;
   continue;
  }
  if (n - i < 2) return 0;
  if (byte != '\r' || p[rc_frame_index(i + 1)] != '\n') return -1;
  *at = i + 2;
  *value = negative ? -(int)v : (int)v;
  return 1;
 }
 return -1;
}

static __attribute__((__noinline__)) int rc_command_frame(const unsigned char *p, unsigned int n,
				   struct rc_command *command)
{
	unsigned int at = 1, i;
	int count, size, status;
	if (!n) return 0;
	if (p[0] != '*') return -1;
	status = rc_number(p, n, &at, &count);
	if (status <= 0) return status;
	if (count < 1 || count > 4) return -1;
	command->count = count;
	for (i = 0; i < count; i++) {
		unsigned int end;
		if (at >= n) return 0;
		if (p[rc_frame_index(at++)] != '$') return -1;
		status = rc_number(p, n, &at, &size);
		if (status <= 0) return status;
		if (size < 0 || size > RC_FRAME) return -1;
		end = at + (unsigned int)size;
		if (end + 2 > n) return 0;
		command->arg[i] = p + rc_frame_index(at);
		command->size[i] = size;
		at = end;
		if (p[rc_frame_index(at)] != '\r' || p[rc_frame_index(at+1)] != '\n') return -1;
		at += 2;
	}
	return at;
}

static inline __attribute__((always_inline)) int rc_word(const unsigned char *p, unsigned int n, const char *word)
{
	unsigned int i, length = __builtin_strlen(word);
	/* All words are source literals. Express the existing exact-word
	 * comparison with their constant extent instead of indexing a literal
	 * using a length read from a parsed request. */
	if (n != length) return 0;
	for (i = 0; i < length; i++)
		if ((p[i] & ~32U) != (unsigned char)word[i]) return 0;
	return 1;
}

/* No recursive call or artificial loop cap: a RESP2 array contributes its
 * children to the remaining-object count, bounded by the actual input size.
 */
static __attribute__((__noinline__)) int rc_reply_frame(const unsigned char *p, unsigned int n)
{
	unsigned int at = 0, remaining = 1;
	int size, status;
	while (remaining) {
		unsigned char kind;
		if (at >= n) return 0;
		kind = p[rc_frame_index(at++)];
		remaining--;
		if (kind == '+' || kind == '-' || kind == ':') {
			struct rc_line_scan scan = { .p = p, .n = n, .at = at, .begin = at };
			if (!rc_line_step(0, &scan)) {
				scan.begin = scan.at;
				RC_LOOP(n - 1, rc_line_step, &scan);
			}
			if (scan.status <= 0) return scan.status;
			at = scan.at;
			continue;
		}
		if (kind != '$' && kind != '*') return -1;
		status = rc_number(p, n, &at, &size);
		if (status <= 0) return status;
		if (size < -1 || size > RC_FRAME) return -1;
		if (size == -1) continue;
		if (kind == '*') {
			if ((unsigned int)size > RC_FRAME - remaining) return -1;
			remaining += size;
		} else {
			unsigned int end = at + (unsigned int)size;
			if (end + 2 > n) return 0;
			at = end;
			if (p[rc_frame_index(at)] != '\r' || p[rc_frame_index(at+1)] != '\n') return -1;
			at += 2;
		}
	}
	return at;
}

static inline __attribute__((always_inline)) int rc_classify(const struct rc_command *cmd)
{
 if (cmd->count == 2 && rc_word(cmd->arg[0], cmd->size[0], "GET")) return RC_GET;
 if (cmd->count == 3 && rc_word(cmd->arg[0], cmd->size[0], "SET")) return RC_SET;
 if ((cmd->count == 1 && rc_word(cmd->arg[0], cmd->size[0], "PING")) ||
  (cmd->count == 4 && rc_word(cmd->arg[0], cmd->size[0], "CLIENT") &&
   rc_word(cmd->arg[1], cmd->size[1], "SETINFO"))) return RC_OTHER;
 /* The unchanged redis-benchmark fetches these settings before its first
  * SET/GET. Forward them, invalidate, and wait for the complete array reply;
  * neither query changes the selected database or value semantics. */
 if (cmd->count == 3 && rc_word(cmd->arg[0], cmd->size[0], "CONFIG") &&
  rc_word(cmd->arg[1], cmd->size[1], "GET") &&
  (rc_word(cmd->arg[2], cmd->size[2], "SAVE") ||
   rc_word(cmd->arg[2], cmd->size[2], "APPENDONLY"))) return RC_OTHER;
 return -1;
}

