void tcp_close(struct sock *sk, long timeout)
{
	if (rc_server(sk)) rc_forget(sk);
	lock_sock(sk);
	__tcp_close(sk, timeout);
	release_sock(sk);
	if (!sk->sk_net_refcnt) inet_csk_clear_xmit_timers_sync(sk);
	sock_put(sk);
}
