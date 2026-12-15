// SPDX-License-Identifier: GPL-2.0-only
/* One worker moves between groups while the socket has a pending timer. */
#define _GNU_SOURCE
#include <err.h>
#include <linux/filter.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <sched.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define check(expr) do { if ((expr) < 0) err(1, #expr); } while (0)

static char queued[65536], copy[sizeof(queued)];

static struct tcp_info sample(int fd)
{
	struct tcp_info info = {};
	socklen_t len = sizeof(info);

	check(getsockopt(fd, IPPROTO_TCP, TCP_INFO, &info, &len));
	return info;
}

static long long now(void)
{
	struct timespec t;

	check(clock_gettime(CLOCK_MONOTONIC, &t));
	return (long long)t.tv_sec * 1000000000 + t.tv_nsec;
}

static void peek(int fd, int first)
{
	unsigned int reads = 0;
	long long end = now() + 355000000;
	struct sockaddr_in addr;
	socklen_t len = sizeof(addr);

	check(getsockname(fd, (void *)&addr, &len));
	while (now() < end) {
		if (recv(fd, copy, sizeof(copy), MSG_PEEK | MSG_DONTWAIT) != sizeof(copy))
			errx(1, "short peek");
		reads++;
		if (first && reads % 128 == 0 && sample(fd).tcpi_total_retrans)
			break;
	}
	if (!reads || memcmp(queued, copy, sizeof(copy)))
		errx(1, "unexpected queued data");
	printf("reader=%d port=%u reads=%u\n", getpid(), ntohs(addr.sin_port), reads);
}

static void move_to(const char *name, const char *step)
{
	char path[128], line[128], expected[128];

	snprintf(path, sizeof(path), "/sys/fs/cgroup/%s/cgroup.procs", name);
	FILE *out = fopen(path, "w");
	if (!out || fprintf(out, "%d\n", getpid()) < 0 || fclose(out))
		err(1, "cgroup move");
	FILE *in = fopen("/proc/self/cgroup", "r");
	snprintf(expected, sizeof(expected), "0::/%s\n", name);
	if (!in || !fgets(line, sizeof(line), in) || fclose(in) || strcmp(expected, line))
		errx(1, "membership mismatch");
	FILE *mark = fopen("/trace/trace_marker", "w");
	if (!mark || fprintf(mark, "stage %s %s\n", step, name) < 0 || fclose(mark))
		errx(1, "trace marker");
	printf("%s=%s pid=%d\n", step, name, getpid());
}

static void transfer(const char *mode)
{
	struct sockaddr_in addr = { .sin_family = AF_INET, .sin_addr.s_addr = htonl(INADDR_LOOPBACK) };
	socklen_t len = sizeof(addr);
	struct sock_filter discard[] = { BPF_STMT(BPF_RET | BPF_K, 0) };
	struct sock_fprog filter = { .len = 1, .filter = discard };
	int listener = socket(AF_INET, SOCK_STREAM, 0);
	int sender = socket(AF_INET, SOCK_STREAM, 0);
	char algorithm[32], value;
	int peer, one = 1;

	check(listener);
	check(sender);
	check(bind(listener, (void *)&addr, len));
	check(getsockname(listener, (void *)&addr, &len));
	check(listen(listener, 1));
	check(setsockopt(sender, IPPROTO_TCP, TCP_CONGESTION, "cubic", 5));
	check(connect(sender, (void *)&addr, len));
	peer = accept(listener, NULL, NULL);
	check(peer);
	close(listener);
	check(getsockname(sender, (void *)&addr, &len));
	printf("sender=%d port=%u\n", getpid(), ntohs(addr.sin_port));
	len = sizeof(algorithm);
	check(getsockopt(sender, IPPROTO_TCP, TCP_CONGESTION, algorithm, &len));
	if (strcmp(algorithm, "cubic"))
		errx(1, "wrong congestion control");
	if (send(peer, queued, sizeof(queued), 0) != sizeof(queued) ||
	    recv(sender, copy, sizeof(copy), MSG_PEEK | MSG_WAITALL) != sizeof(copy) ||
	    memcmp(queued, copy, sizeof(copy)))
		errx(1, "prefill");

	struct tcp_info before = sample(sender);
	check(setsockopt(sender, SOL_SOCKET, SO_ATTACH_FILTER, &filter, sizeof(filter)));
	if (send(sender, "x", 1, 0) != 1 || recv(peer, &value, 1, 0) != 1 || value != 'x')
		errx(1, "payload mismatch");
	check(setsockopt(peer, SOL_SOCKET, SO_ATTACH_FILTER, &filter, sizeof(filter)));
	for (unsigned int phase = 0; phase < 2; phase++) {
		move_to(mode[phase+2] == 'i' ? "inside" : "outside", phase ? "second" : "first");
		struct tcp_info moved = sample(sender);
		if (moved.tcpi_ca_state == TCP_CA_Loss || moved.tcpi_total_retrans != phase ||
		    moved.tcpi_unacked != 1)
			errx(1, "wrong timer phase");
		printf("pending=%u retrans_at_move=%u\n", moved.tcpi_unacked, moved.tcpi_total_retrans);
		if (mode[phase+4] == 'p') {
			peek(sender, !phase);
		} else if (mode[phase+4] == 'b') {
			/* Stay runnable without holding the socket during expiry. */
			long long end = now() + 355000000;

			while (now() < end)
				;
		}
		while (sample(sender).tcpi_total_retrans == phase)
			usleep(1000);
	}
	while (sample(sender).tcpi_ca_state != TCP_CA_Loss)
		usleep(1000);
	struct tcp_info during = sample(sender);
	check(setsockopt(sender, SOL_SOCKET, SO_DETACH_FILTER, &one, sizeof(one)));
	check(setsockopt(peer, SOL_SOCKET, SO_DETACH_FILTER, &one, sizeof(one)));
	if (recv(sender, copy, sizeof(copy), MSG_WAITALL) != sizeof(copy) ||
	    memcmp(queued, copy, sizeof(copy)) ||
	    send(peer, "y", 1, 0) != 1 || recv(sender, &value, 1, 0) != 1 || value != 'y')
		errx(1, "reply mismatch");
	while (sample(sender).tcpi_unacked)
		usleep(1000);
	struct tcp_info after = sample(sender);
	printf("retrans=%u cwnd=%u/%u/%u ssthresh=%u/%u/%u\n", after.tcpi_total_retrans,
	       before.tcpi_snd_cwnd, during.tcpi_snd_cwnd, after.tcpi_snd_cwnd,
	       before.tcpi_snd_ssthresh, during.tcpi_snd_ssthresh, after.tcpi_snd_ssthresh);
	if (!after.tcpi_total_retrans || during.tcpi_snd_ssthresh >= before.tcpi_snd_ssthresh ||
	    after.tcpi_snd_ssthresh != before.tcpi_snd_ssthresh ||
	    after.tcpi_snd_cwnd != before.tcpi_snd_cwnd)
		errx(1, "recovery failed");
	close(peer);
	close(sender);
}

int main(void)
{
	cpu_set_t cpus;
	char command[32];

	CPU_ZERO(&cpus);
	CPU_SET(1, &cpus);
	check(sched_setaffinity(0, sizeof(cpus), &cpus));
	setbuf(stdout, NULL);
	memset(queued, 'z', sizeof(queued));
	check(mkfifo("/go", 0600));
	check(mkfifo("/done", 0600));
	for (;;) {
		FILE *in = fopen("/go", "r");
		if (!in || !fgets(command, sizeof(command), in) || fclose(in))
			errx(1, "input");
		if (command[0] == 'q')
			break;
		alarm(12);
		printf("case=%s", command);
		move_to(command[1] == 'i' ? "inside" : "outside", "send");
		transfer(command);
		FILE *out = fopen("/done", "w");
		if (!out || fputs("ok\n", out) < 0 || fclose(out))
			errx(1, "output");
		alarm(0);
	}
	return 0;
}
