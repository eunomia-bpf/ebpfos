// SPDX-License-Identifier: MIT
/* KVM fixture: each native entry probe must observe its own real operation. */
#include "dl-count.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/mount.h>
#include <unistd.h>

int main(void)
{
	struct e3_dl_probe *probe = e3_dl_open("/opt/e3/dl-count.bpf.o");
	struct e3_dl_counts count = {};
	int pipefd[2] = {-1, -1}, regular = -1, tty = -1;
	char byte;
	int failed = 0;

	if (!probe || (mkdir("/mnt", 0700) && errno != EEXIST) ||
	    mount("tmpfs", "/mnt", "tmpfs", 0, "size=1m") ||
	    pipe(pipefd)) {
		perror("D_L setup");
		return 1;
	}
	regular = open("/mnt/hello", O_CREAT | O_RDWR, 0600);
	tty = open("/dev/console", O_WRONLY);
	if (regular < 0 || tty < 0 || e3_dl_arm(probe, 7)) {
		perror("D_L arm");
		return 1;
	}
	if (write(pipefd[1], "P", 1) != 1 || read(pipefd[0], &byte, 1) != 1 ||
	    write(regular, "F", 1) != 1 || lseek(regular, 0, SEEK_SET) != 0 ||
	    read(regular, &byte, 1) != 1 || write(tty, "\n", 1) != 1)
		failed = 1;
	close(pipefd[0]); close(pipefd[1]);
	close(regular); close(tty);
	if (e3_dl_arm(probe, 0) || e3_dl_snapshot(probe, &count))
		failed = 1;
	printf("D_L_FIXTURE pipe_read=%llu pipe_write=%llu pipe_release=%llu "
	       "tmpfs_read=%llu tmpfs_write=%llu tty_write=%llu "
	       "tty_release=%llu result=%s\n",
	       (unsigned long long)count.pipe_read,
	       (unsigned long long)count.pipe_write,
	       (unsigned long long)count.pipe_release,
	       (unsigned long long)count.tmpfs_read,
	       (unsigned long long)count.tmpfs_write,
	       (unsigned long long)count.tty_write,
	       (unsigned long long)count.tty_release,
	       !failed && count.pipe_read && count.pipe_write &&
	       count.pipe_release >= 2 && count.tmpfs_read &&
	       count.tmpfs_write && count.tty_write && count.tty_release ?
	       "PASS" : "FAIL");
	e3_dl_close(probe);
	return failed || !count.pipe_read || !count.pipe_write ||
	       count.pipe_release < 2 || !count.tmpfs_read ||
	       !count.tmpfs_write || !count.tty_write || !count.tty_release;
}
