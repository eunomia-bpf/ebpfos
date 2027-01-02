// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* A real socket and sock, with ordinary native allocation and destruction. */
#include <linux/module.h>
#include <linux/net.h>
#include <net/sock.h>

#define BODY __attribute__((__noinline__,optnone)) __visible
static int family = AF_MAX-1;
module_param(family, int, 0444);
BODY int rt_component_getsockopt(struct socket *socket, int level, int option,
                                char __user *value, int __user *length)
{ return -ENOMSG; }
BODY int rt_component_shutdown(struct socket *socket, int how)
{ return -EINVAL; }
BODY int rt_component_socket_release(struct socket *socket)
{ sk_common_release(socket->sk); return 0; }
static void unhash(struct sock *sock) {}
static struct proto protocol = {
 .name = "RT component", .owner = THIS_MODULE,
 .obj_size = sizeof(struct sock), .unhash = unhash,
};
static const struct proto_ops rt_component_socket_ops = {
 .family = AF_MAX-1, .owner = THIS_MODULE,
 .release = rt_component_socket_release,
 .getsockopt = rt_component_getsockopt, .shutdown = rt_component_shutdown,
};
static int create(struct net *net, struct socket *socket, int number, int kernel)
{
 struct sock *sock = sk_alloc(net, family, GFP_KERNEL, &protocol, kernel);
 if (!sock) return -ENOMEM;
 sock_init_data(socket, sock);
 socket->ops = &rt_component_socket_ops;
 return 0;
}
static const struct net_proto_family registration = {
 .family = AF_MAX-1, .owner = THIS_MODULE, .create = create,
};
static int __init start(void)
{
 int error = proto_register(&protocol, 1);
 if (error) return error;
 error = sock_register(&registration);
 if (error) proto_unregister(&protocol);
 return error;
}
static void __exit finish(void) { sock_unregister(family); proto_unregister(&protocol); }
module_init(start);module_exit(finish);
MODULE_LICENSE("GPL");
