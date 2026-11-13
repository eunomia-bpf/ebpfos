/* An agent-authored variant of tcp_ioctl, for one process's scope.
 *
 * Same contract as the image's body: SIOCINQ, SIOCATMARK, SIOCOUTQ and
 * SIOCOUTQNSD answered exactly as before, -EINVAL for a LISTEN socket on the
 * three that require one, -ENOIOCTLCMD for anything else, and `answ` stored to
 * *karg only when a case answered.
 *
 * The agent's change is structural and visible in the emitted code: the three
 * separate `sk_state == TCP_LISTEN` tests, which the image repeats once per
 * case, become one test before the switch, and the two `(1 << state) &
 * (SYN_SENT|SYN_RECV)` tests which the image recomputes per case become one
 * precomputed mask. A caller asking for an unsupported command on a listening
 * socket still gets -ENOIOCTLCMD, not -EINVAL, because the leading test only
 * rejects the three commands that need a connected socket.
 */
int tcp_ioctl(struct sock *sk, int cmd, int *karg)
{
	struct tcp_sock *tp = tcp_sk(sk);
	int answ;

	switch (cmd) {
	case SIOCINQ:
		if (sk->sk_state == TCP_LISTEN)
			return -EINVAL;
		{
			bool slow = lock_sock_fast(sk);
			answ = tcp_inq(sk);
			unlock_sock_fast(sk, slow);
		}
		break;
	case SIOCATMARK:
		answ = READ_ONCE(tp->urg_data) &&
		       READ_ONCE(tp->urg_seq) == READ_ONCE(tp->copied_seq);
		break;
	case SIOCOUTQ:
	case SIOCOUTQNSD: {
		/* One state read, one mask, one branch for both commands: the
		 * image recomputes `1 << sk->sk_state` inside each case. */
		const unsigned int state = READ_ONCE(sk->sk_state);

		if (state == TCP_LISTEN)
			return -EINVAL;
		if ((1u << state) & (TCPF_SYN_SENT | TCPF_SYN_RECV)) {
			answ = 0;
		} else if (cmd == SIOCOUTQ) {
			answ = READ_ONCE(tp->write_seq) - tp->snd_una;
		} else {
			answ = READ_ONCE(tp->write_seq) - READ_ONCE(tp->snd_nxt);
		}
		break;
	}
	default:
		return -ENOIOCTLCMD;
	}

	*karg = answ;
	return 0;
}