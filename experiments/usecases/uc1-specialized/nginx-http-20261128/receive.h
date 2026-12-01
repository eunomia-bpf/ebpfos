/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RC_SERVER_PORT
#define RC_SERVER_PORT 8080
#endif
#ifndef RC_DNS_TCP
#define RC_DNS_TCP 0
#endif
#ifndef RC_HTTP_DATE
#define RC_HTTP_DATE 1
#endif
#ifndef RC_HEARTBEAT_US
#define RC_HEARTBEAT_US 50000
#endif
/* Called under the existing TCP receive serialization or accept's lock_sock.
 * Complete replies are queued before consuming their complete request. No
 * wait, user copy, task work, new hook or kernel helper is introduced. */
/* A write or any ambiguous native handoff permanently retires this template.
 * Native receive invalidation also covers already-delegated connections.
 * Configuration is initialized only before the client phase;no refill occurs. */
#if RC_MEMCACHED_MUTABLE
static __always_inline void rc_invalidate(void)
{
 unsigned int zero = 0;
 struct rc_config *cfg = ((void *(*)(const void *, const void *))
  (unsigned long)BPF_FUNC_map_lookup_elem)(&uc1_http_config, &zero);
 if (cfg && !READ_ONCE(cfg->pad)) __sync_fetch_and_or(&cfg->pad, 1);
}
#else
#define rc_invalidate() do { } while (0)
#endif
static __always_inline struct rc_connection *rc_find(struct sock *sk)
{
 u64 key = (unsigned long)sk;
 return ((void *(*)(const void *, const void *))(unsigned long)BPF_FUNC_map_lookup_elem)
  (&uc1_http_sock, &key);
}
/* Permanent delegation also ends the socket's ownership of this callback.
 * Restore the original field before handing bytes to userspace;no future
 * task-scoped close is needed for a connection which has left the fast path. */
static __always_inline void rc_detach(struct sock *sk)
{
 u64 key = (unsigned long)sk;
 write_lock_bh(&sk->sk_callback_lock);
 WRITE_ONCE(sk->sk_data_ready, sock_def_readable);
 write_unlock_bh(&sk->sk_callback_lock);
 ((long (*)(const void *, const void *))(unsigned long)BPF_FUNC_map_delete_elem)
  (&uc1_http_sock, &key);
}
static __always_inline int rc_receive(struct sock *sk, struct rc_connection *c)
{
 struct tcp_sock *tp = tcp_sk(sk);
 struct sk_buff *input, *reply;
 struct proto *prot;
 unsigned int zero = 0;
 struct rc_config *cfg;
 struct rc_stats *stats;
 unsigned char *data;
#if RC_HTTP_DATE
 struct tm tm;
 unsigned int year, weekday, month;
 u32 date_offset;
#endif
 u32 offset, request_len, response_len;

 int mss;
#if RC_DNS_TCP
 u64 now;
#endif
 if (c->blocked) return 0;
 /* Select the one server/request shape; all other bytes remain untouched. */
 if (sk->sk_num != RC_SERVER_PORT || sk->sk_rcv_saddr != htonl(INADDR_LOOPBACK)) goto delegate;
 if (sk->sk_state != TCP_ESTABLISHED || tp->urg_data ||
     (sk->sk_shutdown & (RCV_SHUTDOWN | SEND_SHUTDOWN)) || sk->sk_err)
  goto delegate;
 cfg = ((void *(*)(const void *, const void *))(unsigned long)BPF_FUNC_map_lookup_elem)
  (&uc1_http_config, &zero);
 if (!cfg) goto delegate;
 /* Use one length observation for matching, allocation and copying. The
  * template producer already limits both payloads to these fixed arrays. */
 request_len = READ_ONCE(cfg->request_len);
 response_len = READ_ONCE(cfg->response_len);
 if (!request_len || request_len > sizeof(cfg->request) ||
     response_len > sizeof(cfg->response)) goto delegate;
#if RC_HTTP_DATE
 date_offset = READ_ONCE(cfg->date_offset);
 if (date_offset > response_len || response_len - date_offset < 29) goto delegate;
#endif
#if RC_MEMCACHED_MUTABLE
 if (READ_ONCE(cfg->pad)) goto delegate;
#endif
 input = tcp_recv_skb(sk, tp->copied_seq, &offset);
 if (!input) return 1;
 if (offset > input->len || input->len - offset != request_len ||
     TCP_SKB_CB(input)->tcp_flags & TCPHDR_FIN) goto delegate;
 if (skb_copy_bits(input, offset, c->request, request_len)) goto delegate;
#if RC_DNS_TCP
 /* DNS-over-TCP length and question are exact; only its transaction ID varies. */
 if (request_len < 4 || memcmp(c->request, cfg->request, 2) ||
     memcmp(c->request + 4, cfg->request + 4, request_len - 4)) goto delegate;
#else
 if (memcmp(c->request, cfg->request, request_len)) goto delegate;
#endif
#if RC_DNS_TCP
 /* The service's idle timers see only the queries that reach it, and a connection whose
  * queries are all answered here looks idle to it (Unbound closes a connection that has
  * shown no query shortly after accept, BIND at its initial timeout). One query per
  * RC_HEARTBEAT_US goes to the service, which answers it and restarts its timers. The
  * service owns the connection until it has written that answer (write_seq moved) and has
  * read the next request: a later fast reply never passes the service's reply. */
 tcp_mstamp_refresh(tp);
 now = tp->tcp_mstamp;
 if (!c->seen) c->seen = now;
 if (c->deleg) {
  if (offset || tp->write_seq == c->wseq) goto delegate;
  c->deleg = 0;
 }
 if (now - c->seen >= RC_HEARTBEAT_US) {
  c->deleg = 1; c->wseq = tp->write_seq; c->seen = now;
  return 2;
 }
#endif
 /* Linear atomic skb uses the stock TCP headroom,checksum,queue and memory
  * accounting APIs. Nothing is consumed on allocation/memory refusal. */
 if (READ_ONCE(sk->sk_wmem_queued) >= READ_ONCE(sk->sk_sndbuf)) goto delegate;
 prot = READ_ONCE(sk->sk_prot);
 if (!prot) goto delegate;
 if (prot->stream_memory_free &&
     !INDIRECT_CALL_INET_1(prot->stream_memory_free, tcp_stream_memory_free, sk, 0))
  goto delegate;
 reply = alloc_skb_fclone(MAX_TCP_HEADER + response_len, GFP_ATOMIC);
 if (!reply) goto delegate;
 reply->truesize = SKB_TRUESIZE(skb_end_offset(reply));
 /* Keep sk_wmem_schedule's accounting predicate on the checked protocol
  * value, rather than loading a new nullable pointer inside its inline. */
 prot = READ_ONCE(sk->sk_prot);
 if (!prot) {
  __kfree_skb(reply); goto delegate;
 }
 if (prot->memory_allocated) {
  int delta = (int)reply->truesize - sk->sk_forward_alloc;
  if (delta > 0 && !__sk_mem_schedule(sk, delta, SK_MEM_SEND)) {
   __kfree_skb(reply); goto delegate;
  }
 }
 skb_reserve(reply, MAX_TCP_HEADER);
 reply->ip_summed = CHECKSUM_PARTIAL;
 INIT_LIST_HEAD(&reply->tcp_tsorted_anchor);
 data = skb_put(reply, response_len);
 memcpy(data, cfg->response, response_len);
#if RC_DNS_TCP
 /* Each reply owns its skb; never change the shared template. */
 data[2] = c->request[2]; data[3] = c->request[3];
#endif
#if RC_HTTP_DATE
 /* nginx's Date changes every second; reproduce all 29 wire bytes. */
 time64_to_tm(ktime_get_real_seconds(), 0, &tm);
 weekday = tm.tm_wday;
 month = tm.tm_mon;
 if (weekday >= sizeof(cfg->weekdays) / 3 || month >= sizeof(cfg->months) / 3) {
  __kfree_skb(reply); goto delegate;
 }
 data += date_offset;
 memcpy(data, cfg->weekdays + weekday * 3, 3);
 data[3] = ','; data[4] = ' ';
 data[5] = '0' + tm.tm_mday / 10; data[6] = '0' + tm.tm_mday % 10; data[7] = ' ';
 memcpy(data + 8, cfg->months + month * 3, 3); data[11] = ' ';
 year = tm.tm_year + 1900;
 data[12] = '0' + year / 1000; data[13] = '0' + year / 100 % 10;
 data[14] = '0' + year / 10 % 10; data[15] = '0' + year % 10; data[16] = ' ';
 data[17] = '0' + tm.tm_hour / 10; data[18] = '0' + tm.tm_hour % 10; data[19] = ':';
 data[20] = '0' + tm.tm_min / 10; data[21] = '0' + tm.tm_min % 10; data[22] = ':';
 data[23] = '0' + tm.tm_sec / 10; data[24] = '0' + tm.tm_sec % 10;
 data[25] = ' '; data[26] = 'G'; data[27] = 'M'; data[28] = 'T';
#endif
 tcp_skb_entail(sk, reply);
 WRITE_ONCE(tp->write_seq, tp->write_seq + response_len);
 TCP_SKB_CB(reply)->end_seq += response_len;
 tcp_skb_pcount_set(reply, 0);
 tcp_read_done(sk, request_len);
 c->hits++;
 stats = ((void *(*)(const void *, const void *))(unsigned long)BPF_FUNC_map_lookup_elem)
  (&uc1_http_stats, &zero);
 if (stats) {
  __sync_fetch_and_add(&stats->hits, 1);
  __sync_fetch_and_add(&stats->bytes, response_len);
 }
 mss = tcp_current_mss(sk);
 tcp_push(sk, 0, mss, tp->nonagle, response_len);
 /* A coalesced/pipelined remainder is delegated without skipping bytes.
  * Once delegated,this connection never races a later fast reply past nginx. */
 if (tp->rcv_nxt != tp->copied_seq) goto delegate;
 return 1;
delegate:
 rc_invalidate();
 c->blocked = 1;
 return 0;
}
static noinline void rc_ready(struct sock *sk)
{
 struct rc_connection *c;
 /* tcp_set_rcvlowat and user-owned receive callbacks retain their original
  * behavior;softirq calls already hold the TCP socket's BH serialization. */
 int r;
 c = rc_find(sk);
 if (sock_owned_by_user(sk)) {
#if RC_DNS_TCP
  /* The service is inside a call on this socket while the next request arrives: it has
   * answered the handed-over query, so it also takes this one. */
  if (c && c->deleg && tcp_sk(sk)->write_seq != c->wseq) {
   c->wseq = tcp_sk(sk)->write_seq; sock_def_readable(sk); return;
  }
#endif
  rc_invalidate(); rc_detach(sk); sock_def_readable(sk); return;
 }
 r = c ? rc_receive(sk, c) : 0;
 if (r == 2) sock_def_readable(sk);
 else if (!r) { rc_invalidate(); rc_detach(sk); sock_def_readable(sk); }
}
