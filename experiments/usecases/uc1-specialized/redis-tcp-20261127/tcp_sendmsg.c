int tcp_sendmsg(struct sock *sk, struct msghdr *msg, size_t size)
{
	struct rc_connection *c = NULL;
	size_t inspected = 0;
	int ret;
	bool observe = rc_server(sk) && !READ_ONCE(uc1_redis_disabled);
	if (observe) {
		mutex_lock(&uc1_redis_mutex);
		c = rc_connection(sk, false);
		if (!c || !(msg->msg_flags & MSG_DONTWAIT) || size > RC_FRAME) rc_disable();
		else {
			struct iov_iter saved = msg->msg_iter;
			inspected = copy_from_iter(c->peek, size, &saved);
			if (inspected != size) rc_disable();
		}
	}
	lock_sock(sk);
	ret = tcp_sendmsg_locked(sk, msg, size);
	release_sock(sk);
	if (observe) {
		if (ret > 0 && !uc1_redis_disabled && (size_t)ret <= inspected)
			rc_output(c, c->peek, ret);
		mutex_unlock(&uc1_redis_mutex);
	}
	return ret;
}
