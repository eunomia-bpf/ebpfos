

/*
 *	Accept a pending connection. The TCP layer now gives BSD semantics.
 */

int inet_accept(struct socket *sock, struct socket *newsock,
		struct proto_accept_arg *arg)
{
	struct sock *sk1 = sock->sk, *sk2;
	struct proto *prot;

	/* IPV6_ADDRFORM can change sk->sk_prot under us. */
	arg->err = -EINVAL;
	if (!sk1)
		return arg->err;
	prot = READ_ONCE(sk1->sk_prot);
	if (!prot)
		return arg->err;
	sk2 = prot->accept(sk1, arg);
	if (!sk2)
		return arg->err;

	lock_sock(sk2);
	__inet_accept(sock, newsock, sk2);
 if (READ_ONCE(sk2->sk_data_ready) == sock_def_readable) {
  struct rc_connection *c = rc_connection(sk2);
  if (c) {
   c->pending = 1;
   write_lock_bh(&sk2->sk_callback_lock);
   WRITE_ONCE(sk2->sk_data_ready, rc_ready);
   write_unlock_bh(&sk2->sk_callback_lock);
   if (!rc_receive(sk2, c)) rc_detach(sk2);
  } else rc_invalidate();
 } else rc_invalidate();
	release_sock(sk2);
	return 0;
}
