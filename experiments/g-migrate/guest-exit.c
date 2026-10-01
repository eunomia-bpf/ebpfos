// SPDX-License-Identifier: GPL-2.0
#include <stdio.h>
#include <stdlib.h>
#include <sys/io.h>
#include <unistd.h>

int main(int argc, char **argv)
{
	int status = argc > 1 ? atoi(argv[1]) : 127;
	printf("G_GUEST_EXIT status=%d\n", status);
	fflush(stdout);
	sync();
	sleep(1);
	if (ioperm(0xf4, 1, 1)) return 125;
	outb((unsigned char)status, 0xf4);
	return 126;
}
