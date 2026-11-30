/* SPDX-License-Identifier: GPL-2.0 */
/* Upstream 5fd0783b99d4af98f65cd58b56ec203d1d426104 */
void udp_lib_hash4(struct sock *sk, u16 hash)
{
	struct udp_hslot *hslot, *hslot2, *hslot4;
	struct net *net = sock_net(sk);
	struct udp_table *udptable;

	udptable = net->ipv4.udp_table;
	hslot = udp_hashslot(udptable, net, udp_sk(sk)->udp_port_hash);

	/* A connected socket can re-connect to another address. rehash()
	 * relocates it, but only runs when the local address changes, so a
	 * socket bound to a specific address would stay filed under the
	 * previous peer's hash. Move it here.
	 */
	if (udp_hashed4(sk)) {
		if (udp_sk(sk)->udp_lrpa_hash != hash) {
			spin_lock_bh(&hslot->lock);
			udp_rehash4(udptable, sk, hash);
			spin_unlock_bh(&hslot->lock);
		}
		return;
	}

	hslot2 = udp_hashslot2(udptable, udp_sk(sk)->udp_portaddr_hash);
	hslot4 = udp_hashslot4(udptable, hash);
	udp_sk(sk)->udp_lrpa_hash = hash;

	spin_lock_bh(&hslot->lock);
	if (rcu_access_pointer(sk->sk_reuseport_cb))
		reuseport_detach_sock(sk);

	spin_lock(&hslot4->lock);
	hlist_nulls_add_head_rcu(&udp_sk(sk)->udp_lrpa_node,
				 &hslot4->nulls_head);
	hslot4->count++;
	spin_unlock(&hslot4->lock);

	spin_lock(&hslot2->lock);
	udp_hash4_inc(hslot2);
	spin_unlock(&hslot2->lock);

	spin_unlock_bh(&hslot->lock);
}
