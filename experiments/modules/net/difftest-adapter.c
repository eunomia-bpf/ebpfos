// SPDX-License-Identifier: MIT
/* Lane M3 differential adapter: drives tools/difftest's net kind against the
 * generated dummy package through the live netdev route.
 *
 * The route intercepts the net_device_ops of dummy0 for an attached handle, so
 * after ATTACH + publish + SWITCH the adapter's operations are plain
 * netlink/ioctl/ethernet syscalls issued by the shared dt_net engine: the
 * kernel dispatches the mutations to the compiled component methods (set_mac,
 * carrier, rx_mode, stats, xmit) and everything else is native. Publication
 * happens once because the differential trace brings the interface up a single
 * time and replay calls init exactly once. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

#include "net_adapter.h"
#include "ebpfos-elf.h"

#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <linux/ebpfos_netdev_route.h>

/* Distinct from the oracle's 0xe3000001/0xe3000002 so both can run. */
#define M3_HANDLE UINT64_C(0xe3000011)
#define M3_ROLE   UINT64_C(0xe3000012)

/* Which generated package and which live device this adapter targets. The
 * runner passes both: dummy uses the netdev created by the initramfs, veth
 * creates a private pair. */
#ifndef M3_DEV_KIND
#define M3_DEV_KIND DT_NET_IF_DUMMY0
#endif
#ifndef M3_PROVIDER
#define M3_PROVIDER "dummy-provider.bpf.o"
#endif
#ifndef M3_MAC_ADDR
#define M3_MAC_ADDR { 0x02, 0x11, 0x22, 0x33, 0x44, 0x55 }
#endif
#ifdef M3_PACKAGE_EFFECT_NAMES
#include "effect-names.h"
#include "method-mask.h"
#else
static const char *const effect_names[] = {
	"bpf_ebpfos_effect_net_carrier_set",
	"bpf_ebpfos_effect_net_consume_skb",
	"bpf_ebpfos_effect_net_lstats_add",
	"bpf_ebpfos_effect_net_lstats_read",
	"bpf_ebpfos_effect_net_set_mac_addr",
	"bpf_ebpfos_effect_net_skb_len",
	"bpf_ebpfos_effect_net_tx_timestamp",
	"bpf_ebpfos_effect_net_validate_addr",
};
#endif
#define EFFECT_COUNT (sizeof(effect_names) / sizeof(effect_names[0]))

static char verifier_log[256 * 1024];
static int control = -1, route = -1, activated;
static uint64_t attached_ifindex;

struct mc_state {
	struct dt_net *net;
};

static int read_exact(const char *path, void *buf, size_t size)
{
	int fd = open(path, O_RDONLY | O_CLOEXEC);
	ssize_t got = fd < 0 ? -1 : read(fd, buf, size);

	if (fd >= 0)
		close(fd);
	return got == (ssize_t)size ? 0 : -1;
}

static int route_call(unsigned long cmd, uint32_t flags,
		      struct ebpfos_netdev_route_request *req)
{
	req->flags = flags;
	return ioctl(route, cmd, req);
}

/* Load the generated dummy provider, seal it, publish the handle and switch
 * the route's method_mask to the component. */
static int publish_and_switch(struct ebpfos_netdev_route_request *net)
{
	uint32_t ids[EFFECT_COUNT];
	struct ebpfos_kfunc_relocation effects[EFFECT_COUNT] = {};
	struct ebpfos_ioc_admission_seal seal = { .map_fd = -1, .admission_fd = -1 };
	struct ebpfos_verifier_diagnostic diagnostic = {
		.log = verifier_log, .log_capacity = sizeof(verifier_log),
	};
	struct ebpfos_program_load_opts options = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_fd = -1, .diagnostic = &diagnostic,
		.kfuncs = effects, .kfunc_count = EFFECT_COUNT,
	};
	struct ebpfos_ioc_root_publish publish = {
		.version = 1, .object_id = M3_HANDLE, .target_epoch = 1,
		.role_count = 1, .roles = {{ .role_type = M3_ROLE }},
	};
	size_t i;

	if (read_exact("/opt/m3/effect-ids.bin", ids, sizeof(ids)))
		return -1;
	for (i = 0; i < EFFECT_COUNT; i++) {
		effects[i].symbol = effect_names[i];
		effects[i].btf_id = ids[i];
	}
	seal.prog_fd = ebpfos_load_program("/opt/m3/" M3_PROVIDER,
		"syscall/ebpfos_component_call", &options);
	if (seal.prog_fd < 0) {
		fprintf(stderr, "M3_NET_LOAD_FAIL size=%zu errno=%d\n%s\n",
			diagnostic.log_size, errno, verifier_log);
		return -1;
	}
	if (read_exact("/opt/m3/provider.descriptor.bin", &seal.descriptor,
		       sizeof(seal.descriptor)) ||
	    ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &seal))
		return -1;
	publish.roles[0].admission_fd = seal.admission_fd;
	if (ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &publish))
		return -1;
	if (route_call(EBPFOS_NETDEV_ROUTE_IOC_QUIESCE, 0, net) ||
	    route_call(EBPFOS_NETDEV_ROUTE_IOC_SWITCH,
		       EBPFOS_NETDEV_ROUTE_F_COMPONENT, net) ||
	    route_call(EBPFOS_NETDEV_ROUTE_IOC_RESUME, 0, net))
		return -1;
	return 0;
}

static int mc_activate(void)
{
	struct ebpfos_netdev_route_request net = {
		.handle = M3_HANDLE,
		.role = M3_ROLE,
		.ifindex = (int32_t)attached_ifindex,
	};

	if (activated)
		return 0;
	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	route = open("/dev/ebpfos-netdev-route", O_RDWR | O_CLOEXEC);
	if (control < 0 || route < 0) {
		fprintf(stderr, "M3_NET_OPEN_FAIL control=%d route=%d errno=%d\n",
			control, route, errno);
		return -1;
	}
#ifdef EBPFOS_PACKAGE_METHOD_MASK
	net.method_mask = EBPFOS_PACKAGE_METHOD_MASK;
#endif
	if (route_call(EBPFOS_NETDEV_ROUTE_IOC_ATTACH, 0, &net)) {
		fprintf(stderr, "M3_NET_ATTACH_FAIL ifindex=%d handle=%llx errno=%d\n",
			net.ifindex, (unsigned long long)net.handle, errno);
		return -1;
	}
	if (publish_and_switch(&net)) {
		fprintf(stderr, "M3_NET_PUBLISH_FAIL ifindex=%d errno=%d\n",
			net.ifindex, errno);
		return -1;
	}
	activated = 1;
	return 0;
}

static void *mc_init(int if_sel)
{
	struct mc_state *s = calloc(1, sizeof(*s));

	if (!s)
		return NULL;
	if (if_sel != M3_DEV_KIND) {
		errno = ENODEV;
		goto fail;
	}
	s->net = dt_net_open_kind(0,
				  M3_DEV_KIND == DT_NET_IF_VETH0 ? "veth" : "dummy");
	if (!s->net)
		goto fail;
	attached_ifindex = (uint64_t)dt_net_ifindex(s->net);
	if (mc_activate())
		goto fail;
	return s;
fail:
	if (s->net)
		dt_net_close(s->net);
	free(s);
	return NULL;
}

static void mc_close(void *st)
{
	struct mc_state *s = st;

	if (!s)
		return;
	if (activated) {
		struct ebpfos_netdev_route_request net = {
			.handle = M3_HANDLE, .role = M3_ROLE,
			.ifindex = (int32_t)attached_ifindex,
		};
		/* stderr only: the differential compares stdout, so this proof
		 * that the route actually dispatched to the component does not
		 * perturb the trace log. */
		if (route_call(EBPFOS_NETDEV_ROUTE_IOC_STATS, 0, &net))
			fprintf(stderr, "M3_NET_STATS_FAIL errno=%d\n", errno);
		else
			fprintf(stderr, "M3_NET_STATS linux=%llu component=%llu faults=%llu mask=0x%llx\n",
				(unsigned long long)net.linux_entries,
				(unsigned long long)net.component_entries,
				(unsigned long long)net.faults,
				(unsigned long long)net.method_mask);
		route_call(EBPFOS_NETDEV_ROUTE_IOC_DETACH, 0, &net);
		activated = 0;
	}
	dt_net_close(s->net);
	free(s);
}

static long mc_set_mac(void *st, const unsigned char mac[6])
{
	return dt_net_set_mac(((struct mc_state *)st)->net, mac);
}
static long mc_get_mac(void *st, unsigned char mac[6])
{
	return dt_net_get_mac(((struct mc_state *)st)->net, mac);
}
static long mc_set_carrier(void *st, int on)
{
	return dt_net_set_carrier(((struct mc_state *)st)->net, on);
}
static long mc_get_carrier(void *st)
{
	return dt_net_get_carrier(((struct mc_state *)st)->net);
}
static long mc_set_up(void *st, int on)
{
	return dt_net_set_up(((struct mc_state *)st)->net, on);
}
static long mc_set_promisc(void *st, int on)
{
	return dt_net_set_promisc(((struct mc_state *)st)->net, on);
}
static long mc_get_flags(void *st)
{
	return dt_net_get_flags(((struct mc_state *)st)->net);
}
static long mc_tx(void *st, unsigned len, unsigned nframes)
{
	return dt_net_tx(((struct mc_state *)st)->net, len, nframes);
}
static long mc_get_stats(void *st, uint64_t *tx_packets, uint64_t *tx_bytes)
{
	return dt_net_get_stats(((struct mc_state *)st)->net, tx_packets,
				tx_bytes);
}
static long mc_get_iflink(void *st)
{
	return dt_net_get_iflink(((struct mc_state *)st)->net);
}

const struct net_adapter *difftest_component_net_adapter(void)
{
	static const struct net_adapter a = {
		.name = "m3-component-net",
		.init = mc_init,
		.close = mc_close,
		.set_mac = mc_set_mac,
		.get_mac = mc_get_mac,
		.set_carrier = mc_set_carrier,
		.get_carrier = mc_get_carrier,
		.set_up = mc_set_up,
		.set_promisc = mc_set_promisc,
		.get_flags = mc_get_flags,
		.tx = mc_tx,
		.get_stats = mc_get_stats,
		.get_iflink = mc_get_iflink,
	};
	return &a;
}
