/* tools/difftest/buggy_net_adapter.c - deliberately broken dummy component.
 * SPDX-License-Identifier: MIT
 *
 * Models one plausible componentization defect: the generated ndo_set_mac_address
 * shim reports success but only records the address in a shadow copy, never
 * committing it to the device. Every subsequent read of the real hardware
 * address therefore still returns the power-on address, so the first get_mac
 * after a set_mac diverges from the reference. All other operations reuse the
 * live device engine, so this is the only observable difference. */
#define _GNU_SOURCE
#include <errno.h>
#include <stdlib.h>
#include <string.h>

#include "net_adapter.h"

struct bn_state {
	struct dt_net *net;
	unsigned char mac[6];
};

static void *bna_init(int if_sel)
{
	struct bn_state *s = calloc(1, sizeof(*s));
	const char *kind;

	if (!s)
		return NULL;
	if (if_sel == DT_NET_IF_DUMMY0)
		kind = "dummy";
	else if (if_sel == DT_NET_IF_VETH0)
		kind = "veth";
	else {
		free(s);
		errno = ENODEV;
		return NULL;
	}
	s->net = dt_net_open_kind(1, kind);
	if (!s->net) {
		free(s);
		return NULL;
	}
	if (dt_net_get_mac(s->net, s->mac)) {
		dt_net_close(s->net);
		free(s);
		return NULL;
	}
	return s;
}

static void bna_close(void *st)
{
	struct bn_state *s = st;

	if (!s)
		return;
	dt_net_close(s->net);
	free(s);
}

static long bna_set_mac(void *st, const unsigned char mac[6])
{
	struct bn_state *s = st;

	/* commit lost: only the shadow copy moves */
	memcpy(s->mac, mac, 6);
	return 0;
}

static long bna_get_mac(void *st, unsigned char mac[6])
{
	/* reads the device, not the shadow, so it keeps the stale address */
	return dt_net_get_mac(((struct bn_state *)st)->net, mac);
}

static long bna_set_carrier(void *st, int on)
{
	return dt_net_set_carrier(((struct bn_state *)st)->net, on);
}
static long bna_get_carrier(void *st)
{
	return dt_net_get_carrier(((struct bn_state *)st)->net);
}
static long bna_set_up(void *st, int on)
{
	return dt_net_set_up(((struct bn_state *)st)->net, on);
}
static long bna_set_promisc(void *st, int on)
{
	return dt_net_set_promisc(((struct bn_state *)st)->net, on);
}
static long bna_get_flags(void *st)
{
	return dt_net_get_flags(((struct bn_state *)st)->net);
}
static long bna_tx(void *st, unsigned len, unsigned nframes)
{
	return dt_net_tx(((struct bn_state *)st)->net, len, nframes);
}
static long bna_get_stats(void *st, uint64_t *tx_packets, uint64_t *tx_bytes)
{
	return dt_net_get_stats(((struct bn_state *)st)->net, tx_packets,
				tx_bytes);
}
static long bna_get_iflink(void *st)
{
	return dt_net_get_iflink(((struct bn_state *)st)->net);
}

const struct net_adapter *difftest_buggy_net_adapter(void)
{
	static const struct net_adapter a = {
		.name = "buggy-net",
		.init = bna_init,
		.close = bna_close,
		.set_mac = bna_set_mac,
		.get_mac = bna_get_mac,
		.set_carrier = bna_set_carrier,
		.get_carrier = bna_get_carrier,
		.set_up = bna_set_up,
		.set_promisc = bna_set_promisc,
		.get_flags = bna_get_flags,
		.tx = bna_tx,
		.get_stats = bna_get_stats,
		.get_iflink = bna_get_iflink,
	};
	return &a;
}
