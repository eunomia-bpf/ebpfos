// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/syscall.h>
#include <unistd.h>
#include <stdio.h>
#include <string.h>
int main(int argc, char **argv)
{
 long pgid = syscall(SYS_getpgid, 0), sid = syscall(SYS_getsid, 0);
 printf("%ld,%ld\n", pgid, sid);
 if (argc != 2) return 2;
 if (!strcmp(argv[1], "canary")) return pgid == 63001 && sid == 63002 ? 0 : 1;
 if (!strcmp(argv[1], "native")) return pgid >= 0 && sid >= 0 && pgid != 63001 && sid != 63002 ? 0 : 1;
 return 2;
}
