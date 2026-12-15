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

static void snapshot(struct bpf_object *obj, const char *phase, __u32 policy)
{
	struct bpf_program *prog;

	bpf_object__for_each_program(prog, obj) {
		struct bpf_prog_info info = {};
		__u32 len = sizeof(info);

		if (!bpf_program__autoload(prog))
			continue;
		check(bpf_prog_get_info_by_fd(bpf_program__fd(prog), &info, &len));
		if (info.safety_policy != policy || info.tier != BPF_PROG_TIER_VERIFIED ||
		    !info.verified_insns || !info.jited_prog_len)
			errx(1, "unexpected program profile for %s", info.name);
		printf("%s,%s,%u,%u,%u,%llu,%llu\n", phase, info.name, info.id,
		       info.verified_insns, info.jited_prog_len, info.run_cnt, info.run_time_ns);
	}
}

static struct bpf_object *prepare_table(int control, __u32 policy, struct bpf_map **table)
{
	struct bpf_object *obj = bpf_object__open_file("/reno.o", NULL);
	struct bpf_program *prog;
	struct bpf_map *unused;

	if (!obj)
		err(1, "open");
	*table = bpf_object__find_map_by_name(obj, control ? "control_ops" : "reader_ops");
	unused = bpf_object__find_map_by_name(obj, control ? "reader_ops" : "control_ops");
	prog = bpf_object__find_program_by_name(obj, control ? "grow_window" : "hold_window");
	if (!*table || !unused || !prog)
		errx(1, "missing Reno table or callback");
	check(bpf_map__set_autocreate(unused, false));
	check(bpf_program__set_autoload(prog, false));
	bpf_object__for_each_program(prog, obj) {
		check(bpf_program__set_flags(prog, bpf_program__flags(prog) | BPF_F_EBPFOS_COMPONENT));
		check(bpf_program__set_safety_policy(prog, policy));
	}
	/* A setup error cannot count as the expected admission refusal. */
	check(bpf_object__prepare(obj));
	return obj;
}

static unsigned int transfer(const char *algorithm, int loss,
			     struct bpf_object *active)
{
	struct sockaddr_in addr = { .sin_family = AF_INET, .sin_addr.s_addr = htonl(INADDR_LOOPBACK) };
	socklen_t len = sizeof(addr);
	int listener = socket(AF_INET, SOCK_STREAM, 0);
	int sender = socket(AF_INET, SOCK_STREAM, 0);
	int peer, mss = 1024;
	char value;

	check(listener);
	check(sender);
	check(bind(listener, (void *)&addr, len));
	check(getsockname(listener, (void *)&addr, &len));
	check(listen(listener, 1));
	check(setsockopt(sender, IPPROTO_TCP, TCP_CONGESTION, algorithm, strlen(algorithm)));
	if (!loss)
		check(setsockopt(sender, IPPROTO_TCP, TCP_MAXSEG, &mss, sizeof(mss)));
	check(connect(sender, (void *)&addr, len));
	peer = accept(listener, NULL, NULL);
	check(peer);
	close(listener);
	struct tcp_info before = sample(sender);
	struct sock_filter discard[] = { BPF_STMT(BPF_RET | BPF_K, 0) };
	struct sock_fprog filter = { .len = 1, .filter = discard };

	if (loss)
		check(setsockopt(sender, SOL_SOCKET, SO_ATTACH_FILTER, &filter, sizeof(filter)));
	/* The clean transfer exceeds the initial window, exercising slow start. */
	char sent[32768] = "x", received[sizeof(sent)];
	ssize_t bytes = loss ? 1 : sizeof(sent);
	if (send(sender, sent, bytes, 0) != bytes ||
	    recv(peer, received, bytes, MSG_WAITALL) != bytes || memcmp(sent, received, bytes))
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
	if (active) {
		/* Keep both filters installed between the threshold and undo calls. */
		struct bpf_map *table;
		struct bpf_object *full = prepare_table(0, BPF_POLICY_SAFE, &table);

		char log[65536] = {};
		struct bpf_program *growth = bpf_object__find_program_by_name(full, "grow_window");

		if (!growth)
			errx(1, "missing growth callback");
		check(bpf_program__set_log_buf(growth, log, sizeof(log)));
		snapshot(active, "loss", BPF_POLICY_SAFE);
		int rc = bpf_object__load(full);
		if (rc && log[0])
			fprintf(stderr, "%s\n", log);
		fprintf(stderr, "safe Reno load=%d during loss\n", rc);
		bpf_object__close(full);
		if (rc != -EINVAL || sample(sender).tcpi_ca_state != TCP_CA_Loss)
			errx(1, "expected growth refusal during loss, load=%d", rc);
		snapshot(active, "refused", BPF_POLICY_SAFE);
	}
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
	return loss ? during.tcpi_snd_ssthresh : after.tcpi_snd_cwnd > before.tcpi_snd_cwnd;
}

#ifdef FIELD_REQUESTS
#include "tools/componentizer/idioms/field_authority.h"

struct requests {
	const struct btf *types;
	struct ebpfos_field_authority *fields;
};

static int bind_fields(struct bpf_program *prog, struct bpf_prog_load_opts *opts, long cookie)
{
	struct requests *req = (void *)cookie;
	int rc = ebpfos_field_authority_prepare(req->types, opts, req->fields);

	if (rc)
		return rc;
	printf("%s,%u", bpf_program__name(prog), opts->ebpfos_field_access_cnt);
	for (__u32 i = 0; i < opts->ebpfos_field_access_cnt; ++i) {
		const struct bpf_ebpfos_field_access *row = &opts->ebpfos_field_accesses[i];

		printf(",%u:%u:%u:%u", row->func_info_idx, row->btf_id, row->offset, row->size);
	}
	putchar('\n');
	return 0;
}

/* Inspect the final function bindings without attaching any program. */
static int load_fields(struct bpf_object *obj)
{
	struct requests req = { .types = bpf_object__btf(obj) };
	struct bpf_program *prog;
	char log[65536] = {};

	check(ebpfos_field_authority_open("/fields.tsv", &req.fields));
	bpf_object__for_each_program(prog, obj) {
		if (!bpf_program__autoload(prog))
			continue;
		check(bpf_program__set_prepare_load_fn(prog, bind_fields, (long)&req));
		if (!strcmp(bpf_program__name(prog), "grow_window"))
			check(bpf_program__set_log_buf(prog, log, sizeof(log)));
	}
	int rc = bpf_object__load(obj);
	fprintf(stderr, "%s\n", log);
	ebpfos_field_authority_close(req.fields);
	return rc;
}
#endif

int main(int argc, char **argv)
{
	if (argc != 2)
		return 2;
	int control = !strcmp(argv[1], "recovery");
	int fields = !strcmp(argv[1], "fields") || !strcmp(argv[1], "denied");
	if (!control && !fields && strcmp(argv[1], "livepatch"))
		return 2;
	__u32 policy = control || fields ? BPF_POLICY_SAFE : BPF_POLICY_LIVEPATCH;
	struct bpf_map *table;
	struct bpf_link *link;
	int stats;

	alarm(20);
	setbuf(stdout, NULL);
	struct bpf_object *obj = prepare_table(control, policy, &table);
#ifdef FIELD_REQUESTS
	if (fields) {
		int rc = load_fields(obj);

		if (!strcmp(argv[1], "denied")) {
			bpf_object__close(obj);
			return rc != -EACCES;
		}
		check(rc);
	} else
#endif
		check(bpf_object__load(obj));
	link = bpf_map__attach_struct_ops(table);
	if (!link)
		err(1, "attach");
	stats = bpf_enable_stats(BPF_STATS_RUN_TIME);
	check(stats);
	puts("phase,name,id,verified_insns,jit_bytes,runs,ns");
	snapshot(obj, "attached", policy);
	unsigned int reference = transfer("reno", 1, NULL);
	if (!transfer("reno", 0, NULL))
		errx(1, "native clean transfer did not grow the window");
	snapshot(obj, "native", policy);
	unsigned int growth = transfer("reader_test", 0, NULL);
	if ((control && growth) || (!control && !growth))
		errx(1, "unexpected window growth");
	snapshot(obj, "clean", policy);
	for (int i = 0; i < 3; i++) {
		if (transfer("reader_test", 1, control && i == 0 ? obj : NULL) != reference)
			errx(1, "threshold differs from native Reno");
		snapshot(obj, "recovery", policy);
	}
	check(bpf_link__destroy(link));
	int probe = socket(AF_INET, SOCK_STREAM, 0);
	check(probe);
	if (!setsockopt(probe, IPPROTO_TCP, TCP_CONGESTION, "reader_test", strlen("reader_test")) ||
	    errno != ENOENT)
		errx(1, "expected unregistered algorithm after detach");
	close(probe);
	snapshot(obj, "detached", policy);
	close(stats);
	bpf_object__close(obj);
	return 0;
}
