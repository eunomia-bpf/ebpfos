/* SPDX-License-Identifier: GPL-2.0-only */
int tcp_recvmsg(struct sock *sk, struct msghdr *msg, size_t len, int flags)
{
 void *px_address=px_iter_address(&msg->msg_iter);
 bool px_first;
	int cmsg_flags = 0, ret;
	struct scm_timestamping_internal tss;

 px_forget_read(sk,px_address);
	if (unlikely(flags & MSG_ERRQUEUE))
		return inet_recv_error(sk, msg, len);

	if (sk_can_busy_loop(sk) &&
	    skb_queue_empty_lockless(&sk->sk_receive_queue) &&
	    sk->sk_state == TCP_ESTABLISHED)
		sk_busy_loop(sk, flags & MSG_DONTWAIT);

	lock_sock(sk);
 px_first=px_unread(sk) && px_unsent(sk);
	ret = tcp_recvmsg_locked(sk, msg, len, flags, &tss, &cmsg_flags);
	release_sock(sk);

	if ((cmsg_flags | msg->msg_get_inq) && ret >= 0) {
		if (cmsg_flags & TCP_CMSG_TS)
			tcp_recv_timestamp(msg, sk, &tss);
		if ((cmsg_flags & TCP_CMSG_INQ) | msg->msg_get_inq) {
			msg->msg_inq = tcp_inq_hint(sk);
			if (cmsg_flags & TCP_CMSG_INQ)
				put_cmsg(msg, SOL_TCP, TCP_CM_INQ,
					 sizeof(msg->msg_inq), &msg->msg_inq);
		}
	}
 px_record(sk,px_address,ret,flags,px_first);
 if(!ret && (READ_ONCE(sk->sk_shutdown)&RCV_SHUTDOWN))px_eof(sk);
	return ret;
}
