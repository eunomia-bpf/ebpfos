/* tools/difftest/net_adapter.h - network-device adapter contract.
 * SPDX-License-Identifier: MIT */
#ifndef DIFFTEST_NET_ADAPTER_H
#define DIFFTEST_NET_ADAPTER_H

#include <stdint.h>

/* Interface selector encoded in the trace as a small integer so the trace
 * file stays portable. */
#define DT_NET_IF_DUMMY0 0
#define DT_NET_IF_VETH0  1

/* Native oracle interface. The reference adapter drives dummy0 or a veth
 * pair in a private user+net namespace. Optional host adapters are comparator
 * diagnostics; an eBPF closure must be executed separately.
 *
 * Every mutating call returns 0 on success or -1 with errno set, exactly like
 * the syscall/ioctl it models. Read calls return the observable itself:
 *   get_mac()     the 6-byte address packed into the low 48 bits
 *   get_carrier() 0/1
 *   get_flags()   IFF_UP|IFF_PROMISC|IFF_LOWER_UP (the immediate bits; the
 *                 lagging IFF_RUNNING derived from operstate is masked out)
 *   tx()          frames accepted for transmission
 *   get_stats()   tx packets/bytes since the interface was brought up */
struct net_adapter {
	const char *name;
	void *(*init)(int if_sel);
	void (*close)(void *st);
	long (*set_mac)(void *st, const unsigned char mac[6]);
	long (*get_mac)(void *st, unsigned char mac[6]);
	long (*set_carrier)(void *st, int on);
	long (*get_carrier)(void *st);
	long (*set_up)(void *st, int on);
	long (*set_promisc)(void *st, int on);
	long (*get_flags)(void *st);
	long (*tx)(void *st, unsigned len, unsigned nframes);
	long (*get_stats)(void *st, uint64_t *tx_packets, uint64_t *tx_bytes);
	/* Header-side index the device reports (ndo_get_iflink): its own index
	 * for dummy, the peer's index for veth. */
	long (*get_iflink)(void *st);
};

/* Native oracle engine over the Linux stack, defined in linux_net_adapter.c
 * and reused by the deliberately incorrect host comparator adapter. */
struct dt_net;
/* Open the engine over an existing device (create=0) or create one in a
 * throwaway namespace (create=1) of the given kind ("dummy" or "veth"). */
struct dt_net *dt_net_open_kind(int create, const char *kind);

struct dt_net *dt_net_open(int create);
void dt_net_close(struct dt_net *n);
int dt_net_ifindex(const struct dt_net *n);

long dt_net_set_mac(struct dt_net *n, const unsigned char mac[6]);
long dt_net_get_mac(struct dt_net *n, unsigned char mac[6]);
long dt_net_set_carrier(struct dt_net *n, int on);
long dt_net_get_carrier(struct dt_net *n);
long dt_net_set_up(struct dt_net *n, int on);
long dt_net_set_promisc(struct dt_net *n, int on);
long dt_net_get_flags(struct dt_net *n);
long dt_net_tx(struct dt_net *n, unsigned len, unsigned nframes);
long dt_net_get_stats(struct dt_net *n, uint64_t *tx_packets,
		      uint64_t *tx_bytes);
long dt_net_get_iflink(struct dt_net *n);

const struct net_adapter *difftest_linux_net_adapter(void);
const struct net_adapter *difftest_buggy_net_adapter(void);

/* Link a host test object defining this symbol and replay with
 * `--kind net --adapter component`; replay.c declares it weak. */
const struct net_adapter *difftest_component_net_adapter(void);

#endif
