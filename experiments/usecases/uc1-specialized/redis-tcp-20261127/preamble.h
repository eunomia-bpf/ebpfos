/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/mutex.h>
static __attribute__((noinline)) int tcp_recvmsg_locked(struct sock *, struct msghdr *,
	size_t, int, struct scm_timestamping_internal *, int *);
#include "/workspaces/repository/experiments/usecases/uc1-specialized/redis-tcp-20261127/protocol.h"
#include "/workspaces/repository/experiments/usecases/uc1-specialized/redis-tcp-20261127/state.h"
