/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/net.h>
#include <net/sock.h>
#include <net/rps.h>
#include <net/tcp.h>
#include <net/inet_common.h>
#include <trace/events/sock.h>
/* Existing frozen Native trace thunks, not new helpers or implementations. */
extern void call_trace_sock_recv_length(struct sock *, int, int);
/* Stock net/socket.c body: send thunk is not a Native callable export. */
static noinline void call_trace_sock_send_length(struct sock *sk, int ret, int flags)
{
 trace_sock_send_length(sk, ret, 0);
}
/* Resolve the currently installed TCP callbacks; a ULP or alternate socket
 * implementation retains the complete stock path. No fd pointer is cached. */
static __always_inline struct socket *uc1_tcp_file(struct file *file, bool write)
{
 struct socket *sock = sock_from_file(file);
 const struct proto_ops *ops;
 const struct proto *prot;
 if (!sock || sock->type != SOCK_STREAM || !(file->f_mode & FMODE_STREAM)) return NULL;
 ops = READ_ONCE(sock->ops);
 if (write ? ops->sendmsg != inet_sendmsg : ops->recvmsg != inet_recvmsg) return NULL;
 prot = READ_ONCE(sock->sk->sk_prot);
 if (write ? prot->sendmsg != tcp_sendmsg : prot->recvmsg != tcp_recvmsg) return NULL;
 return sock;
}
static __always_inline ssize_t uc1_tcp_read(struct file *file, struct socket *sock,
 char __user *buf, size_t count)
{
 struct kiocb iocb;
 struct msghdr msg = {};
 ssize_t ret;
 int flags = 0;
 if (!(file->f_mode & FMODE_READ)) return -EBADF;
 if (!(file->f_mode & FMODE_CAN_READ)) return -EINVAL;
 if (unlikely(!access_ok(buf, count))) return -EFAULT;
 ret = rw_verify_area(READ, file, NULL, count);
 if (ret) return ret;
 if (count > MAX_RW_COUNT) count = MAX_RW_COUNT;
 init_sync_kiocb(&iocb, file);
 msg.msg_iocb = &iocb;
 iov_iter_ubuf(&msg.msg_iter, ITER_DEST, buf, count);
 if (file->f_flags & O_NONBLOCK || iocb.ki_flags & IOCB_NOWAIT) flags = MSG_DONTWAIT;
 msg.msg_flags = flags;
 if (!count) ret = 0;
 else {
  ret = security_socket_recvmsg(sock, &msg, count, flags);
  if (!ret) {
   sock_rps_record_flow(sock->sk);
   ret = tcp_recvmsg(sock->sk, &msg, count, flags);
   if (trace_sock_recv_length_enabled()) call_trace_sock_recv_length(sock->sk, ret, flags);
  }
  BUG_ON(ret == -EIOCBQUEUED);
 }
 if (ret > 0) { fsnotify_access(file); add_rchar(current, ret); }
 inc_syscr(current);
 return ret;
}
static __always_inline ssize_t uc1_tcp_write(struct file *file, struct socket *sock,
 const char __user *buf, size_t count)
{
 struct kiocb iocb;
 struct msghdr msg = {};
 ssize_t ret;
 if (!(file->f_mode & FMODE_WRITE)) return -EBADF;
 if (!(file->f_mode & FMODE_CAN_WRITE)) return -EINVAL;
 if (unlikely(!access_ok(buf, count))) return -EFAULT;
 ret = rw_verify_area(WRITE, file, NULL, count);
 if (ret) return ret;
 if (count > MAX_RW_COUNT) count = MAX_RW_COUNT;
 file_start_write(file);
 init_sync_kiocb(&iocb, file);
 msg.msg_iocb = &iocb;
 iov_iter_ubuf(&msg.msg_iter, ITER_SOURCE, (void __user *)buf, count);
 if (file->f_flags & O_NONBLOCK || iocb.ki_flags & IOCB_NOWAIT) msg.msg_flags = MSG_DONTWAIT;
 if (iocb.ki_flags & IOCB_NOSIGNAL) msg.msg_flags |= MSG_NOSIGNAL;
 ret = security_socket_sendmsg(sock, &msg, count);
 if (!ret) {
  if (unlikely(inet_send_prepare(sock->sk))) ret = -EAGAIN;
  else ret = tcp_sendmsg(sock->sk, &msg, count);
  BUG_ON(ret == -EIOCBQUEUED);
  if (trace_sock_send_length_enabled()) call_trace_sock_send_length(sock->sk, ret, 0);
 }
 if (ret > 0) { fsnotify_modify(file); add_wchar(current, ret); }
 inc_syscw(current);
 file_end_write(file);
 return ret;
}
