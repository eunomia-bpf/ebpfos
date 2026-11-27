/* SPDX-License-Identifier: GPL-2.0-only */
/* Host framing diagnostic, not admission or a kernel execution witness. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
/* The actual kernel helper is used only in the produced component. */
static long rc_host_loop(unsigned int n, long (*callback)(unsigned int, void *),
 void *context)
{
 unsigned int i;
 for (i = 0; i < n; i++) if (callback(i, context)) return i + 1;
 return i;
}
#define RC_LOOP(n, cb, ctx) rc_host_loop((n), (cb), (ctx))
#include "protocol.h"

static void check_zero_padded_peek(const unsigned char *input, unsigned int n)
{
	unsigned char window[RC_FRAME];
	unsigned int prefix;
	struct rc_command command;
	for (prefix = 0; prefix <= n; prefix++) {
		int exact = rc_command_frame(input, prefix, &command);
		memset(window, 0, sizeof(window));
		memcpy(window, input, prefix);
		int padded = rc_command_frame(window, sizeof(window), &command);
		/* The fast path depends only on a positive complete-frame result.
		 * A zero tail may change incomplete into invalid, never complete. */
		assert(exact > 0 ? padded == exact : padded <= 0);
		if (padded > 0) assert((unsigned int)padded <= prefix);
	}
}

int main(void)
{
	const unsigned char get[] = "*2\r\n$3\r\nGET\r\n$3\r\na\0b\r\n";
	const unsigned char set[] = "*3\r\n$3\r\nset\r\n$1\r\nk\r\n$3\r\nx\0y\r\n";
	const unsigned char reply[] = "*3\r\n+OK\r\n$3\r\na\0b\r\n*2\r\n:1\r\n$-1\r\n";
	const unsigned char pipeline[] = "+OK\r\n$3\r\nold\r\n";
	struct rc_command cmd;
	unsigned int i;
	for (i = 0; i < sizeof(get)-1; i++) assert(rc_command_frame(get, i, &cmd) == 0);
	assert(rc_command_frame(get, sizeof(get)-1, &cmd) == sizeof(get)-1);
	assert(cmd.count == 2 && cmd.size[1] == 3 && !memcmp(cmd.arg[1], "a\0b", 3));
	assert(rc_word(cmd.arg[0], cmd.size[0], "GET"));
	for (i = 0; i < sizeof(set)-1; i++) assert(rc_command_frame(set, i, &cmd) == 0);
	assert(rc_command_frame(set, sizeof(set)-1, &cmd) == sizeof(set)-1);
	assert(cmd.count == 3 && rc_word(cmd.arg[0], cmd.size[0], "SET"));
	assert(cmd.size[2] == 3 && !memcmp(cmd.arg[2], "x\0y", 3));
	for (i = 0; i < sizeof(reply)-1; i++) assert(rc_reply_frame(reply, i) == 0);
	assert(rc_reply_frame(reply, sizeof(reply)-1) == sizeof(reply)-1);
	assert(rc_reply_frame(pipeline, sizeof(pipeline)-1) == 5);
	assert(rc_reply_frame(pipeline+5, sizeof(pipeline)-6) == sizeof(pipeline)-6);
	assert(rc_command_frame((const unsigned char *)"*2\r\n$-2\r\n", 9, &cmd) == -1);
	assert(rc_reply_frame((const unsigned char *)"$-2\r\n", 5) == -1);
	assert(rc_reply_frame((const unsigned char *)"$1\r\nx!!", 7) == -1);
	const unsigned char config[] = "*3\r\n$6\r\nCONFIG\r\n$3\r\nGET\r\n$4\r\nsave\r\n";
	const unsigned char config_set[] = "*3\r\n$6\r\nCONFIG\r\n$3\r\nSET\r\n$4\r\nsave\r\n";
	const unsigned char config_reply[] = "*2\r\n$4\r\nsave\r\n$0\r\n\r\n";
	assert(rc_command_frame(config, sizeof(config)-1, &cmd) == sizeof(config)-1);
	assert(rc_classify(&cmd) == RC_OTHER);
	assert(rc_command_frame(config_set, sizeof(config_set)-1, &cmd) == sizeof(config_set)-1);
	assert(rc_classify(&cmd) == -1);
	check_zero_padded_peek(get, sizeof(get)-1);
	check_zero_padded_peek(set, sizeof(set)-1);
	check_zero_padded_peek(config, sizeof(config)-1);
	check_zero_padded_peek(config_set, sizeof(config_set)-1);
	/* Leading zeros exercise the digit loop independently of the numeric
	 * value, including a full window with no terminating CRLF. */
	unsigned char zeros[RC_FRAME];
	memset(zeros, '0', sizeof(zeros));
	zeros[0] = '*';
	check_zero_padded_peek(zeros, sizeof(zeros));
	for (i = 0; i < sizeof(config_reply)-1; i++) assert(rc_reply_frame(config_reply, i) == 0);
	assert(rc_reply_frame(config_reply, sizeof(config_reply)-1) == sizeof(config_reply)-1);
	/* Exercise the last two bytes of each existing staging window. */
	unsigned char boundary[RC_FRAME];
	unsigned int bulk = RC_FRAME - 13;
	int header = snprintf((char *)boundary, sizeof(boundary), "*1\r\n$%u\r\n", bulk);
	assert(header > 0 && (unsigned int)header + bulk + 2 == sizeof(boundary));
	memset(boundary + header, 'k', bulk);
	memcpy(boundary + sizeof(boundary) - 2, "\r\n", 2);
	assert(rc_command_frame(boundary, sizeof(boundary)-1, &cmd) == 0);
	assert(rc_command_frame(boundary, sizeof(boundary), &cmd) == sizeof(boundary));
	bulk = RC_FRAME - 9;
	header = snprintf((char *)boundary, sizeof(boundary), "$%u\r\n", bulk);
	assert(header > 0 && (unsigned int)header + bulk + 2 == sizeof(boundary));
	memset(boundary + header, 'v', bulk);
	memcpy(boundary + sizeof(boundary) - 2, "\r\n", 2);
	assert(rc_reply_frame(boundary, sizeof(boundary)-1) == 0);
	assert(rc_reply_frame(boundary, sizeof(boundary)) == sizeof(boundary));
	puts("RESP2 binary keys/values, partial and zero-padded prefixes, nested and pipelined replies: pass");
	return 0;
}
