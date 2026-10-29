// SPDX-License-Identifier: GPL-2.0-only
/* Original source methods. The owner already holds the inode/socket lock.
 * No version checks an invariant or performs an admission operation here. */
#include <linux/fs.h>
#include <net/sock.h>
#define METHOD __visible noinline
#define DECL(v) void f7_inode_##v(struct inode *); void f7_sock_##v(struct sock *)
DECL(old);DECL(good);DECL(bad);
/* Original readers require a valid index. A peer leaving 8..15 would make
 * their next source access out of bounds; admission prevents that execution. */
static const unsigned next[8] = {1,2,3,4,5,6,7,0};
METHOD void f7_inode_old(struct inode *p) { p->i_generation = next[p->i_generation]; }
METHOD void f7_inode_good(struct inode *p) { p->i_generation = (p->i_generation + 1) & 3; }
METHOD void f7_inode_bad(struct inode *p) { p->i_generation = (p->i_generation + 1) & 15; }
METHOD void f7_sock_old(struct sock *p) { p->sk_priority = next[p->sk_priority]; }
METHOD void f7_sock_good(struct sock *p) { p->sk_priority = (p->sk_priority + 1) & 3; }
METHOD void f7_sock_bad(struct sock *p) { p->sk_priority = (p->sk_priority + 1) & 15; }
/* Separate source unit prevents folding the original dispatch in the owner. */
struct f7_methods {void (*inode)(struct inode *);void (*sock)(struct sock *);};
const struct f7_methods f7_original_methods = {f7_inode_old, f7_sock_old};
