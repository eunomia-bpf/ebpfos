/* SPDX-License-Identifier: GPL-2.0-only */
/* Called under the existing TCP receive serialization or accept's lock_sock.
 * Complete replies are queued before consuming their complete request. No
 * wait, user copy, task work, new hook or kernel helper is introduced. */
static __always_inline struct rc_connection *rc_find(struct sock *sk)
{
 u64 key = (unsigned long)sk;
 return ((void *(*)(const void *, const void *))(unsigned long)BPF_FUNC_map_lookup_elem)
  (&uc1_redis_sock, &key);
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
  (&uc1_redis_sock, &key);
}
static __always_inline int rc_receive(struct sock *sk, struct rc_connection *c)
{
 struct tcp_sock *tp = tcp_sk(sk);
 struct sk_buff *input, *reply;
 struct rc_key key;
 struct proto *prot;
 struct rc_entry *entry;
 u32 offset;
 u64 prefix0, prefix1;
 u16 prefix2;
 int mss;
 if (c->blocked) return 0;
 if (sk->sk_state != TCP_ESTABLISHED || tp->urg_data ||
     (sk->sk_shutdown & (RCV_SHUTDOWN | SEND_SHUTDOWN)) || sk->sk_err)
  goto delegate;
 input = tcp_recv_skb(sk, tp->copied_seq, &offset);
 if (!input) return 1;
 if (offset > input->len || input->len - offset < RC_GET_BYTES ||
     TCP_SKB_CB(input)->tcp_flags & TCPHDR_FIN) goto delegate;
 if (skb_copy_bits(input, offset, c->request, RC_GET_BYTES)) goto delegate;
 __builtin_memcpy(&prefix0, c->request, 8);
 __builtin_memcpy(&prefix1, c->request + 8, 8);
 __builtin_memcpy(&prefix2, c->request + 16, 2);
 if (prefix0 != 0x0a0d33240a0d322aULL || prefix1 != 0x3631240a0d544547ULL || prefix2 != 0x0a0d ||
     c->request[34] != '\r' || c->request[35] != '\n') goto delegate;
 __builtin_memcpy(key.data, c->request + 18, RC_KEY_BYTES);
 entry = ((void *(*)(const void *, const void *))(unsigned long)BPF_FUNC_map_lookup_elem)
  (&uc1_redis_cache, &key);
 if (!entry) goto delegate;
 /* Linear atomic skb uses the stock TCP headroom,checksum,queue and memory
  * accounting APIs. Nothing is consumed on allocation/memory refusal. */
 if (READ_ONCE(sk->sk_wmem_queued) >= READ_ONCE(sk->sk_sndbuf)) goto delegate;
 prot = READ_ONCE(sk->sk_prot);
 if (!prot) goto delegate;
 if (prot->stream_memory_free &&
     !INDIRECT_CALL_INET_1(prot->stream_memory_free, tcp_stream_memory_free, sk, 0))
  goto delegate;
 reply = alloc_skb_fclone(MAX_TCP_HEADER + RC_REPLY_BYTES, GFP_ATOMIC);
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
 skb_put_data(reply, entry->data, RC_REPLY_BYTES);
 tcp_skb_entail(sk, reply);
 WRITE_ONCE(tp->write_seq, tp->write_seq + RC_REPLY_BYTES);
 TCP_SKB_CB(reply)->end_seq += RC_REPLY_BYTES;
 tcp_skb_pcount_set(reply, 0);
 tcp_read_done(sk, RC_GET_BYTES);
 c->hits++;
 mss = tcp_current_mss(sk);
 tcp_push(sk, 0, mss, tp->nonagle, RC_REPLY_BYTES);
 /* A coalesced/pipelined remainder is delegated without skipping bytes.
  * Once delegated,this connection never races a later fast reply past Redis. */
 if (tp->rcv_nxt != tp->copied_seq) goto delegate;
 return 1;
delegate:
 c->blocked = 1;
 return 0;
}
static noinline void rc_ready(struct sock *sk)
{
 struct rc_connection *c;
 /* tcp_set_rcvlowat and user-owned receive callbacks retain their original
  * behavior;softirq calls already hold the TCP socket's BH serialization. */
 if (sock_owned_by_user(sk)) { rc_detach(sk); sock_def_readable(sk); return; }
 c = rc_find(sk);
 if (!c || !rc_receive(sk, c)) { rc_detach(sk); sock_def_readable(sk); }
}
