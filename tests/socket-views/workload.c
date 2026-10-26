// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stddef.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/syscall.h>
#include <sys/un.h>
#include <linux/netlink.h>
#include <sys/wait.h>
#include <unistd.h>
#include "control.h"
#include "runtime/link/include/object_selection.h"

static int observed = 1;
static int handoff_mode;
static unsigned long long selected_method, original_method;
static void require(int ok, const char *message)
{if (!ok) {perror(message);exit(1);}}
static unsigned long long symbol(const char *name)
{
 FILE *stream = fopen("/proc/kallsyms", "r");
 unsigned long long address;char kind, found[512];
 require(stream != NULL, "kallsyms");
 while (fscanf(stream, "%llx %c %511s%*[^\n]\n", &address, &kind, found) == 3)
  if (!strcmp(found, name)) {fclose(stream);require(address != 0, "visible method address");return address;}
 fclose(stream);fprintf(stderr, "missing method: %s\n", name);exit(1);
}
static void check_socket(const char *stage, int fd, int expected, int type)
{
 errno = 0;
 void *memory = mmap(NULL, 4096, PROT_READ | PROT_WRITE, MAP_PRIVATE, fd, (off_t)0);
 int error = errno;
 if (memory != MAP_FAILED) munmap(memory, 4096);
 require(memory == MAP_FAILED && error == expected, "socket mmap result");
 struct rt_socket_observation result = {.descriptor = fd, .expected = expected};
 if (observed) {
  int control = open("/dev/rt-socket-observe", O_RDWR | O_CLOEXEC);
  require(control >= 0, "socket observer");
  require(ioctl(control, RT_SOCKET_OBSERVE, &result) == 0, "worker observer");
  require(result.calls == 64 && !result.errors && !result.has_mm, "worker callback result");
  require(result.method == selected_method, "socket method binding");
  close(control);
 }
 printf("%s,%d,%d,%d,%u,%u,%d,%llu", stage, type, expected, error,
        result.calls, result.errors, result.has_mm, (unsigned long long)result.method);
 if (handoff_mode) printf(",%llu", (unsigned long long)result.object);
 putchar('\n');
 fflush(stdout);
}
static void transfer(int a, int b)
{
 char buffer[16] = {};
 require(send(a, "payload", 7, 0) == 7 && recv(b, buffer, sizeof(buffer), 0) == 7 &&
         memcmp(buffer, "payload", 7) == 0, "socket payload");
}
static void wait_file(const char *name)
{
 unsigned i;
 for (i = 0; i < 30000 && access(name, F_OK); ++i) usleep(1000);
 require(i < 30000, "socket release handshake");
}
/* Independent processes exchange real files; neither process inherits the
 * other's descriptors or selection. All instrumentation stays in this fixture. */
static int handoff(int argc, char **argv)
{
 if (argc != 6) return 2;
 int receiver = !strcmp(argv[1], "receive");
 observed = strcmp(argv[3], "native") != 0;handoff_mode = 1;
 if (observed) {original_method = symbol("sock_no_mmap");selected_method = symbol(argv[3]);}
 puts("stage,type,expected,mmap_errno,worker_calls,worker_errors,worker_has_mm,method,object");
 int channel = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0), connection = channel;
 require(channel >= 0, "handoff channel");
 struct sockaddr_un address = {.sun_family = AF_UNIX};
 require(strlen(argv[2]) < sizeof(address.sun_path), "handoff path");
 strcpy(address.sun_path, argv[2]);
 if (receiver) {
  require(bind(channel, (struct sockaddr *)&address, sizeof(address)) == 0 && listen(channel, 1) == 0, "handoff listen");
  const char *ready = getenv("RT_WORKLOAD_READY_FD");
  if (ready) {int fd = atoi(ready);int64_t pid = getpid();require(write(fd, &pid, sizeof(pid)) == sizeof(pid), "handoff ready");close(fd);}
  connection = accept4(channel, NULL, NULL, SOCK_CLOEXEC);require(connection >= 0, "handoff accept");
  close(channel);unlink(argv[2]);
 } else {
  unsigned i;
  for (i = 0; i < 30000; ++i) {
   if (!connect(channel, (struct sockaddr *)&address, sizeof(address))) break;
   require(errno == ENOENT || errno == ECONNREFUSED, "handoff connect");usleep(1000);
  }
  require(i < 30000, "handoff receiver ready");
 }
 int sockets[6], types[] = {SOCK_STREAM, SOCK_DGRAM, SOCK_SEQPACKET};
 char payload = 'F';struct iovec vector = {.iov_base = &payload, .iov_len = 1};
 union {struct cmsghdr alignment;char bytes[CMSG_SPACE(sizeof(sockets))];} control = {};
 struct msghdr message = {.msg_iov = &vector, .msg_iovlen = 1, .msg_control = control.bytes, .msg_controllen = sizeof(control.bytes)};
 if (!receiver) {
  for (unsigned i = 0; i < 3; ++i) {
   require(socketpair(AF_UNIX, types[i] | SOCK_CLOEXEC, 0, sockets + 2*i) == 0, "handoff pair");
   for (unsigned j = 0; j < 2; ++j) check_socket("sent", sockets[2*i+j], ENODEV, types[i]);
  }
  struct cmsghdr *rights = CMSG_FIRSTHDR(&message);
  rights->cmsg_level = SOL_SOCKET;rights->cmsg_type = SCM_RIGHTS;rights->cmsg_len = CMSG_LEN(sizeof(sockets));
  memcpy(CMSG_DATA(rights), sockets, sizeof(sockets));
  require(sendmsg(connection, &message, 0) == 1, "send rights");
  for (unsigned i = 0; i < 6; ++i) close(sockets[i]);
  require(recv(connection, &payload, 1, 0) == 1 && payload == 'A', "handoff acknowledgement");
 } else {
  require(recvmsg(connection, &message, MSG_CMSG_CLOEXEC) == 1 && payload == 'F' && !(message.msg_flags & (MSG_CTRUNC | MSG_TRUNC)), "receive rights");
  struct cmsghdr *rights = CMSG_FIRSTHDR(&message);
  require(rights && rights->cmsg_level == SOL_SOCKET && rights->cmsg_type == SCM_RIGHTS && rights->cmsg_len == CMSG_LEN(sizeof(sockets)) && !CMSG_NXTHDR(&message, rights), "six socket rights");
  memcpy(sockets, CMSG_DATA(rights), sizeof(sockets));
  int own[2];require(socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, own) == 0, "receiver pair");
  for (unsigned phase = 0; phase < 2; ++phase) {
   for (unsigned i = 0; i < 6; ++i) {
    require(fcntl(sockets[i], F_GETFD) & FD_CLOEXEC, "received close-on-exec");
    check_socket(phase ? "retained" : "received", sockets[i], ENODEV, types[i/2]);
   }
   unsigned long long selected = selected_method;selected_method = original_method;
   for (unsigned i = 0; i < 2; ++i) check_socket(phase ? "global-retained" : "global-created", own[i], ENODEV, SOCK_STREAM);
   selected_method = selected;
   for (unsigned i = 0; i < 3; ++i) {transfer(sockets[2*i], sockets[2*i+1]);transfer(sockets[2*i+1], sockets[2*i]);}
   if (!phase) {
    require(send(connection, "A", 1, 0) == 1, "handoff acknowledgement");close(connection);connection = -1;
    wait_file(argv[5]);
    /* The release marker follows sender exit and unlink/revoke in the plan. */
    if (observed) selected_method = symbol(argv[4]);
   }
  }
  for (unsigned i = 0; i < 6; ++i) close(sockets[i]);
  close(own[0]);close(own[1]);
 }
 if (connection >= 0) close(connection);
 return 0;
}
int main(int argc, char **argv)
{
 if (argc < 2) return 2;
 if (!strcmp(argv[1], "send") || !strcmp(argv[1], "receive")) return handoff(argc, argv);
 if (!strcmp(argv[1], "pinned")) {
  errno = 0;long rc = syscall(SYS_delete_module, "rt_socket_versions", O_NONBLOCK);
  require(rc == -1 && (errno == EBUSY || errno == EWOULDBLOCK), "source module must remain pinned");
  return 0;
 }
 if (!strcmp(argv[1], "unload")) {
  unsigned i;
  for (i = 0; i < 5000; ++i) {
   if (!syscall(SYS_delete_module, "rt_socket_versions", O_NONBLOCK)) return 0;
   if (errno != EBUSY && errno != EWOULDBLOCK) break;
   usleep(1000);
  }
  perror("source module retirement");return 1;
 }
 int expected = atoi(argv[1]);
 int hold = argc > 2 && !strcmp(argv[2], "hold");
 observed = !(argc > 2 && !strcmp(argv[2], "native"));
 if (observed) {
  original_method = symbol("sock_no_mmap");
  selected_method = symbol(argc > 5 ? argv[5] : "sock_no_mmap");
 }
 puts("stage,type,expected,mmap_errno,worker_calls,worker_errors,worker_has_mm,method");
 int types[] = {SOCK_STREAM, SOCK_DGRAM, SOCK_SEQPACKET};
 for (unsigned i = 0; i < 3; ++i) {
  int pair[2];
  require(socketpair(AF_UNIX, types[i] | SOCK_CLOEXEC, 0, pair) == 0, "socketpair");
  check_socket("pair-left", pair[0], expected, types[i]);
  check_socket("pair-right", pair[1], expected, types[i]);
  transfer(pair[0], pair[1]);transfer(pair[1], pair[0]);
  close(pair[0]);close(pair[1]);
 }
 int netlink = socket(AF_NETLINK, SOCK_DGRAM | SOCK_CLOEXEC, NETLINK_USERSOCK);
 require(netlink >= 0, "netlink socket");
 check_socket("netlink", netlink, expected, SOCK_DGRAM);
 close(netlink);
 int listener = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
 require(listener >= 0, "listener");
 struct sockaddr_un address = {.sun_family = AF_UNIX};
 snprintf(address.sun_path + 1, sizeof(address.sun_path) - 1, "rt-socket-%d", getpid());
 socklen_t bytes = offsetof(struct sockaddr_un, sun_path) + 1 + strlen(address.sun_path + 1);
 require(bind(listener, (struct sockaddr *)&address, bytes) == 0 && listen(listener, 1) == 0, "bind/listen");
 check_socket("listener", listener, expected, SOCK_STREAM);
 if (observed) {
  int control = open("/dev/rt-socket-observe", O_RDWR | O_CLOEXEC);
  struct rt_socket_observation result = {};
  require(control >= 0 && ioctl(control, RT_SOCKET_KERNEL_CREATE, &result) == 0 &&
          result.result == -ENODEV && result.method == original_method, "kernel-created socket stays global");
  printf("kernel-created,%d,%d,%d,0,0,0,%llu\n", SOCK_STREAM, ENODEV, -result.result,
         (unsigned long long)result.method);fflush(stdout);close(control);
 }
 require(rt_object_view_select("/manager.o", -1) == 0, "clear creator selection");
 int client = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
 require(client >= 0 && connect(client, (struct sockaddr *)&address, bytes) == 0, "connect");
 int accepted = accept4(listener, NULL, NULL, SOCK_CLOEXEC);
 require(accepted >= 0, "accept");
 int kernel_client = -1, kernel_accepted = -1;
 if (observed) {
  kernel_client = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
  require(kernel_client >= 0 && connect(kernel_client, (struct sockaddr *)&address, bytes) == 0, "kernel accept peer");
  int control = open("/dev/rt-socket-observe", O_RDWR | O_CLOEXEC);
  struct rt_socket_observation result = {.descriptor = listener};
  require(control >= 0 && ioctl(control, RT_SOCKET_KERNEL_ACCEPT, &result) == 0, "kernel accept");
  kernel_accepted = result.descriptor;close(control);
 }
 close(listener);
 int retained = dup(accepted);require(retained >= 0, "duplicate accepted socket");close(accepted);
 check_socket("accepted-listener-closed", retained, expected, SOCK_STREAM);
 unsigned long long retained_method = selected_method;selected_method = original_method;
 check_socket("global-after-clear", client, ENODEV, SOCK_STREAM);
 selected_method = retained_method;
 if (observed) {
  check_socket("kernel-accepted-listener-closed", kernel_accepted, expected, SOCK_STREAM);
  transfer(kernel_client, kernel_accepted);transfer(kernel_accepted, kernel_client);
 }
 transfer(client, retained);transfer(retained, client);
 pid_t child = fork();require(child >= 0, "fork");
 if (!child) {check_socket("inherited-descriptor", retained, expected, SOCK_STREAM);_exit(0);}
 int status;require(waitpid(child, &status, 0) == child && WIFEXITED(status) && !WEXITSTATUS(status), "child mmap");
 if (hold) {
  const char *ready = getenv("RT_WORKLOAD_READY_FD");require(ready != NULL, "ready descriptor");
  int fd = atoi(ready);int64_t pid = getpid();
  require(write(fd, &pid, sizeof(pid)) == sizeof(pid), "ready handshake");close(fd);
  char marker[160];snprintf(marker, sizeof(marker), "/output/release-socket-%s", argc > 3 ? argv[3] : "held");
  wait_file(marker);
 }
 int after = argc > 4 ? atoi(argv[4]) : expected;
 if (observed && argc > 6) selected_method = symbol(argv[6]);
 check_socket("accepted-after-unlink", retained, after, SOCK_STREAM);
 if (observed) {
  check_socket("kernel-accepted-after-unlink", kernel_accepted, after, SOCK_STREAM);
  close(kernel_accepted);close(kernel_client);
 }
 transfer(client, retained);transfer(retained, client);
 close(retained);close(client);
 return 0;
}
