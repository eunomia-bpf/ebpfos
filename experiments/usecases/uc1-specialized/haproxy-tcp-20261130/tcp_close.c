/* SPDX-License-Identifier: GPL-2.0-only */
void tcp_close(struct sock *sk, long timeout)
{
 px_close(sk);
	lock_sock(sk);
	__tcp_close(sk, timeout);
	release_sock(sk);
	if (!sk->sk_net_refcnt)
		inet_csk_clear_xmit_timers_sync(sk);
	sock_put(sk);
}
