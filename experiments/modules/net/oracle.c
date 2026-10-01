// SPDX-License-Identifier: MIT
/* KVM live netdev replacement: native, fault rollback, component, native. */
#define _GNU_SOURCE
#include "ebpfos-elf.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_netdev_route.h>
#include <net/if.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <unistd.h>

#define ROOT "/opt/m2"
#define HANDLE UINT64_C(0xe3000001)
#define ROLE UINT64_C(0xe3000002)

struct publish_role { int32_t fd; uint32_t reserved; uint64_t role; };
struct publish_request {
	uint32_t version, flags;
	uint64_t handle, expected_epoch, next_epoch;
	uint32_t role_count, reserved;
	struct publish_role roles[1];
};
#ifdef M2_SOURCE_PROVIDER
static const char *const effect_names[] = {
	"bpf_ebpfos_effect_net_skb_len",
	"bpf_ebpfos_effect_net_lstats_add",
	"bpf_ebpfos_effect_net_tx_timestamp",
	"bpf_ebpfos_effect_net_consume_skb",
};
#else
static const char *const effect_names[] = {
	"bpf_ebpfos_effect_net_skb_len",
	"bpf_ebpfos_effect_net_tx_complete",
};
#endif
#define EFFECT_COUNT (sizeof(effect_names) / sizeof(effect_names[0]))
static char verifier_log[256 * 1024];

static int fail(const char *step)
{
	fprintf(stderr, "M2_ORACLE_FAIL step=%s errno=%d %s\n", step,
		errno, strerror(errno));
	return 1;
}

static int read_exact(const char *path, void *data, size_t size)
{
	int fd = open(path, O_RDONLY | O_CLOEXEC);
	ssize_t count = fd < 0 ? -1 : read(fd, data, size);
	if (fd >= 0) close(fd);
	if (count == (ssize_t)size) return 0;
	errno = count < 0 ? errno : EIO;
	return -1;
}

static int seal(int control, const char *path, int program, int map,
		uint8_t digest[32])
{
	struct ebpfos_ioc_admission_seal request = {
		.prog_fd = program, .map_fd = map, .admission_fd = -1,
	};
	if (read_exact(path, &request.descriptor, sizeof(request.descriptor)) ||
	    ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &request))
		return -1;
	if (digest) memcpy(digest, request.content_digest, 32);
	return request.admission_fd;
}

static int route_op(int route, unsigned long command,
		    struct ebpfos_netdev_route_request *request)
{
	if (ioctl(route, command, request)) return -1;
	return 0;
}

static int packets(void)
{
	char text[64] = {};
	int fd = open("/sys/class/net/dummy0/statistics/tx_packets", O_RDONLY);
	ssize_t count = fd < 0 ? -1 : read(fd, text, sizeof(text) - 1);
	if (fd >= 0) close(fd);
	return count > 0 ? atoi(text) : -1;
}

static int send_five(const char *phase)
{
	int before = packets();
	int status = system("/bin/busybox ping -I dummy0 -c 5 -W 1 198.51.100.2 >/dev/null 2>&1");
	int after = packets();
	printf("M2_TRAFFIC phase=%s before=%d after=%d ping_status=%d\n",
	       phase, before, after, status);
	return before < 0 || after != before + 5 ? -1 : 0;
}

int main(void)
{
	struct ebpfos_ioc_policy_activate activation = {};
	struct ebpfos_program_load_opts options = {};
	struct ebpfos_verifier_diagnostic diagnostic = {
		.log = verifier_log, .log_capacity = sizeof(verifier_log),
	};
	struct ebpfos_kfunc_relocation effects[EFFECT_COUNT] = {};
	struct ebpfos_kfunc_relocation publisher_kfunc = {
		.symbol = "bpf_ebpfos_executor_root_publish",
	};
	struct ebpfos_netdev_route_request net = {
		.handle = HANDLE, .role = ROLE,
	};
	struct publish_request publication = {
		.version = 1, .handle = HANDLE, .next_epoch = 1,
		.role_count = 1, .roles = {{ .role = ROLE }},
	};
	uint32_t ids[EFFECT_COUNT], pub_id, key = 0;
	uint8_t manifest[6200], content[32];
	int control, route, provider, provider_admission, publisher;
	int publisher_admission, map, baseline, after_fault, after_component;
	union bpf_attr run = {};

	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	route = open("/dev/ebpfos-netdev-route", O_RDWR | O_CLOEXEC);
	if (control < 0 || route < 0 ||
	    read_exact(ROOT "/policy.bin", &activation.record,
		       sizeof(activation.record)) ||
	    ioctl(control, EBPFOS_IOC_POLICY_ACTIVATE, &activation))
		return fail("policy");
	net.ifindex = if_nametoindex("dummy0");
	if (!net.ifindex || route_op(route, EBPFOS_NETDEV_ROUTE_IOC_ATTACH, &net))
		return fail("attach");
	if (send_five("native")) return fail("native traffic");
	baseline = packets();
	if (route_op(route, EBPFOS_NETDEV_ROUTE_IOC_QUIESCE, &net))
		return fail("quiesce before fault");
	net.flags = EBPFOS_NETDEV_ROUTE_F_COMPONENT;
	if (route_op(route, EBPFOS_NETDEV_ROUTE_IOC_SWITCH, &net) ||
	    route_op(route, EBPFOS_NETDEV_ROUTE_IOC_RESUME, &net) ||
	    send_five("fault-rollback") ||
	    route_op(route, EBPFOS_NETDEV_ROUTE_IOC_STATS, &net))
		return fail("fault rollback");
	after_fault = packets();
	printf("M2_FAULT linux=%llu component=%llu faults=%llu\n",
	       (unsigned long long)net.linux_entries,
	       (unsigned long long)net.component_entries,
	       (unsigned long long)net.faults);
	if (after_fault != baseline + 5 || !net.faults)
		return fail("fault counters");
	if (read_exact(ROOT "/effect-ids.bin", ids, sizeof(ids)) ||
	    read_exact(ROOT "/publisher-id.bin", &pub_id, sizeof(pub_id)))
		return fail("BTF IDs");
	for (size_t i = 0; i < EFFECT_COUNT; i++) {
		effects[i].symbol = effect_names[i];
		effects[i].btf_id = ids[i];
	}
	options.prog_type = BPF_PROG_TYPE_SYSCALL;
	options.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT;
	options.map_fd = -1;
	options.kfuncs = effects;
	options.kfunc_count = EFFECT_COUNT;
	options.diagnostic = &diagnostic;
	provider = ebpfos_load_program(ROOT "/dummy-provider.bpf.o",
		"syscall/ebpfos_component_call", &options);
	if (provider < 0) {
		printf("M2_STOCK_VERIFIER_FAIL size=%zu errno=%d\n%s\n",
		       diagnostic.log_size, errno, verifier_log);
		return fail("provider load");
	}
	printf("M2_STOCK_VERIFIER_PASS provider_fd=%d\n", provider);
	provider_admission = seal(control, ROOT "/provider.descriptor.bin",
				  provider, -1, content);
	if (provider_admission < 0) return fail("provider admission");
	if (read_exact(ROOT "/publisher.manifest.bin", manifest,
		       sizeof(manifest))) return fail("manifest");
	memcpy(manifest + 56, content, 32);
	map = ebpfos_create_array_map(4, sizeof(manifest), 1, 0);
	if (map < 0 || ebpfos_map_update(map, &key, manifest, BPF_ANY) ||
	    ebpfos_map_freeze(map)) return fail("publisher map");
	publisher_kfunc.btf_id = pub_id;
	options.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_META;
	options.map_symbol = "ebpfos_executor_root_manifest";
	options.map_fd = map;
	options.kfuncs = &publisher_kfunc;
	options.kfunc_count = 1;
	options.diagnostic = &diagnostic;
	publisher = ebpfos_load_program(ROOT "/publisher.bpf.o",
		"syscall/ebpfos_executor_root_publish", &options);
	if (publisher < 0) return fail("publisher load");
	publisher_admission = seal(control, ROOT "/publisher.descriptor.bin",
				   publisher, map, NULL);
	if (publisher_admission < 0) return fail("publisher admission");
	publication.roles[0].fd = provider_admission;
	run.test.prog_fd = publisher;
	run.test.ctx_in = (uintptr_t)&publication;
	run.test.ctx_size_in = sizeof(publication);
	if (syscall(SYS_bpf, BPF_PROG_TEST_RUN, &run, sizeof(run)) ||
	    (int32_t)run.test.retval) return fail("publish");
	printf("M2_PUBLISHED handle=%llu role=%llu\n",
	       (unsigned long long)HANDLE, (unsigned long long)ROLE);
	if (route_op(route, EBPFOS_NETDEV_ROUTE_IOC_QUIESCE, &net) ||
	    route_op(route, EBPFOS_NETDEV_ROUTE_IOC_SWITCH, &net) ||
	    route_op(route, EBPFOS_NETDEV_ROUTE_IOC_RESUME, &net) ||
	    send_five("component") ||
	    route_op(route, EBPFOS_NETDEV_ROUTE_IOC_STATS, &net))
		return fail("component traffic");
	after_component = packets();
	printf("M2_COMPONENT linux=%llu component=%llu faults=%llu\n",
	       (unsigned long long)net.linux_entries,
	       (unsigned long long)net.component_entries,
	       (unsigned long long)net.faults);
	if (after_component != after_fault + 5 || net.component_entries < 5)
		return fail("component counters");
	net.flags = 0;
	if (route_op(route, EBPFOS_NETDEV_ROUTE_IOC_QUIESCE, &net) ||
	    route_op(route, EBPFOS_NETDEV_ROUTE_IOC_SWITCH, &net) ||
	    route_op(route, EBPFOS_NETDEV_ROUTE_IOC_RESUME, &net) ||
	    send_five("return-native") ||
	    route_op(route, EBPFOS_NETDEV_ROUTE_IOC_DETACH, &net))
		return fail("return native");
	if (packets() != after_component + 5)
		return fail("final packets");
	printf("M2_ORACLE_PASS packets=%d fault_rollback=1 component_entries=%llu\n",
	       packets(), (unsigned long long)net.component_entries);
	return 0;
}
