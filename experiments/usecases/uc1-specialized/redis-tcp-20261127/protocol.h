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

struct rc_command {
	const unsigned char *arg[4];
	unsigned int size[4], count;
};

static inline int rc_number(const unsigned char *p, unsigned int n,
			    unsigned int *at, int *value)
{
	unsigned int i = *at, v = 0;
	int negative = 0;
	if (i == n) return 0;
	if (p[i] == '-') { negative = 1; i++; }
	if (i == n) return 0;
	if (p[i] < '0' || p[i] > '9') return -1;
	for (; i < n && p[i] >= '0' && p[i] <= '9'; i++) {
		if (v > RC_FRAME) return -1;
		v = v * 10 + p[i] - '0';
	}
	if (i == n || i + 1 == n) return 0;
	if (p[i] != '\r' || p[i+1] != '\n') return -1;
	*at = i + 2;
	*value = negative ? -(int)v : (int)v;
	return 1;
}

static inline int rc_command_frame(const unsigned char *p, unsigned int n,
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
		if (at == n) return 0;
		if (p[at++] != '$') return -1;
		status = rc_number(p, n, &at, &size);
		if (status <= 0) return status;
		if (size < 0 || size > RC_FRAME) return -1;
		if ((unsigned int)size + 2 > n - at) return 0;
		command->arg[i] = p + at;
		command->size[i] = size;
		at += size;
		if (p[at] != '\r' || p[at+1] != '\n') return -1;
		at += 2;
	}
	return at;
}

static inline int rc_word(const unsigned char *p, unsigned int n, const char *word)
{
	unsigned int i;
	for (i = 0; i < n; i++)
		if (!word[i] || (p[i] & ~32U) != (unsigned char)word[i]) return 0;
	return !word[n];
}

/* No recursive call or artificial loop cap: a RESP2 array contributes its
 * children to the remaining-object count, bounded by the actual input size.
 */
static inline int rc_reply_frame(const unsigned char *p, unsigned int n)
{
	unsigned int at = 0, remaining = 1;
	int size, status;
	while (remaining) {
		unsigned char kind;
		if (at == n) return 0;
		kind = p[at++];
		remaining--;
		if (kind == '+' || kind == '-' || kind == ':') {
			while (at < n && p[at] != '\r') at++;
			if (at == n || at + 1 == n) return 0;
			if (p[at+1] != '\n') return -1;
			at += 2;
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
			if ((unsigned int)size + 2 > n - at) return 0;
			at += size;
			if (p[at] != '\r' || p[at+1] != '\n') return -1;
			at += 2;
		}
	}
	return at;
}
