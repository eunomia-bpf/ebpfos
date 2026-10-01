// SPDX-License-Identifier: GPL-2.0
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/eventfd.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <fcntl.h>

#define G_EVENTFD _IO('g', 1)
#define G_PIPE _IO('g', 2)

int main(void)
{
	int control = open("/dev/g-migrate", O_RDONLY);
	int event = eventfd(7, 0), pipefd[2];
	uint64_t add = 5, count = 0;
	char data[16] = {};
	if (control < 0 || event < 0 || pipe(pipefd)) { perror("open"); return 1; }
	if (write(event, &add, sizeof(add)) != sizeof(add) ||
	    ioctl(control, G_EVENTFD, event)) { perror("eventfd export/import"); return 2; }
	if (read(event, &count, sizeof(count)) != sizeof(count) || count != 12)
		return 3;
	if (write(pipefd[1], "buffered-data", 13) != 13 ||
	    ioctl(control, G_PIPE, pipefd[0])) { perror("pipe export/import"); return 4; }
	if (read(pipefd[0], data, 13) != 13 || memcmp(data, "buffered-data", 13))
		return 5;
	printf("G_ORACLE_OK eventfd_count=%llu pipe_bytes=13\n",
	       (unsigned long long)count);
	return 0;
}
