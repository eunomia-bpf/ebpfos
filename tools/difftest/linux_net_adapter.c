/* tools/difftest/linux_net_adapter.c - reference adapter over the real dummy0.
 * SPDX-License-Identifier: MIT
 *
 * The host has no CAP_NET_ADMIN, so dt_net_open(create=1) first enters a
 * private user+net namespace (mapping the caller's uid to root) and creates a
 * fresh dummy0 there. Inside a KVM guest the component adapter calls
 * dt_net_open(0) and drives the dummy0 that the initramfs already brought up.
 * Every operation is a plain netlink/ioctl/socket syscall, so Linux itself is
 * the semantic oracle. */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/if_link.h>
#include <linux/if_packet.h>
#include <linux/rtnetlink.h>
#include <linux/veth.h>
#include <net/ethernet.h>
#include <net/if.h>
#include <net/if_arp.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

#include "net_adapter.h"

#define DT_NET_NAME "dummy0"

struct dt_net {
	int ifindex;
	int peer;		/* peer index for veth, else 0 */
	int nl;			/* NETLINK_ROUTE socket */
	int pkt;		/* AF_PACKET SOCK_RAW socket */
	const char *name;
	uint64_t tx_packets, tx_bytes;
};

static int dt_net_set_up_peer(struct dt_net *n, int on);

/* ---- namespace setup --------------------------------------------------- */

static int write_all(const char *path, const char *text)
{
	int fd = open(path, O_WRONLY | O_CLOEXEC);
	ssize_t n;

	if (fd < 0)
		return -1;
	n = write(fd, text, strlen(text));
	close(fd);
	return n == (ssize_t)strlen(text) ? 0 : -1;
}

/* Give the caller CAP_NET_ADMIN over a throwaway net namespace. The caller's
 * outer ids must be captured before unshare(): inside the fresh namespace
 * getuid()/getgid() report the overflow id until the maps are written. */
static int enter_ns(void)
{
	long uid = (long)getuid(), gid = (long)getgid();
	char map[64];

	if (unshare(CLONE_NEWUSER | CLONE_NEWNET))
		return -1;
	write_all("/proc/self/setgroups", "deny");
	snprintf(map, sizeof(map), "0 %ld 1\n", uid);
	if (write_all("/proc/self/uid_map", map))
		return -1;
	snprintf(map, sizeof(map), "0 %ld 1\n", gid);
	if (write_all("/proc/self/gid_map", map))
		return -1;
	return 0;
}

/* ---- rtnetlink helpers ------------------------------------------------- */

static int nl_send_recv(int fd, struct nlmsghdr *req)
{
	struct sockaddr_nl sa = { .nl_family = AF_NETLINK };
	struct iovec iov = { req, req->nlmsg_len };
	struct msghdr msg = { &sa, sizeof(sa), &iov, 1, NULL, 0, 0 };
	char buf[4096];
	struct nlmsghdr *h;
	struct nlmsgerr *e;
	ssize_t n;

	if (sendmsg(fd, &msg, 0) < 0)
		return -1;
	n = recv(fd, buf, sizeof(buf), 0);
	if (n < (ssize_t)sizeof(*h))
		return -1;
	h = (struct nlmsghdr *)buf;
	if (h->nlmsg_type != NLMSG_ERROR)
		return -1;
	e = NLMSG_DATA(h);
	if (e->error) {
		errno = -e->error;
		return -1;
	}
	return 0;
}

static struct rtattr *nl_tail(struct nlmsghdr *req)
{
	return (struct rtattr *)((char *)req + NLMSG_ALIGN(req->nlmsg_len));
}

static void nl_add(struct nlmsghdr *req, int type, const void *data, int len)
{
	struct rtattr *a = nl_tail(req);

	a->rta_type = type;
	a->rta_len = (unsigned short)RTA_LENGTH(len);
	if (len)
		memcpy(RTA_DATA(a), data, len);
	req->nlmsg_len = NLMSG_ALIGN(req->nlmsg_len) + RTA_ALIGN(a->rta_len);
}

static void nl_add_str(struct nlmsghdr *req, int type, const char *s)
{
	nl_add(req, type, s, (int)strlen(s) + 1);
}

/* Append raw bytes (an rtattr payload header) into the message being built. */
static void nl_add_raw(struct nlmsghdr *req, const void *data, int len)
{
	memcpy((char *)req + NLMSG_ALIGN(req->nlmsg_len), data, len);
	req->nlmsg_len = NLMSG_ALIGN(req->nlmsg_len) + NLMSG_ALIGN(len);
}

static struct rtattr *nl_nest_begin(struct nlmsghdr *req, int type)
{
	struct rtattr *a = nl_tail(req);

	a->rta_type = type;
	a->rta_len = RTA_LENGTH(0);
	req->nlmsg_len = NLMSG_ALIGN(req->nlmsg_len) + RTA_ALIGN(a->rta_len);
	return a;
}

static void nl_nest_end(struct nlmsghdr *req, struct rtattr *a)
{
	a->rta_len = (unsigned short)((char *)req + req->nlmsg_len -
				      (char *)a);
}

/* RTM_GETLINK -> IFLA_LINK (peer index of a veth pair; 0 for a plain device
 * whose link is not set). Used to locate the peer for MTU/setup. */
static int nl_get_iflink(int ifindex)
{
	struct {
		struct nlmsghdr n;
		struct ifinfomsg i;
	} req;
	struct sockaddr_nl sa = { .nl_family = AF_NETLINK };
	char buf[8192];
	struct nlmsghdr *h;
	struct ifinfomsg *ifi;
	int alen, fd, r;

	memset(&req, 0, sizeof(req));
	req.n.nlmsg_type = RTM_GETLINK;
	req.n.nlmsg_flags = NLM_F_REQUEST | NLM_F_ACK;
	req.n.nlmsg_seq = 11;
	req.i.ifi_family = AF_UNSPEC;
	req.i.ifi_index = ifindex;
	req.n.nlmsg_len = NLMSG_LENGTH(sizeof(struct ifinfomsg));
	fd = socket(AF_NETLINK, SOCK_RAW | SOCK_CLOEXEC, NETLINK_ROUTE);
	if (fd < 0)
		return -1;
	if (sendto(fd, &req, req.n.nlmsg_len, 0, (void *)&sa, sizeof(sa)) < 0) {
		close(fd);
		return -1;
	}
	r = (int)recv(fd, buf, sizeof(buf), 0);
	close(fd);
	if (r < (int)sizeof(*h))
		return -1;
	h = (struct nlmsghdr *)buf;
	if (h->nlmsg_type != RTM_NEWLINK)
		return -1;
	ifi = NLMSG_DATA(h);
	alen = (int)h->nlmsg_len - (int)NLMSG_LENGTH(sizeof(*ifi));
	for (struct rtattr *a = (struct rtattr *)((char *)ifi +
						 NLMSG_ALIGN(sizeof(*ifi)));
	     RTA_OK(a, alen); a = RTA_NEXT(a, alen)) {
		if (a->rta_type == IFLA_LINK)
			return *(int *)RTA_DATA(a);
	}
	return 0;
}

/* Create a veth pair `a` <-> `b`: RTM_NEWLINK with IFLA_INFO_KIND="veth" and
 * the peer name in the nested IFLA_INFO_DATA/IFLA_VETH_PEER. */
static int nl_create_veth_pair(const char *a, const char *b)
{
	struct {
		struct nlmsghdr n;
		struct ifinfomsg i;
		char buf[512];
	} req;
	struct ifinfomsg peer = { .ifi_family = AF_UNSPEC };
	struct rtattr *linkinfo, *infodata;
	int fd, err;

	memset(&req, 0, sizeof(req));
	req.n.nlmsg_type = RTM_NEWLINK;
	req.n.nlmsg_flags = NLM_F_REQUEST | NLM_F_ACK | NLM_F_CREATE |
			    NLM_F_EXCL;
	req.n.nlmsg_seq = 12;
	req.i.ifi_family = AF_UNSPEC;
	req.n.nlmsg_len = NLMSG_LENGTH(sizeof(struct ifinfomsg));
	nl_add_str(&req.n, IFLA_IFNAME, a);
	linkinfo = nl_nest_begin(&req.n, IFLA_LINKINFO);
	nl_add_str(&req.n, IFLA_INFO_KIND, "veth");
	infodata = nl_nest_begin(&req.n, IFLA_INFO_DATA);
	{
		struct rtattr *p = nl_nest_begin(&req.n, VETH_INFO_PEER);

		nl_add_raw(&req.n, &peer, sizeof(peer));
		nl_add_str(&req.n, IFLA_IFNAME, b);
		nl_nest_end(&req.n, p);
	}
	nl_nest_end(&req.n, infodata);
	nl_nest_end(&req.n, linkinfo);
	fd = socket(AF_NETLINK, SOCK_RAW | SOCK_CLOEXEC, NETLINK_ROUTE);
	if (fd < 0)
		return -1;
	err = nl_send_recv(fd, &req.n);
	close(fd);
	return err;
}

/* RTM_NEWLINK with IFLA_LINKINFO/IFLA_INFO_KIND creates a device. */
static int nl_create(const char *name, const char *kind)
{
	struct {
		struct nlmsghdr n;
		struct ifinfomsg i;
		char buf[256];
	} req;
	struct rtattr *linkinfo;
	int fd, err;

	memset(&req, 0, sizeof(req));
	req.n.nlmsg_type = RTM_NEWLINK;
	req.n.nlmsg_flags = NLM_F_REQUEST | NLM_F_ACK | NLM_F_CREATE |
			    NLM_F_EXCL;
	req.n.nlmsg_seq = 1;
	req.i.ifi_family = AF_UNSPEC;
	req.n.nlmsg_len = NLMSG_LENGTH(sizeof(struct ifinfomsg));
	nl_add_str(&req.n, IFLA_IFNAME, name);
	linkinfo = nl_nest_begin(&req.n, IFLA_LINKINFO);
	nl_add_str(&req.n, IFLA_INFO_KIND, kind);
	nl_nest_end(&req.n, linkinfo);
	fd = socket(AF_NETLINK, SOCK_RAW | SOCK_CLOEXEC, NETLINK_ROUTE);
	if (fd < 0)
		return -1;
	err = nl_send_recv(fd, &req.n);
	close(fd);
	return err;
}

static int nl_set_carrier(int ifindex, int on)
{
	struct {
		struct nlmsghdr n;
		struct ifinfomsg i;
		char buf[64];
	} req;
	unsigned char v = (unsigned char)!!on;
	int fd, err;

	memset(&req, 0, sizeof(req));
	req.n.nlmsg_type = RTM_NEWLINK;
	req.n.nlmsg_flags = NLM_F_REQUEST | NLM_F_ACK;
	req.n.nlmsg_seq = 2;
	req.i.ifi_family = AF_UNSPEC;
	req.i.ifi_index = ifindex;
	req.n.nlmsg_len = NLMSG_LENGTH(sizeof(struct ifinfomsg));
	nl_add(&req.n, IFLA_CARRIER, &v, 1);
	fd = socket(AF_NETLINK, SOCK_RAW | SOCK_CLOEXEC, NETLINK_ROUTE);
	if (fd < 0)
		return -1;
	err = nl_send_recv(fd, &req.n);
	close(fd);
	return err;
}

/* RTM_GETLINK for one ifindex -> IFLA_CARRIER (netif_carrier_ok). */
static int nl_get_carrier(int ifindex, int *on)
{
	struct {
		struct nlmsghdr n;
		struct ifinfomsg i;
	} req;
	struct sockaddr_nl sa = { .nl_family = AF_NETLINK };
	char buf[8192];
	struct nlmsghdr *h;
	struct ifinfomsg *ifi;
	int alen, fd, r;

	memset(&req, 0, sizeof(req));
	req.n.nlmsg_type = RTM_GETLINK;
	req.n.nlmsg_flags = NLM_F_REQUEST | NLM_F_ACK;
	req.n.nlmsg_seq = 3;
	req.i.ifi_family = AF_UNSPEC;
	req.i.ifi_index = ifindex;
	req.n.nlmsg_len = NLMSG_LENGTH(sizeof(struct ifinfomsg));
	fd = socket(AF_NETLINK, SOCK_RAW | SOCK_CLOEXEC, NETLINK_ROUTE);
	if (fd < 0)
		return -1;
	if (sendto(fd, &req, req.n.nlmsg_len, 0, (void *)&sa, sizeof(sa)) < 0) {
		close(fd);
		return -1;
	}
	r = (int)recv(fd, buf, sizeof(buf), 0);
	close(fd);
	if (r < (int)sizeof(*h))
		return -1;
	h = (struct nlmsghdr *)buf;
	if (h->nlmsg_type != RTM_NEWLINK)
		return -1;
	ifi = NLMSG_DATA(h);
	alen = (int)h->nlmsg_len - (int)NLMSG_LENGTH(sizeof(*ifi));
	for (struct rtattr *a = (struct rtattr *)((char *)ifi +
						 NLMSG_ALIGN(sizeof(*ifi)));
	     RTA_OK(a, alen); a = RTA_NEXT(a, alen)) {
		if (a->rta_type == IFLA_CARRIER) {
			*on = !!*(unsigned char *)RTA_DATA(a);
			return 0;
		}
	}
	return -1;
}

/* ---- device engine ----------------------------------------------------- */

struct dt_net *dt_net_open_kind(int create, const char *kind)
{
	int veth = !strcmp(kind, "veth");
	const char *name = veth ? "ve0" : DT_NET_NAME;
	struct dt_net *n;

	if (create) {
		if (enter_ns())
			return NULL;
		if (veth)
			nl_create_veth_pair(name, "ve1");
		else
			nl_create(name, "dummy");
	}
	n = calloc(1, sizeof(*n));
	if (!n)
		return NULL;
	n->name = name;
	n->peer = 0;
	n->ifindex = (int)if_nametoindex(name);
	if (!n->ifindex)
		goto fail;
	if (veth) {
		n->peer = nl_get_iflink(n->ifindex);
		if (n->peer <= 0)
			goto fail;
	}
	n->nl = socket(AF_NETLINK, SOCK_RAW | SOCK_CLOEXEC, NETLINK_ROUTE);
	if (n->nl < 0)
		goto fail;
	n->pkt = socket(AF_PACKET, SOCK_RAW | SOCK_CLOEXEC, htons(ETH_P_ALL));
	if (n->pkt < 0)
		goto fail;
	/* Deterministic base state: fixed address, link up, carrier up (dummy
	 * only: veth derives carrier from its peer and rejects IFLA_CARRIER)
	 * and no promisc. get_stats counts frames this engine itself hands to
	 * the xmit path (dt_net_tx), so asynchronous background frames the
	 * device counters also see (ARP, DAD/ND, link churn) do not perturb it. */
	{
		static const unsigned char base[6] = { 0x02, 0, 0, 0, 0, 0x01 };
		int on = 0;

		if (dt_net_set_mac(n, base) || dt_net_set_promisc(n, 0) ||
		    dt_net_set_up(n, 1))
			goto fail;
		if (!veth &&
		    (nl_set_carrier(n->ifindex, 1) ||
		     nl_get_carrier(n->ifindex, &on) || !on))
			goto fail;
		/* The veth peer contributes on receive; leave it down and
		 * address-free so no frames loop back across the pair. */
		if (veth && dt_net_set_up_peer(n, 0))
			goto fail;
	}
	return n;
fail:
	dt_net_close(n);
	return NULL;
}

struct dt_net *dt_net_open(int create)
{
	return dt_net_open_kind(create, "dummy");
}

void dt_net_close(struct dt_net *n)
{
	if (!n)
		return;
	if (n->pkt >= 0)
		close(n->pkt);
	if (n->nl >= 0)
		close(n->nl);
	free(n);
}

int dt_net_ifindex(const struct dt_net *n)
{
	return n ? n->ifindex : 0;
}

static int if_flags(struct dt_net *n, short *flags)
{
	struct ifreq ifr;
	int fd = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);

	(void)n;
	if (fd < 0)
		return -1;
	memset(&ifr, 0, sizeof(ifr));
	strncpy(ifr.ifr_name, n->name, IFNAMSIZ - 1);
	if (ioctl(fd, SIOCGIFFLAGS, &ifr)) {
		close(fd);
		return -1;
	}
	*flags = ifr.ifr_flags;
	close(fd);
	return 0;
}

static int put_if_flags(struct dt_net *n, short flags)
{
	struct ifreq ifr;
	int fd = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);

	(void)n;
	if (fd < 0)
		return -1;
	memset(&ifr, 0, sizeof(ifr));
	strncpy(ifr.ifr_name, n->name, IFNAMSIZ - 1);
	ifr.ifr_flags = flags;
	if (ioctl(fd, SIOCSIFFLAGS, &ifr)) {
		close(fd);
		return -1;
	}
	close(fd);
	return 0;
}

long dt_net_set_mac(struct dt_net *n, const unsigned char mac[6])
{
	struct ifreq ifr;
	int fd = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);

	(void)n;
	if (fd < 0)
		return -1;
	memset(&ifr, 0, sizeof(ifr));
	strncpy(ifr.ifr_name, n->name, IFNAMSIZ - 1);
	ifr.ifr_hwaddr.sa_family = ARPHRD_ETHER;
	memcpy(ifr.ifr_hwaddr.sa_data, mac, 6);
	if (ioctl(fd, SIOCSIFHWADDR, &ifr)) {
		close(fd);
		return -1;
	}
	close(fd);
	return 0;
}

long dt_net_get_mac(struct dt_net *n, unsigned char mac[6])
{
	struct ifreq ifr;
	int fd = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);

	(void)n;
	if (fd < 0)
		return -1;
	memset(&ifr, 0, sizeof(ifr));
	strncpy(ifr.ifr_name, n->name, IFNAMSIZ - 1);
	if (ioctl(fd, SIOCGIFHWADDR, &ifr)) {
		close(fd);
		return -1;
	}
	memcpy(mac, ifr.ifr_hwaddr.sa_data, 6);
	close(fd);
	return 0;
}

long dt_net_set_carrier(struct dt_net *n, int on)
{
	return nl_set_carrier(n->ifindex, on);
}

long dt_net_get_carrier(struct dt_net *n)
{
	int on = 0;

	if (nl_get_carrier(n->ifindex, &on))
		return -1;
	return on;
}

long dt_net_set_up(struct dt_net *n, int on)
{
	short flags;

	if (if_flags(n, &flags))
		return -1;
	if (on == !!(flags & IFF_UP))
		return 0;
	if (on)
		flags |= IFF_UP;
	else
		flags &= (short)~IFF_UP;
	return put_if_flags(n, flags);
}

/* Bring the peer device (veth only) up or down. */
static int dt_net_set_up_peer(struct dt_net *n, int on)
{
	struct ifreq ifr;
	int fd, flags = on ? IFF_UP : 0;

	if (!n->peer)
		return 0;
	fd = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);
	if (fd < 0)
		return -1;
	memset(&ifr, 0, sizeof(ifr));
	if (!if_indextoname((unsigned)n->peer, ifr.ifr_name)) {
		close(fd);
		return -1;
	}
	if (ioctl(fd, SIOCGIFFLAGS, &ifr)) {
		close(fd);
		return -1;
	}
	if (on)
		ifr.ifr_flags |= (short)flags;
	else
		ifr.ifr_flags &= (short)~IFF_UP;
	if (ioctl(fd, SIOCSIFFLAGS, &ifr)) {
		close(fd);
		return -1;
	}
	close(fd);
	return 0;
}

long dt_net_get_iflink(struct dt_net *n)
{
	int link = nl_get_iflink(n->ifindex);

	if (link < 0)
		return -1;
	return link;
}

long dt_net_tx(struct dt_net *n, unsigned len, unsigned nframes)
{
	struct sockaddr_ll sll;
	unsigned char frame[1600];
	unsigned i;

	if (len > sizeof(frame))
		len = sizeof(frame);
	memset(frame, 0x11, len);
	memset(&sll, 0, sizeof(sll));
	sll.sll_family = AF_PACKET;
	sll.sll_ifindex = n->ifindex;
	sll.sll_halen = 6;
	memset(sll.sll_addr, 0xff, 6);
	for (i = 0; i < nframes; i++) {
		if (sendto(n->pkt, frame, len, 0, (void *)&sll,
			   sizeof(sll)) < 0)
			return -1;
	}
	n->tx_packets += nframes;
	n->tx_bytes += (uint64_t)len * nframes;
	return (long)nframes;
}

long dt_net_get_stats(struct dt_net *n, uint64_t *tx_packets, uint64_t *tx_bytes)
{
	*tx_packets = n->tx_packets;
	*tx_bytes = n->tx_bytes;
	return 0;
}

long dt_net_set_promisc(struct dt_net *n, int on)
{
	short flags;

	if (if_flags(n, &flags))
		return -1;
	if (on)
		flags |= IFF_PROMISC;
	else
		flags &= (short)~IFF_PROMISC;
	return put_if_flags(n, flags);
}

/* Immediate flag bits only: IFF_UP, IFF_PROMISC and IFF_LOWER_UP are enforced
 * synchronously, while IFF_RUNNING is derived from operstate by the 1 Hz
 * linkwatch work and therefore lags arbitrarily, so it is masked out. */
#define DT_IFF_UP        0x1
#define DT_IFF_PROMISC   0x100
#define DT_IFF_LOWER_UP  0x10000

long dt_net_get_flags(struct dt_net *n)
{
	short flags;

	if (if_flags(n, &flags))
		return -1;
	return flags & (DT_IFF_UP | DT_IFF_PROMISC | DT_IFF_LOWER_UP);
}

/* ---- struct net_adapter wrappers --------------------------------------- */

static void *lna_init(int if_sel)
{
	if (if_sel == DT_NET_IF_DUMMY0)
		return dt_net_open_kind(1, "dummy");
	if (if_sel == DT_NET_IF_VETH0)
		return dt_net_open_kind(1, "veth");
	errno = ENODEV;
	return NULL;
}

static void lna_close(void *st)
{
	dt_net_close(st);
}

static long lna_set_mac(void *st, const unsigned char mac[6])
{
	return dt_net_set_mac(st, mac);
}
static long lna_get_mac(void *st, unsigned char mac[6])
{
	return dt_net_get_mac(st, mac);
}
static long lna_set_carrier(void *st, int on)
{
	return dt_net_set_carrier(st, on);
}
static long lna_get_carrier(void *st)
{
	return dt_net_get_carrier(st);
}
static long lna_set_up(void *st, int on)
{
	return dt_net_set_up(st, on);
}
static long lna_set_promisc(void *st, int on)
{
	return dt_net_set_promisc(st, on);
}
static long lna_get_flags(void *st)
{
	return dt_net_get_flags(st);
}
static long lna_tx(void *st, unsigned len, unsigned nframes)
{
	return dt_net_tx(st, len, nframes);
}
static long lna_get_stats(void *st, uint64_t *tx_packets, uint64_t *tx_bytes)
{
	return dt_net_get_stats(st, tx_packets, tx_bytes);
}
static long lna_get_iflink(void *st)
{
	return dt_net_get_iflink(st);
}

const struct net_adapter *difftest_linux_net_adapter(void)
{
	static const struct net_adapter a = {
		.name = "linux-net",
		.init = lna_init,
		.close = lna_close,
		.set_mac = lna_set_mac,
		.get_mac = lna_get_mac,
		.set_carrier = lna_set_carrier,
		.get_carrier = lna_get_carrier,
		.set_up = lna_set_up,
		.set_promisc = lna_set_promisc,
		.get_flags = lna_get_flags,
		.tx = lna_tx,
		.get_stats = lna_get_stats,
		.get_iflink = lna_get_iflink,
	};
	return &a;
}
