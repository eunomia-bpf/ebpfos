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
/* Diagnostics retain logical identities and scalar wire state, never sk
 * addresses. Passive tombstones prevent re-adoption after userspace owns it. */
static __always_inline void rc_detach(struct sock *sk, u32 reason)
{
 u64 key=(unsigned long)sk;
 struct rc_connection *c=rc_find(sk);
 u64 *sequence=rc_sequence();
 struct rc_event event={};
 if (c) {
  event.id=c->sent; event.hits=c->hits; event.origin=c->consumed;
  __builtin_memcpy(event.request,c->request,RC_GET_BYTES);
 } else if (sequence) event.id=__sync_fetch_and_add(sequence,1)+1;
 event.reason=reason; event.local_port=sk->sk_num;
 event.remote_port=ntohs(inet_sk(sk)->inet_dport); event.state=sk->sk_state;
 ((long (*)(const void *,const void *,const void *,unsigned long))(unsigned long)BPF_FUNC_map_update_elem)
  (&uc1_red_events,&event.id,&event,BPF_ANY);
 if (reason!=RC_CLOSE)
  ((long (*)(const void *,const void *,const void *,unsigned long))(unsigned long)BPF_FUNC_map_update_elem)
   (&uc1_red_block,&key,&reason,BPF_ANY);
 write_lock_bh(&sk->sk_callback_lock);
 WRITE_ONCE(sk->sk_data_ready,sock_def_readable);
 write_unlock_bh(&sk->sk_callback_lock);
 ((long (*)(const void *,const void *))(unsigned long)BPF_FUNC_map_delete_elem)(&uc1_redis_sock,&key);
}
static __always_inline int rc_receive(struct sock *sk, struct rc_connection *c, int respond)
{
 struct tcp_sock *tp = tcp_sk(sk);
 struct sk_buff *input, *reply;
 struct rc_key key;
 struct rc_entry *entry;
 u32 offset;
 u64 prefix0, prefix1;
 u16 prefix2;
 int mss;
 u32 reason=0;
#define RC_DELEGATE(code) do { reason=(code); goto delegate; } while (0)
 if (c->blocked) return 0;
 if (!rc_enabled()) RC_DELEGATE(RC_WITHDRAW);
 if (sk->sk_state != TCP_ESTABLISHED) RC_DELEGATE(RC_STATE);
 if (tp->urg_data) RC_DELEGATE(RC_URGENT);
 if (sk->sk_shutdown & (RCV_SHUTDOWN | SEND_SHUTDOWN)) RC_DELEGATE(RC_SHUTDOWN);
 if (sk->sk_err) RC_DELEGATE(RC_ERROR);
 input = tcp_recv_skb(sk, tp->copied_seq, &offset);
 if (!input) return 1;
 if (offset > input->len) RC_DELEGATE(RC_OFFSET);
 if (input->len-offset < RC_GET_BYTES) RC_DELEGATE(RC_SHORT);
 if (TCP_SKB_CB(input)->tcp_flags & TCPHDR_FIN) RC_DELEGATE(RC_FIN);
 if (skb_copy_bits(input,offset,c->request,RC_GET_BYTES)) RC_DELEGATE(RC_COPY);
 __builtin_memcpy(&prefix0, c->request, 8);
 __builtin_memcpy(&prefix1, c->request + 8, 8);
 __builtin_memcpy(&prefix2, c->request + 16, 2);
 if (prefix0 != 0x0a0d33240a0d322aULL || prefix1 != 0x3631240a0d544547ULL || prefix2 != 0x0a0d ||
     c->request[34] != '\r' || c->request[35] != '\n') RC_DELEGATE(RC_SHAPE);
 __builtin_memcpy(key.data, c->request + 18, RC_KEY_BYTES);
 entry = ((void *(*)(const void *, const void *))(unsigned long)BPF_FUNC_map_lookup_elem)
  (&uc1_redis_cache, &key);
 if (!entry) RC_DELEGATE(RC_MISS);
 /* Established handover validates but leaves its first request to the
  * original reader. Its native reply precedes later fast replies. */
 if (!respond) return 1;
 /* Linear atomic skb uses the stock TCP headroom,checksum,queue and memory
  * accounting APIs. Nothing is consumed on allocation/memory refusal. */
 if (!sk_stream_memory_free(sk)) RC_DELEGATE(RC_MEMORY);
 reply = alloc_skb_fclone(MAX_TCP_HEADER + RC_REPLY_BYTES, GFP_ATOMIC);
 if (!reply) RC_DELEGATE(RC_ALLOC);
 reply->truesize = SKB_TRUESIZE(skb_end_offset(reply));
 if (!sk_wmem_schedule(sk, reply->truesize)) {
  __kfree_skb(reply); RC_DELEGATE(RC_WMEM);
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
 if (tp->rcv_nxt != tp->copied_seq) RC_DELEGATE(RC_REMAINDER);
 return 1;
delegate:
 c->blocked = reason;
 return 0;
#undef RC_DELEGATE
}
static noinline void rc_ready(struct sock *sk)
{
 struct rc_connection *c;
 /* tcp_set_rcvlowat and user-owned receive callbacks retain their original
  * behavior;softirq calls already hold the TCP socket's BH serialization. */
 if (sock_owned_by_user(sk)) { rc_detach(sk,RC_OWNED); sock_def_readable(sk); return; }
 c = rc_find(sk);
 if (!c) { rc_detach(sk,RC_MISSING); sock_def_readable(sk); }
 else if (!rc_receive(sk,c,1)) { rc_detach(sk,c->blocked); sock_def_readable(sk); }
}

/* Also reached by established sockets on their first normal Redis receive
 * after publication. Original socket ownership/receive serialization holds. */
static __always_inline void rc_adopt(struct sock *sk,u32 origin)
{
 struct rc_control *control=rc_control();
 struct rc_connection *c;
 u64 *sequence=rc_sequence();
 if (!sequence || !control || !READ_ONCE(control->enabled) || rc_blocked(sk) ||
     READ_ONCE(sk->sk_data_ready)!=sock_def_readable) return;
 c=rc_connection(sk);
 if (!c) return;
 c->sent=__sync_fetch_and_add(sequence,1)+1;
 c->consumed=origin; c->pending=1;
 write_lock_bh(&sk->sk_callback_lock);
 WRITE_ONCE(sk->sk_data_ready,rc_ready);
 write_unlock_bh(&sk->sk_callback_lock);
 if (!rc_receive(sk,c,origin==1)) rc_detach(sk,c->blocked);
}
