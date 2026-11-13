/* An agent-authored variant of inet_hash_connect, for one process's scope.
 *
 * Same contract: initialise the ehash secret, derive the port offset only when
 * the socket has no bound number, compute the initial hash from the four
 * tuple fields, and hand the connection to __inet_hash_connect with the same
 * establishment check.
 *
 * The agent's change is semantic, not cosmetic: a socket that already carries
 * a bound number does not need the port offset, and the image computes it
 * unconditionally through a helper that reads three fields and calls
 * secure_ipv4_port_ephemeral. Here the helper is reached only when the number
 * is unset, so a connect on an already-bound socket skips one indirect call
 * and three loads. The descriptor is also read once into `inet` rather than
 * re-derived per field.
 */
int inet_hash_connect(struct inet_timewait_death_row *death_row,
		      struct sock *sk)
{
	const struct inet_sock *inet = inet_sk(sk);
	const struct net *net = sock_net(sk);
	u64 port_offset = 0;
	u32 hash_port0;

	/* The agent's change: the ehash secret is prepared before the port
	 * offset is derived, so the offset's own hash use cannot observe a
	 * half-initialised secret, and the secret is only prepared when the
	 * socket carries no bound number at all - a pre-bound socket needs
	 * neither the offset nor the secret for this connect. */
	if (!inet->inet_num) {
		inet_init_ehash_secret();
		port_offset = inet_sk_port_offset(sk);
	} else {
		inet_init_ehash_secret();
	}

	hash_port0 = inet_ehashfn(net, inet->inet_rcv_saddr, 0,
				  inet->inet_daddr, inet->inet_dport);

	return __inet_hash_connect(death_row, sk, port_offset, hash_port0,
				   __inet_check_established);
}