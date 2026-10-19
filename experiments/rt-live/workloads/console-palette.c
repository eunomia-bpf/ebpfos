// SPDX-License-Identifier: GPL-2.0-only
// Exercise the existing VT ioctl path; no kernel test driver or direct call.
#include <fcntl.h>
#include <linux/kd.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>

int main(void)
{
 unsigned char saved[48], input[48], output[48];
 mknod("/dev/tty1", S_IFCHR | 0600, makedev(4, 1));
 int fd = open("/dev/tty1", O_RDWR | O_NOCTTY);
 if (fd < 0 || ioctl(fd, GIO_CMAP, saved)) { perror("GIO_CMAP"); return 1; }
 int failed = 0;
 for (unsigned round = 0; round < 64; ++round) {
  for (unsigned i = 0; i < sizeof(input); ++i)
   input[i] = (unsigned char)(round * 37 + i * 19);
  if (ioctl(fd, PIO_CMAP, input) || ioctl(fd, GIO_CMAP, output) ||
      memcmp(input, output, sizeof(input))) { failed = 1; break; }
  unsigned hash = 2166136261u;
  for (unsigned i = 0; i < sizeof(output); ++i) hash = (hash ^ output[i]) * 16777619u;
  printf("console-palette,%u,%u,1\n", round, hash);
 }
 if (ioctl(fd, PIO_CMAP, saved) || ioctl(fd, GIO_CMAP, output) ||
     memcmp(saved, output, sizeof(saved))) failed = 1;
 close(fd);
 return failed;
}
