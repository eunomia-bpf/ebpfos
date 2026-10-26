// SPDX-License-Identifier: GPL-2.0-only
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "control.h"

static void require(int condition, const char *message)
{if (!condition) {perror(message);exit(1);}}
static void call(int fd, unsigned op, struct rt_operations_request *request)
{require(ioctl(fd, op, request) == 0, "operations ioctl");}
int main(int argc, char **argv)
{
 const char *names[] = {"inode", "socket", "scheduler"};
 const unsigned old[] = {0, 0, 1}, changed[] = {17, 29, 43};
 unsigned kind, variant, index;
 if (argc == 2) {
  struct rt_operations_request request = {};
  int fd = open("/dev/rt-operations", O_RDWR | O_CLOEXEC);
  require(fd >= 0, "open selection controller");
  call(fd, RT_OP_SELECTED, &request);
  printf("generation\n%llu\n", request.generation);
  require(request.generation == strtoull(argv[1], NULL, 10), "inherited selection");
  require(close(fd) == 0, "close selection controller");
  return 0;
 }
 puts("kind,variant,phase,calls,value,bound_slots,preserved,worker_has_mm");
 for (kind = 0; kind < 3; ++kind) {
  for (variant = 0; variant < 2; ++variant) {
   struct rt_operations_request request = {.kind = kind, .variant = variant, .generation = 9};
   int fd = open("/dev/rt-operations", O_RDWR | O_CLOEXEC);
   require(fd >= 0, "open controller");
   call(fd, RT_OP_PREPARE, &request);
   require(request.bound == 1 && request.original != request.selected && request.preserved,
           "prepared table");
   /* The private object is the only remaining owner of its view/code. */
   require(close(request.descriptor) == 0, "close view");
   for (index = 0; index < 64; ++index) {
    call(fd, RT_OP_CALL, &request);
    require(request.value == (variant ? changed[kind] : old[kind]) && !request.worker_has_mm,
            "worker result after descriptor close");
   }
   printf("%s,%u,lease_after_close,64,%llu,%u,%llu,%llu\n", names[kind], variant,
          request.value, request.bound, request.preserved, request.worker_has_mm);
   call(fd, RT_OP_DROP, &request);
   require(ioctl(fd, RT_OP_CALL, &request) == -1 && errno == ENOENT, "dropped object");
   require(close(fd) == 0, "close controller");
  }
  {
   struct rt_operations_request request = {.kind = kind, .variant = 1, .generation = 10};
   int fd = open("/dev/rt-operations", O_RDWR | O_CLOEXEC);
   require(fd >= 0, "open revoke controller");
   call(fd, RT_OP_PREPARE, &request);
   call(fd, RT_OP_REVOKE, &request);
   require(close(request.descriptor) == 0, "close revoked view");
   for (index = 0; index < 64; ++index) {
    call(fd, RT_OP_CALL, &request);
    require(request.value == old[kind] && !request.worker_has_mm, "revoked result");
   }
   printf("%s,1,revoked,64,%llu,%u,%llu,%llu\n", names[kind], request.value,
          request.bound, request.preserved, request.worker_has_mm);
   require(close(fd) == 0, "close revoked object");
  }
  {
   struct rt_operations_request request = {.kind = kind, .variant = 1, .wrong_size = 1};
   int fd = open("/dev/rt-operations", O_RDWR | O_CLOEXEC);
   require(fd >= 0, "open mismatch controller");
   require(ioctl(fd, RT_OP_PREPARE, &request) == -1 && errno == EPROTOTYPE,
           "table size mismatch must refuse");
   printf("%s,1,size_refused,0,0,0,0,0\n", names[kind]);
   require(close(fd) == 0, "close mismatch controller");
  }
 }
 return 0;
}
