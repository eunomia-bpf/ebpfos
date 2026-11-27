/* SPDX-License-Identifier: GPL-2.0-only */
/* Untimed real-Redis integrity client. Run AFTER the measured GET window:
 * the final MGET oracle intentionally takes the unsupported-command fallback.
 */
#include <arpa/inet.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <unistd.h>
#include "protocol.h"

struct connection { int fd; unsigned int used; unsigned char data[RC_FRAME]; };

static void fail(const char *step)
{
	fprintf(stderr,"Redis integrity failed: %s (errno %d)\n",step,errno);
	exit(1);
}

static struct connection connect_redis(void)
{
	struct connection c = { .fd = socket(AF_INET, SOCK_STREAM, 0) };
	struct sockaddr_in address = { .sin_family = AF_INET, .sin_port = htons(6379) };
	struct timeval timeout = { .tv_sec = 30 };
	if (c.fd < 0) fail("socket");
	address.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
	if (setsockopt(c.fd,SOL_SOCKET,SO_RCVTIMEO,&timeout,sizeof(timeout)) ||
	    setsockopt(c.fd,SOL_SOCKET,SO_SNDTIMEO,&timeout,sizeof(timeout)) ||
	    connect(c.fd,(struct sockaddr *)&address,sizeof(address))) fail("connect/options");
	return c;
}

static void write_all(struct connection *c, const unsigned char *p, size_t n)
{
	while (n) {
		ssize_t sent = send(c->fd,p,n,MSG_NOSIGNAL);
		if (sent < 0 && errno == EINTR) continue;
		if (sent <= 0) fail("send");
		p += sent; n -= sent;
	}
}

static unsigned int reply(struct connection *c, unsigned char *destination)
{
	for (;;) {
		int n = rc_reply_frame(c->data,c->used);
		if (n < 0) fail("malformed reply");
		if (n) {
			memcpy(destination,c->data,n);
			c->used -= n;
			memmove(c->data,c->data+n,c->used);
			return n;
		}
		if (c->used == sizeof(c->data)) fail("reply larger than diagnostic buffer");
		ssize_t got = recv(c->fd,c->data+c->used,sizeof(c->data)-c->used,0);
		if (got < 0 && errno == EINTR) continue;
		if (got <= 0) fail("receive");
		c->used += got;
	}
}

static unsigned int command(unsigned char *out, const char *name,
	const unsigned char *key, unsigned int key_size,
	const unsigned char *value, unsigned int value_size)
{
	unsigned int at = sprintf((char *)out,"*%d\r\n$%zu\r\n%s\r\n$%u\r\n",
		value ? 3 : 2,strlen(name),name,key_size);
	memcpy(out+at,key,key_size); at += key_size;
	memcpy(out+at,"\r\n",2); at += 2;
	if (value) {
		at += sprintf((char *)out+at,"$%u\r\n",value_size);
		memcpy(out+at,value,value_size); at += value_size;
		memcpy(out+at,"\r\n",2); at += 2;
	}
	return at;
}

static void set(struct connection *c, const unsigned char *key, unsigned int n,
	const unsigned char *value, unsigned int size)
{
	unsigned char wire[RC_FRAME],answer[RC_FRAME];
	write_all(c,wire,command(wire,"SET",key,n,value,size));
	if (reply(c,answer) != 5 || memcmp(answer,"+OK\r\n",5)) fail("SET acknowledgement");
}

static unsigned int get(struct connection *c, const unsigned char *key, unsigned int n,
	const unsigned char *expected, unsigned int size, unsigned char *wire_reply)
{
	unsigned char wire[RC_FRAME];
	unsigned int at = 1;
	int value_size;
	write_all(c,wire,command(wire,"GET",key,n,NULL,0));
	unsigned int got = reply(c,wire_reply);
	if (wire_reply[0] != '$' || rc_number(wire_reply,got,&at,&value_size) != 1 ||
	    value_size != (int)size || got != at+size+2 ||
	    memcmp(wire_reply+at,expected,size)) fail("GET value");
	return got;
}

int main(void)
{
	struct connection a = connect_redis(), b = connect_redis();
	const unsigned char key_a[] = {'u','c','1',':',0,'a'};
	const unsigned char key_b[] = {'u','c','1',':',0,'b'};
	unsigned char old[256],changed[256],other[256];
	unsigned char reference_a[RC_FRAME],reference_b[RC_FRAME],answer[RC_FRAME],wire[RC_FRAME];
	unsigned int i,na,nb,checks=0;
	for (i=0;i<sizeof(old);i++) { old[i]=i; changed[i]=255-i; other[i]=i^85; }
	set(&a,key_a,sizeof(key_a),old,sizeof(old));
	na=get(&a,key_a,sizeof(key_a),old,sizeof(old),reference_a); checks++;
	for (i=0;i<16;i++) {
		unsigned int n=get(&a,key_a,sizeof(key_a),old,sizeof(old),answer);
		if (n != na || memcmp(answer,reference_a,na)) fail("repeated GET differs from first reply");
		checks++;
	}
	/* A SET on another connection must invalidate the old cached value. */
	set(&b,key_a,sizeof(key_a),changed,sizeof(changed));
	na=get(&b,key_a,sizeof(key_a),changed,sizeof(changed),reference_a); checks++;
	get(&a,key_a,sizeof(key_a),changed,sizeof(changed),answer); checks++;
	set(&b,key_b,sizeof(key_b),other,sizeof(other));
	na=get(&a,key_a,sizeof(key_a),changed,sizeof(changed),reference_a); checks++;
	nb=get(&a,key_b,sizeof(key_b),other,sizeof(other),reference_b); checks++;
	/* Distinct binary values make swapped/repeated pipelined replies visible. */
	unsigned int at=command(wire,"GET",key_a,sizeof(key_a),NULL,0);
	at+=command(wire+at,"GET",key_b,sizeof(key_b),NULL,0);
	write_all(&a,wire,at);
	if (reply(&a,answer)!=na || memcmp(answer,reference_a,na)) fail("pipeline reply A");
	if (reply(&a,answer)!=nb || memcmp(answer,reference_b,nb)) fail("pipeline reply B");
	checks+=2;
	/* MGET always goes to Redis; it is not a cache-generated oracle. Its array
	 * consists of the same two RESP bulk replies, in the requested order. */
	at=command(wire,"MGET",key_a,sizeof(key_a),key_b,sizeof(key_b));
	write_all(&b,wire,at);
	unsigned int got=reply(&b,answer);
	if (got!=4+na+nb || memcmp(answer,"*2\r\n",4) ||
	    memcmp(answer+4,reference_a,na) || memcmp(answer+4+na,reference_b,nb))
		fail("Redis MGET oracle differs from prior GET replies");
	checks++;
	close(a.fd); close(b.fd);
	printf("{\"status\":\"pass\",\"value_checks\":%u,\"cross_connection_set\":true,"
	       "\"binary_keys_values\":true,\"ordered_pipeline\":true,\"redis_mget_oracle\":true,"
	       "\"cache_hit_or_kernel_entry_claim\":false}\n",checks);
	return 0;
}
