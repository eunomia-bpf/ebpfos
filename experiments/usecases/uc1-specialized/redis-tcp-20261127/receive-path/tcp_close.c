

void tcp_close(struct sock *sk, long timeout)
{
	lock_sock(sk);
 struct rc_connection *c = rc_find(sk);
 if (c && c->pending) {
  write_lock_bh(&sk->sk_callback_lock);
  WRITE_ONCE(sk->sk_data_ready, sock_def_readable);
  write_unlock_bh(&sk->sk_callback_lock);
 }
	u64 key = (unsigned long)sk;
	((long (*)(const void *, const void *))(unsigned long)BPF_FUNC_map_delete_elem)
		(&uc1_redis_sock, &key);
	__tcp_close(sk, timeout);
	release_sock(sk);
	if (!sk->sk_net_refcnt)
		inet_csk_clear_xmit_timers_sync(sk);
	sock_put(sk);
}
