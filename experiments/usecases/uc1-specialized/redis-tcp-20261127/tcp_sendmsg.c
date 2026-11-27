int tcp_sendmsg(struct sock *sk, struct msghdr *msg, size_t size)
{
	struct rc_connection *c = NULL;
	struct rc_shared *s = NULL;
	size_t inspected = 0;
	int ret;
	bool observe = rc_server(sk) && (s = rc_state()) && !READ_ONCE(uc1_redis_disabled);
	if (observe) {
		mutex_lock(&uc1_redis_mutex);
		c = rc_connection(s, sk, false);
		if (!c || !(msg->msg_flags & MSG_DONTWAIT) || size > RC_FRAME) rc_disable(s);
		else {
			/* Copy and undo exactly the bytes inspected. Linux's revert
			 * handles both write(2)'s UBUF and writev(2)'s IOVEC,
			 * including segment crossings and a short user copy. */
			inspected = copy_from_iter(c->peek, size, &msg->msg_iter);
			iov_iter_revert(&msg->msg_iter, inspected);
			if (inspected != size) rc_disable(s);
		}
	}
	lock_sock(sk);
	ret = tcp_sendmsg_locked(sk, msg, size);
	release_sock(sk);
	if (observe) {
		if (ret > 0 && !uc1_redis_disabled && (size_t)ret <= inspected)
			rc_output(s, c, c->peek, ret);
		mutex_unlock(&uc1_redis_mutex);
	}
	return ret;
}
