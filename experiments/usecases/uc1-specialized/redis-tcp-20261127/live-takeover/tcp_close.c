

void tcp_close(struct sock *sk, long timeout)
{
	lock_sock(sk);
 struct rc_connection *c = rc_find(sk);
 if (c && c->pending) rc_detach(sk,RC_CLOSE);
 rc_clear_block(sk);
	__tcp_close(sk, timeout);
	release_sock(sk);
	if (!sk->sk_net_refcnt)
		inet_csk_clear_xmit_timers_sync(sk);
	sock_put(sk);
}
