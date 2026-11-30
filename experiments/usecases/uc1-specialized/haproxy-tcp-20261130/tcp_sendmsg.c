/* SPDX-License-Identifier: GPL-2.0-only */
int tcp_sendmsg(struct sock *sk, struct msghdr *msg, size_t size)
{
 void *px_address=px_iter_address(&msg->msg_iter);
 bool px_first;
	int ret;

	lock_sock(sk);
 px_first=px_unread(sk) && px_unsent(sk);
	ret = tcp_sendmsg_locked(sk, msg, size);
	release_sock(sk);

 px_sent(sk,px_address,size,ret,px_first);
	return ret;
}
