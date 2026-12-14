// SPDX-License-Identifier: GPL-2.0-only
/* Observe the retained callbacks on a private pair of loopback sockets. */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <err.h>
#include <errno.h>
#include <linux/filter.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#define check(expr) do { if ((expr) < 0) err(1, #expr); } while (0)

static struct tcp_info sample(int fd)
{
	struct tcp_info info = {};
	socklen_t len = sizeof(info);

	check(getsockopt(fd, IPPROTO_TCP, TCP_INFO, &info, &len));
	return info;
}

static void snapshot(struct bpf_object *obj, const char *phase)
{
	struct bpf_program *prog;

	bpf_object__for_each_program(prog, obj) {
		struct bpf_prog_info info = {};
		__u32 len = sizeof(info);

		check(bpf_prog_get_info_by_fd(bpf_program__fd(prog), &info, &len));
		if (info.safety_policy != BPF_POLICY_SAFE || info.tier != BPF_PROG_TIER_VERIFIED ||
		    !info.verified_insns || !info.jited_prog_len)
			errx(1, "unexpected program profile for %s", info.name);
		printf("%s,%s,%u,%u,%u,%llu,%llu\n", phase, info.name, info.id,
		       info.verified_insns, info.jited_prog_len, info.run_cnt, info.run_time_ns);
	}
}

static unsigned int transfer(const char *algorithm, int loss)
{
	struct sockaddr_in addr = { .sin_family = AF_INET, .sin_addr.s_addr = htonl(INADDR_LOOPBACK) };
	socklen_t len = sizeof(addr);
	int listener = socket(AF_INET, SOCK_STREAM, 0);
	int sender = socket(AF_INET, SOCK_STREAM, 0);
	int peer;
	char value;

	check(listener);
	check(sender);
	check(bind(listener, (void *)&addr, len));
	check(getsockname(listener, (void *)&addr, &len));
	check(listen(listener, 1));
	check(setsockopt(sender, IPPROTO_TCP, TCP_CONGESTION, algorithm, strlen(algorithm)));
	check(connect(sender, (void *)&addr, len));
	peer = accept(listener, NULL, NULL);
	check(peer);
	close(listener);
	struct tcp_info before = sample(sender);
	struct sock_filter discard[] = { BPF_STMT(BPF_RET | BPF_K, 0) };
	struct sock_fprog filter = { .len = 1, .filter = discard };

	if (loss)
		check(setsockopt(sender, SOL_SOCKET, SO_ATTACH_FILTER, &filter, sizeof(filter)));
	if (send(sender, "x", 1, 0) != 1 || recv(peer, &value, 1, 0) != 1 || value != 'x')
		errx(1, "loopback payload mismatch");
	if (loss) {
		/* Preserve the original data timestamp while the sender times out.
		 * The reply then acknowledges data received before retransmission.
		 */
		check(setsockopt(peer, SOL_SOCKET, SO_ATTACH_FILTER, &filter, sizeof(filter)));
		while (sample(sender).tcpi_ca_state != TCP_CA_Loss)
			usleep(1000);
	}
	struct tcp_info during = sample(sender);
	if (loss) {
		check(setsockopt(sender, SOL_SOCKET, SO_DETACH_FILTER, &loss, sizeof(loss)));
		check(setsockopt(peer, SOL_SOCKET, SO_DETACH_FILTER, &loss, sizeof(loss)));
	}
	if (send(peer, "y", 1, 0) != 1 || recv(sender, &value, 1, 0) != 1 || value != 'y')
		errx(1, "loopback reply mismatch");
	while (sample(sender).tcpi_unacked)
		usleep(1000);
	struct tcp_info after = sample(sender);
	fprintf(stderr, "%s loss=%d retrans=%u cwnd=%u/%u/%u ssthresh=%u/%u/%u\n",
		algorithm, loss, after.tcpi_total_retrans,
		before.tcpi_snd_cwnd, during.tcpi_snd_cwnd, after.tcpi_snd_cwnd,
		before.tcpi_snd_ssthresh, during.tcpi_snd_ssthresh, after.tcpi_snd_ssthresh);
	if (loss && (!after.tcpi_total_retrans || during.tcpi_snd_ssthresh >= before.tcpi_snd_ssthresh ||
		     after.tcpi_snd_ssthresh != before.tcpi_snd_ssthresh ||
		     after.tcpi_snd_cwnd != before.tcpi_snd_cwnd))
		errx(1, "window or threshold did not recover");
	if (!loss && after.tcpi_total_retrans)
		errx(1, "unexpected retransmission on clean connection");
	close(peer);
	close(sender);
	return during.tcpi_snd_ssthresh;
}

int main(void)
{
	struct bpf_object *obj = bpf_object__open_file("/recovery.o", NULL);
	struct bpf_program *prog;
	struct bpf_link *link;
	int stats;

	alarm(20);
	setbuf(stdout, NULL);
	if (!obj)
		err(1, "open");
	bpf_object__for_each_program(prog, obj) {
		check(bpf_program__set_flags(prog, bpf_program__flags(prog) | BPF_F_EBPFOS_COMPONENT));
		check(bpf_program__set_safety_policy(prog, BPF_POLICY_SAFE));
	}
	check(bpf_object__load(obj));
	link = bpf_map__attach_struct_ops(bpf_object__find_map_by_name(obj, "reader_ops"));
	if (!link)
		err(1, "attach");
	stats = bpf_enable_stats(BPF_STATS_RUN_TIME);
	check(stats);
	puts("phase,name,id,verified_insns,jit_bytes,runs,ns");
	snapshot(obj, "attached");
	unsigned int reference = transfer("reno", 1);
	snapshot(obj, "native");
	transfer("reader_test", 0);
	snapshot(obj, "clean");
	for (int i = 0; i < 3; i++) {
		if (transfer("reader_test", 1) != reference)
			errx(1, "threshold differs from native Reno");
		snapshot(obj, "recovery");
	}
	check(bpf_link__destroy(link));
	int probe = socket(AF_INET, SOCK_STREAM, 0);
	check(probe);
	if (!setsockopt(probe, IPPROTO_TCP, TCP_CONGESTION, "reader_test", strlen("reader_test")) ||
	    errno != ENOENT)
		errx(1, "expected unregistered algorithm after detach");
	close(probe);
	snapshot(obj, "detached");
	close(stats);
	bpf_object__close(obj);
	return 0;
}
