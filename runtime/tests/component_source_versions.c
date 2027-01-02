// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Changed native test versions with distinct results and real socket cleanup. */
#include <linux/module.h>
#include <linux/net.h>
#include <net/sock.h>
#define BODY __attribute__((__noinline__,optnone)) __visible
BODY int rt_component_getsockopt(struct socket *socket, int level, int option,
                                char __user *value, int __user *length)
{
#if RT_SOURCE_VERSION == 2
 return -ENOSPC;
#else
 return -EOVERFLOW;
#endif
}
BODY int rt_component_shutdown(struct socket *socket, int how)
{
#if RT_SOURCE_VERSION == 2
 return -EROFS;
#else
 return -EFBIG;
#endif
}
BODY int rt_component_socket_release(struct socket *socket)
{ sk_common_release(socket->sk); return 0; }
static int __init start(void) { return 0; }
static void __exit finish(void) {}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
