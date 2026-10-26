// SPDX-License-Identifier: GPL-2.0-only
/* Exact fixture source shared by the native diagnostic and effects reader. */
#ifdef __KERNEL__
#include <linux/fs.h>
#include <linux/net.h>
#endif
struct dentry;
struct socket;
long rt_ops_inode_old(struct dentry *dentry, char *list, __SIZE_TYPE__ size) {return 0;}
long rt_ops_inode_new(struct dentry *dentry, char *list, __SIZE_TYPE__ size) {return 17;}
int rt_ops_socket_old(struct socket *socket, int backlog) {return 0;}
int rt_ops_socket_new(struct socket *socket, int backlog) {return 29;}
