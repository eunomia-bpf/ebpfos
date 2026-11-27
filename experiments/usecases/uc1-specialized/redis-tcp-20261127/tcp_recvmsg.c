int tcp_recvmsg(struct sock *sk, struct msghdr *msg, size_t len, int flags)
{
	int cmsg_flags = 0, ret;
	struct scm_timestamping_internal tss;
	if (rc_server(sk)) {
		struct rc_shared *s = rc_state();
		struct rc_connection *c;
		struct msghdr probe = {};
		struct kvec vector;
		struct rc_command command;
		int peeked, frame;
		if (!s) goto original;
		mutex_lock(&uc1_redis_mutex);
		c = rc_connection(s, sk, false);
		if (uc1_redis_disabled && (!c || !c->fast_length)) {
			mutex_unlock(&uc1_redis_mutex); goto original;
		}
		/* This version specializes Redis's nonblocking, level-triggered
		 * RESP2 read socket, without ancillary or urgent data. */
		if (!len || flags != MSG_DONTWAIT ||
		    sk->sk_state != TCP_ESTABLISHED ||
		    sock_flag(sk, SOCK_RCVTSTAMP)) {
			if (c && c->fast_length) {
				/* Never delegate a request whose reply prefix has
				 * already been enqueued, even after a mode change. */
				mutex_unlock(&uc1_redis_mutex);
				return len ? -EAGAIN : 0;
			}
			rc_disable(s); mutex_unlock(&uc1_redis_mutex); goto original;
		}
		c = rc_connection(s, sk, true);
		if (!c) { mutex_unlock(&uc1_redis_mutex); goto original; }
		lock_sock(sk);
		vector.iov_base = c->peek;
		vector.iov_len = min_t(size_t, len, RC_FRAME);
		/* Parse the bounded staging window. Zero padding cannot complete
		 * a missing RESP2 frame: every bulk argument must end in CRLF.
		 * The real return value still controls errors and consumption. */
		memset(c->peek, 0, sizeof(c->peek));
		iov_iter_kvec(&probe.msg_iter, ITER_DEST, &vector, 1, vector.iov_len);
		peeked = tcp_recvmsg_locked(sk, &probe, vector.iov_len,
			MSG_DONTWAIT | MSG_PEEK, &tss, &cmsg_flags);
		if (peeked <= 0) { ret = peeked; goto done; }
		frame = rc_command_frame(c->peek, vector.iov_len, &command);
		if (!uc1_redis_disabled && !c->fast_length && !c->pending && !c->input_length &&
		    !uc1_redis_writers && frame > 0 && rc_classify(&command) == RC_GET &&
		    command.size[1] <= RC_KEY) {
			unsigned int reply_length;
			struct rc_entry *e = rc_lookup(s, command.arg[1], command.size[1], &reply_length);
			if (e) {
				memcpy(c->fast, e->data, reply_length);
				c->fast_length = reply_length;
				c->fast_request = frame;
			}
		}
		if (c->fast_length) {
			struct msghdr response = { .msg_flags = MSG_DONTWAIT | MSG_NOSIGNAL };
			vector.iov_base = c->fast + c->fast_sent;
			vector.iov_len = c->fast_length - c->fast_sent;
			iov_iter_kvec(&response.msg_iter, ITER_SOURCE, &vector, 1, vector.iov_len);
			ret = tcp_sendmsg_locked(sk, &response, vector.iov_len);
			if (ret > 0) c->fast_sent += ret;
			if (c->fast_sent == c->fast_length) {
				/* Keep request bytes queued across short sends. Redis's
				 * level-triggered reader retries until all reply bytes
				 * are enqueued; then consume exactly this request. */
				vector.iov_base = c->peek; vector.iov_len = c->fast_request;
				iov_iter_kvec(&probe.msg_iter, ITER_DEST, &vector, 1, vector.iov_len);
				ret = tcp_recvmsg_locked(sk, &probe, vector.iov_len,
					MSG_DONTWAIT, &tss, &cmsg_flags);
				if (ret != c->fast_request) rc_disable(s);
				c->fast_length = c->fast_sent = c->fast_request = 0;
			} else if (ret < 0 && ret != -EAGAIN) {
				/* Never delegate a request after sending a reply prefix. */
				goto done;
			}
			ret = -EAGAIN;
			goto done;
		}
		ret = tcp_recvmsg_locked(sk, msg, peeked, flags, &tss, &cmsg_flags);
			if (ret > 0) rc_input(s, c, c->peek, ret);
done:
		release_sock(sk);
		mutex_unlock(&uc1_redis_mutex);
		return ret;
	}
original:
	if (unlikely(flags & MSG_ERRQUEUE))
		return inet_recv_error(sk, msg, len);
	if (sk_can_busy_loop(sk) && skb_queue_empty_lockless(&sk->sk_receive_queue) &&
	    sk->sk_state == TCP_ESTABLISHED)
		sk_busy_loop(sk, flags & MSG_DONTWAIT);
	lock_sock(sk);
	ret = tcp_recvmsg_locked(sk, msg, len, flags, &tss, &cmsg_flags);
	release_sock(sk);
	/* This Redis-cgroup version serves the retained plain read(2) path:
	 * sock_read_iter initializes msg_get_inq to zero, and Redis does not
	 * request TCP_INQ or socket timestamps. No ancillary reply is used.
	 * The original locked callee still performs the TCP receive itself. */
	return ret;
}
