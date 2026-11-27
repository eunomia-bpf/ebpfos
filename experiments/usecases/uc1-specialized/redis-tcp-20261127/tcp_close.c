

void tcp_close(struct sock *sk, long timeout)
{
	lock_sock(sk);
	u64 key = (unsigned long)sk;
	((long (*)(const void *, const void *))(unsigned long)BPF_FUNC_map_delete_elem)
		(&uc1_redis_sock, &key);
	__tcp_close(sk, timeout);
	release_sock(sk);
	if (!sk->sk_net_refcnt)
		inet_csk_clear_xmit_timers_sync(sk);
	sock_put(sk);
}
