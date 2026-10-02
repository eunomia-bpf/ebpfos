// SPDX-License-Identifier: MIT
/* KVM live netdev replacement: native, fault rollback, component, native. */
#define _GNU_SOURCE
#include "ebpfos-elf.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <linux/ebpfos_netdev_route.h>
#include <net/if.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#ifdef EBPFOS_STRUCTOPS_BENCH
#include "net-bench.h"
#endif

#define ROOT "/opt/m2"
#define HANDLE UINT64_C(0xe3000001)
#define ROLE UINT64_C(0xe3000002)
#ifdef M2_GENERATED_PACKAGE
#include "method-mask.h"
#define VETH_METHOD_MASK EBPFOS_PACKAGE_METHOD_MASK
#else
#ifdef M2_VETH_SOURCE
#define VETH_METHOD_MASK ((1ULL << 1) | (1ULL << 7))
#else
#define VETH_METHOD_MASK (1ULL << 1)
#endif
#endif

#if defined(M2_GENERATED_PACKAGE) || defined(M2_PACKAGE_EFFECT_NAMES)
#include "effect-names.h"
#else
#ifdef M2_VETH
static const char *const effect_names[] = {
#ifdef M2_VETH_SOURCE
	"bpf_ebpfos_effect_net_consume_skb",
	"bpf_ebpfos_effect_net_native_xmit",
	"bpf_ebpfos_effect_net_peer_forward_plain",
	"bpf_ebpfos_effect_net_peer_ifindex",
	"bpf_ebpfos_effect_net_peer_rx_mode",
	"bpf_ebpfos_effect_net_private_atomic64_add",
	"bpf_ebpfos_effect_net_skb_headlen",
	"bpf_ebpfos_effect_net_skb_len",
	"bpf_ebpfos_effect_net_skb_might_realloc",
	"bpf_ebpfos_effect_net_skb_pull_tail",
	"bpf_ebpfos_effect_net_skb_queue_mapping",
	"bpf_ebpfos_effect_net_swstats_tx_add",
	"bpf_ebpfos_effect_net_tx_timestamp",
#else
	"bpf_ebpfos_effect_net_peer_forward",
	"bpf_ebpfos_effect_net_peer_rx_mode",
	"bpf_ebpfos_effect_net_native_xmit",
#endif
};
#elif defined(M2_SOURCE_PROVIDER)
static const char *const effect_names[] = {
	"bpf_ebpfos_effect_net_skb_len",
	"bpf_ebpfos_effect_net_lstats_add",
	"bpf_ebpfos_effect_net_tx_timestamp",
	"bpf_ebpfos_effect_net_consume_skb",
	"bpf_ebpfos_effect_net_lstats_read",
	"bpf_ebpfos_effect_net_carrier_set",
	"bpf_ebpfos_effect_net_validate_addr",
	"bpf_ebpfos_effect_net_set_mac_addr",
};
#else
static const char *const effect_names[] = {
	"bpf_ebpfos_effect_net_skb_len",
	"bpf_ebpfos_effect_net_tx_complete",
	"bpf_ebpfos_effect_net_validate_addr",
	"bpf_ebpfos_effect_net_set_mac_addr",
	"bpf_ebpfos_effect_net_lstats_read",
	"bpf_ebpfos_effect_net_carrier_set",
};
#endif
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
#ifdef M2_VETH
	int fd = open("/sys/class/net/ve0/statistics/tx_packets", O_RDONLY);
#else
	int fd = open("/sys/class/net/dummy0/statistics/tx_packets", O_RDONLY);
#endif
	ssize_t count = fd < 0 ? -1 : read(fd, text, sizeof(text) - 1);
	if (fd >= 0) close(fd);
	return count > 0 ? atoi(text) : -1;
}

static int send_five(const char *phase)
{
	int before = packets();
#ifdef M2_VETH
	int status = system("/bin/busybox ping -I ve0 -c 5 -W 1 10.18.0.2 >/dev/null 2>&1");
#else
	int status = system("/bin/busybox ping -I dummy0 -c 5 -W 1 198.51.100.2 >/dev/null 2>&1");
#endif
	int after = packets();
	printf("M2_TRAFFIC phase=%s before=%d after=%d ping_status=%d\n",
	       phase, before, after, status);
#ifdef M2_VETH
	/* A neighbor refresh can add one ARP frame across a cutover. */
	if (before < 0 || after < before + 5 || after > before + 6)
		return -1;
	if (status) return -1;
#else
	if (before < 0 || after != before + 5) return -1;
#endif
	return 0;
}

#if defined(M2_SOURCE_PROVIDER) && !defined(M2_VETH)
static int exercise_dummy_ops(void)
{
	const char *const commands[] = {
		"/sbin/ip link set dummy0 address 02:11:22:33:44:55",
		"/sbin/ip link set dummy0 promisc on",
		"/sbin/ip link set dummy0 carrier off",
		"/sbin/ip link set dummy0 carrier on",
		"/sbin/ip link set dummy0 down",
		"/sbin/ip link set dummy0 up",
		"/sbin/ip -s link show dummy0 >/dev/null",
	};

	for (size_t i = 0; i < sizeof(commands) / sizeof(commands[0]); i++)
		if (system(commands[i])) {
			printf("M2_OP_FAIL index=%zu command=%s\n", i, commands[i]);
			return -1;
		}
	usleep(250000); /* ndo_set_rx_mode_async runs on the kernel workqueue. */
	return 0;
}
#endif

int main(void)
{
	struct ebpfos_program_load_opts options = {};
	struct ebpfos_verifier_diagnostic diagnostic = {
		.log = verifier_log, .log_capacity = sizeof(verifier_log),
	};
	struct ebpfos_kfunc_relocation effects[EFFECT_COUNT] = {};
	struct ebpfos_netdev_route_request net = {
		.handle = HANDLE, .role = ROLE,
#if defined(M2_VETH) || defined(M2_GENERATED_PACKAGE)
		.method_mask = VETH_METHOD_MASK,
#endif
	};
	struct ebpfos_ioc_root_publish publication = {
		.version = 1, .object_id = HANDLE, .target_epoch = 1,
		.role_count = 1, .roles = {{ .role_type = ROLE }},
	};
	uint32_t ids[EFFECT_COUNT];
	int control, route, provider, provider_admission;
	int baseline, after_fault, after_component;

	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	route = open("/dev/ebpfos-netdev-route", O_RDWR | O_CLOEXEC);
	if (control < 0 || route < 0)
		return fail("control or route open");
	net.ifindex = if_nametoindex(
#ifdef M2_VETH
		"ve0"
#else
		"dummy0"
#endif
	);
	if (!net.ifindex)
		return fail("ifindex");
#ifdef EBPFOS_STRUCTOPS_BENCH
	if (bench_dummy_xmit(net.ifindex, "direct-native"))
		return fail("direct native benchmark");
#endif
	if (route_op(route, EBPFOS_NETDEV_ROUTE_IOC_ATTACH, &net))
		return fail("attach");
#ifdef EBPFOS_STRUCTOPS_BENCH
	if (bench_dummy_xmit(net.ifindex, "l1-native"))
		return fail("routed native benchmark");
#endif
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
	if (
#ifdef M2_VETH
	    after_fault < baseline + 5 || after_fault > baseline + 6 ||
#else
	    after_fault != baseline + 5 ||
#endif
	    !net.faults)
		return fail("fault counters");
	if (read_exact(ROOT "/effect-ids.bin", ids, sizeof(ids)))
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
	provider = ebpfos_load_program(ROOT
#ifdef M2_VETH
		"/veth-provider.bpf.o",
#else
		"/dummy-provider.bpf.o",
#endif
		"syscall/ebpfos_component_call", &options);
	if (provider < 0) {
		printf("M2_STOCK_VERIFIER_FAIL size=%zu errno=%d\n%s\n",
		       diagnostic.log_size, errno, verifier_log);
		return fail("provider load");
	}
	printf("M2_STOCK_VERIFIER_PASS provider_fd=%d\n", provider);
	provider_admission = seal(control, ROOT "/provider.descriptor.bin",
				  provider, -1, NULL);
	if (provider_admission < 0) return fail("provider admission");
	publication.roles[0].admission_fd = provider_admission;
	if (ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &publication))
		return fail("publish");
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
	if (
#ifdef M2_VETH
	    after_component < after_fault + 5 ||
	    after_component > after_fault + 6 ||
#else
	    after_component != after_fault + 5 ||
#endif
	    net.component_entries < 5)
		return fail("component counters");
#ifdef M2_VETH
	if (net.method_mask != VETH_METHOD_MASK ||
	    net.method_entries[1] < 5 || net.faults != 1)
		return fail("veth route counters");
#ifdef M2_VETH_SOURCE
	{
		char text[32] = {};
		int fd = open("/sys/class/net/ve0/iflink", O_RDONLY | O_CLOEXEC);
		ssize_t count = fd < 0 ? -1 : read(fd, text, sizeof(text) - 1);
		if (fd >= 0) close(fd);
		int peer_ifindex = count > 0 ? atoi(text) : 0;
		if (peer_ifindex <= 0)
			return fail("veth iflink read");
		if (route_op(route, EBPFOS_NETDEV_ROUTE_IOC_STATS, &net) ||
		    !net.method_entries[7])
			return fail("veth source iflink entry");
		printf("M2_VETH_SOURCE_IFLINK entries=%llu peer_ifindex=%d\n",
		       (unsigned long long)net.method_entries[7], peer_ifindex);
	}
#endif
	printf("M2_DELEGATED entries=%llu\n",
	       (unsigned long long)net.delegated_entries);
#ifdef M2_VETH_NATIVE_HANDLE
	if (net.delegated_entries < 5)
		return fail("veth NAPI handle calls");
#else
	if (net.delegated_entries)
		return fail("veth plain peer forwarding");
#endif
#endif
#if defined(M2_SOURCE_PROVIDER) && !defined(M2_VETH)
	if (exercise_dummy_ops() ||
	    route_op(route, EBPFOS_NETDEV_ROUTE_IOC_STATS, &net))
		return fail("dummy ops");
	printf("M2_ALL_OPS xmit=%llu validate=%llu rx_mode=%llu mac=%llu "
	       "stats=%llu carrier=%llu faults=%llu\n",
	       (unsigned long long)net.method_entries[1],
	       (unsigned long long)net.method_entries[2],
	       (unsigned long long)net.method_entries[3],
	       (unsigned long long)net.method_entries[4],
	       (unsigned long long)net.method_entries[5],
	       (unsigned long long)net.method_entries[6],
	       (unsigned long long)net.faults);
	for (int method = 1; method <= 6; method++)
		if (!net.method_entries[method] || net.faults != 1)
			return fail("component method coverage");
#endif
	net.flags = 0;
#ifdef EBPFOS_STRUCTOPS_BENCH
	if (route_op(route, EBPFOS_NETDEV_ROUTE_IOC_STATS, &net))
		return fail("benchmark starting stats");
	{
		uint64_t before_component = net.component_entries;
		uint64_t before_linux = net.linux_entries;
		if (bench_dummy_xmit(net.ifindex, "l1-component"))
			return fail("component benchmark");
		if (route_op(route, EBPFOS_NETDEV_ROUTE_IOC_STATS, &net) ||
		    net.component_entries < before_component + 15000 ||
		    net.linux_entries != before_linux)
			return fail("component benchmark route counters");
		printf("L1_BENCH_ROUTE component_delta=%llu linux_delta=%llu\n",
		       (unsigned long long)(net.component_entries - before_component),
		       (unsigned long long)(net.linux_entries - before_linux));
	}
	after_component = packets();
#endif
	if (route_op(route, EBPFOS_NETDEV_ROUTE_IOC_QUIESCE, &net) ||
	    route_op(route, EBPFOS_NETDEV_ROUTE_IOC_SWITCH, &net) ||
	    route_op(route, EBPFOS_NETDEV_ROUTE_IOC_RESUME, &net) ||
	    send_five("return-native") ||
	    route_op(route, EBPFOS_NETDEV_ROUTE_IOC_DETACH, &net))
		return fail("return native");
	if (
#ifdef M2_VETH
	    packets() < after_component + 5 ||
	    packets() > after_component + 6
#else
	    packets() != after_component + 5
#endif
	)
		return fail("final packets");
	printf("M2_ORACLE_PASS packets=%d fault_rollback=1 component_entries=%llu\n",
	       packets(), (unsigned long long)net.component_entries);
	return 0;
}
