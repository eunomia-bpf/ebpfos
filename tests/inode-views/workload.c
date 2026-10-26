// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#include "control.h"
#include "runtime/link/include/object_selection.h"

static int observed = 1, control;
static unsigned long long expected_method;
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
static int create(int shared)
{
 struct rt_inode_observation result = {.shared = shared};
 require(ioctl(control, RT_INODE_CREATE, &result) == 0, "create anonymous file");
 return result.descriptor;
}
static unsigned long long check(const char *stage, int fd)
{
 struct rt_inode_observation result = {.descriptor = fd};
 struct stat stat;
 require(fstat(fd, &stat) == 0 && !(stat.st_mode & S_IFMT), "anonymous inode stat");
 errno = 0;int rc = fchmod(fd, 0600), error = errno;
 require(rc == -1 && error == EOPNOTSUPP, "Linux inode setattr result");
 if (observed) {
  require(ioctl(control, RT_INODE_OBSERVE, &result) == 0, "worker observation");
  require(result.calls == 64 && !result.errors && !result.has_mm &&
          result.method == expected_method, "inode method binding");
 }
 printf("%s,%d,%u,%u,%d,%llu,%llu\n", stage, error, result.calls, result.errors,
        result.has_mm, (unsigned long long)result.method, (unsigned long long)result.inode);
 fflush(stdout);return result.inode;
}
static void wait_file(const char *name)
{
 unsigned i;
 for (i = 0; i < 30000 && access(name, F_OK); ++i) usleep(1000);
 require(i < 30000, "inode release handshake");
}
static void ready(void)
{
 const char *value = getenv("RT_WORKLOAD_READY_FD");require(value != NULL, "ready descriptor");
 int fd = atoi(value);int64_t pid = getpid();
 require(write(fd, &pid, sizeof(pid)) == sizeof(pid), "ready handshake");close(fd);
}
static int pass_descriptor(int fd)
{
 int pair[2];char byte = 'F', ancillary[CMSG_SPACE(sizeof(fd))] = {};
 struct iovec iov = {.iov_base = &byte, .iov_len = 1};
 struct msghdr message = {.msg_iov = &iov, .msg_iovlen = 1,
                         .msg_control = ancillary, .msg_controllen = sizeof(ancillary)};
 require(socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, pair) == 0, "descriptor channel");
 struct cmsghdr *cmsg = CMSG_FIRSTHDR(&message);
 cmsg->cmsg_level = SOL_SOCKET;cmsg->cmsg_type = SCM_RIGHTS;cmsg->cmsg_len = CMSG_LEN(sizeof(fd));
 memcpy(CMSG_DATA(cmsg), &fd, sizeof(fd));
 require(sendmsg(pair[0], &message, 0) == 1, "send descriptor");
 memset(ancillary, 0, sizeof(ancillary));
 require(recvmsg(pair[1], &message, MSG_CMSG_CLOEXEC) == 1, "receive descriptor");
 cmsg = CMSG_FIRSTHDR(&message);
 require(cmsg && cmsg->cmsg_level == SOL_SOCKET && cmsg->cmsg_type == SCM_RIGHTS &&
         cmsg->cmsg_len == CMSG_LEN(sizeof(fd)), "received descriptor type");
 int received;memcpy(&received, CMSG_DATA(cmsg), sizeof(received));
 close(pair[0]);close(pair[1]);return received;
}
int main(int argc, char **argv)
{
 if (argc < 2) return 2;
 if (!strcmp(argv[1], "pinned")) {
  errno = 0;long rc = syscall(SYS_delete_module, "rt_inode_versions", O_NONBLOCK);
  require(rc == -1 && (errno == EBUSY || errno == EWOULDBLOCK), "source module must remain pinned");return 0;
 }
 if (!strcmp(argv[1], "unload")) {
  for (unsigned i = 0; i < 10000; ++i) {
   if (!syscall(SYS_delete_module, "rt_inode_versions", O_NONBLOCK)) return 0;
   if (errno != EBUSY && errno != EWOULDBLOCK) break;
   usleep(1000);
  }
  perror("source module retirement");return 1;
 }
 control = open("/dev/rt-inode-observe", O_RDWR | O_CLOEXEC);require(control >= 0, "inode observer");
 if (!strcmp(argv[1], "release-rcu")) {
  struct rt_inode_observation result = {};
  require(ioctl(control, RT_INODE_RCU_END, &result) == 0 && result.calls == 64 &&
          !result.errors && !result.has_mm && argc > 2 && result.method == symbol(argv[2]), "retained RCU callback");
  printf("rcu-after-close,95,%u,%u,%d,%llu,%llu\n", result.calls, result.errors,
         result.has_mm, (unsigned long long)result.method, (unsigned long long)result.inode);return 0;
 }
 observed = strcmp(argv[1], "native") != 0;
 if (observed) expected_method = symbol(argc > 2 ? argv[2] : "anon_inode_setattr");
 puts("stage,errno,worker_calls,worker_errors,worker_has_mm,method,inode");
 int fd = create(0);unsigned long long inode = check("new-inode", fd);
 unsigned long long selected = expected_method;
 if (observed) expected_method = symbol("anon_inode_setattr");
 int shared = create(1);check("shared-inode", shared);close(shared);
 expected_method = selected;
 require(rt_object_view_select("/manager.o", -1) == 0, "clear creator selection");
 if (!strcmp(argv[1], "rcu")) {
  struct rt_inode_observation result = {.descriptor = fd};
  require(ioctl(control, RT_INODE_RCU_BEGIN, &result) == 0 && result.method == expected_method, "begin RCU reader");
  close(fd);ready();wait_file("/output/release-inode-rcu");close(control);return 0;
 }
 int duplicate = dup(fd);require(duplicate >= 0, "duplicate file");close(fd);
 require(check("duplicate-after-clear", duplicate) == inode, "duplicate inode identity");
 int received = pass_descriptor(duplicate);close(duplicate);
 require(check("received-descriptor", received) == inode, "passed inode identity");
 pid_t child = fork();require(child >= 0, "fork");
 if (!child) {check("inherited-descriptor", received);_exit(0);}
 int status;require(waitpid(child, &status, 0) == child && WIFEXITED(status) && !WEXITSTATUS(status), "child inode operation");
 expected_method = observed ? symbol("anon_inode_setattr") : 0;
 int global = create(0);check("new-after-clear", global);close(global);
 if (!strcmp(argv[1], "hold")) {
  ready();char marker[160];snprintf(marker, sizeof(marker), "/output/release-inode-%s", argc > 3 ? argv[3] : "held");wait_file(marker);
 }
 expected_method = observed && argc > 4 ? symbol(argv[4]) : selected;
 check("retained-after-unlink", received);close(received);close(control);return 0;
}
