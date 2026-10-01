// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_fops_route.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

#ifndef KCMP_FILE
#define KCMP_FILE 0
#endif
enum { RECORD_SIZE = 9, TOTAL = 30000 };
#define EXPECTED_CRC32 UINT32_C(0xf8225997)

static uint32_t crc_byte(uint32_t crc, unsigned char byte)
{
	crc ^= byte;
	for (int i = 0; i < 8; ++i)
		crc = (crc >> 1) ^ (0xedb88320U & -(crc & 1U));
	return crc;
}

static int identity(pid_t child, int parent_write, int parent_read,
		    ino_t inode, const char *stage)
{
	char path[64];
	struct stat st;
	for (int fd = 3; fd <= 7; fd += 4) {
		snprintf(path, sizeof(path), "/proc/%ld/fd/%d", (long)child, fd);
		if (stat(path, &st) || st.st_ino != inode) {
			fprintf(stderr, "identity failure stage=%s fd=%d inode errno=%d\n",
				stage, fd, errno);
			return -1;
		}
	}
	errno = 0;
	long write_same = syscall(SYS_kcmp, getpid(), child, KCMP_FILE,
		(unsigned long)parent_write, 3UL);
	long read_same = syscall(SYS_kcmp, getpid(), child, KCMP_FILE,
		(unsigned long)parent_read, 7UL);
	if (write_same || read_same) {
		fprintf(stderr, "identity failure stage=%s write_kcmp=%ld "
			"read_kcmp=%ld errno=%d\n", stage, write_same,
			read_same, errno);
		return -1;
	}
	printf("IDENTITY stage=%s pid=%ld write_fd=3 read_fd=7 "
	       "ofd=kcmp_equal inode=%lu\n",
		stage, (long)child, (unsigned long)inode);
	fflush(stdout);
	return 0;
}

static int cutover(const char *driver, const char *stage, pid_t child,
		   int parent_read, int parent_write, ino_t inode)
{
	if (!driver) return 0;
	char pid_text[32], inode_text[32], read_text[32], write_text[32];
	snprintf(pid_text, sizeof(pid_text), "%ld", (long)child);
	snprintf(inode_text, sizeof(inode_text), "%lu", (unsigned long)inode);
	snprintf(read_text, sizeof(read_text), "%d", parent_read);
	snprintf(write_text, sizeof(write_text), "%d", parent_write);
	pid_t worker = fork();
	if (worker < 0) return -1;
	if (!worker) {
		execl(driver, driver, stage, pid_text, "3", "7", read_text,
		      write_text, inode_text, (char *)NULL);
		perror("exec cutover driver");
		_exit(127);
	}
	int status = -1;
	if (waitpid(worker, &status, 0) != worker || !WIFEXITED(status) ||
	    WEXITSTATUS(status)) {
		fprintf(stderr, "cutover failed stage=%s status=%d\n", stage, status);
		return -1;
	}
	return 0;
}

static int read_record(int fd, char *record)
{
	size_t done = 0;
	while (done < RECORD_SIZE) {
		ssize_t got = read(fd, record + done, RECORD_SIZE - done);
		if (got <= 0) {
			fprintf(stderr, "stream read got=%ld errno=%d\n", (long)got, errno);
			return -1;
		}
		done += got;
	}
	return 0;
}

int main(int argc, char **argv)
{
	const char *driver = NULL;
	int routed_linux = 0, route_control = -1;
	if (argc == 2 && !strcmp(argv[1], "--baseline")) {
		/* Fixture only: no cutover, no E3 claim. */
	} else if (argc == 2 && !strcmp(argv[1], "--routed-linux")) {
		routed_linux = 1;
	} else if (argc == 3 && !strcmp(argv[1], "--driver")) {
		driver = argv[2];
	} else {
		fprintf(stderr, "usage: %s --baseline | --routed-linux | --driver PATH\n", argv[0]);
		return 2;
	}
	int data[2], command[2];
	if (pipe(data) || pipe(command)) { perror("pipe"); return 1; }
	struct stat st;
	if (fstat(data[1], &st)) { perror("fstat"); return 1; }
	if (routed_linux) {
		struct ebpfos_fops_route_request request = {
			.handle = 0xe3000001U, .role = 0xe3000002U,
		};

		route_control = open("/dev/ebpfos-route", O_RDWR | O_CLOEXEC);
		if (route_control < 0) { perror("open route device"); return 1; }
		request.fd = data[0];
		if (ioctl(route_control, EBPFOS_FOPS_ROUTE_IOC_ATTACH,
			  &request)) { perror("attach read route"); return 1; }
		request.fd = data[1];
		if (ioctl(route_control, EBPFOS_FOPS_ROUTE_IOC_ATTACH,
			  &request)) { perror("attach write route"); return 1; }
	}
	pid_t child = fork();
	if (child < 0) { perror("fork"); return 1; }
	if (!child) {
		close(command[1]);
		if (dup2(data[0], 7) < 0) _exit(127);
		if (dup2(data[1], 3) < 0 || dup2(command[0], 4) < 0) _exit(127);
		if (data[1] != 3 && data[1] != 4) close(data[1]);
		if (command[0] != 3 && command[0] != 4) close(command[0]);
		execl("/bin/busybox", "busybox", "sh", "-c",
			"read total <&4; i=0; while [ \"$i\" -lt \"$total\" ]; do "
			"printf '%08x\\n' \"$i\" >&3; i=$((i+1)); done",
			(char *)NULL);
		_exit(127);
	}
	close(command[0]);
	char request[32];
	int size = snprintf(request, sizeof(request), "%d\n", TOTAL);
	if (write(command[1], request, size) != size) { perror("start stream"); return 1; }
	close(command[1]);
	const char *stages[] = {"linux-to-v1", "v1-to-v2", "v2-to-v3-fault"};
	uint32_t actual_crc = ~0U;
	unsigned count = 0;
	int failed = 0;
	for (unsigned n = 0; n < TOTAL; ++n) {
		char record[RECORD_SIZE + 1], expected[RECORD_SIZE + 1];
		if (read_record(data[0], record)) { failed = 1; break; }
		snprintf(expected, sizeof(expected), "%08x\n", n);
		if (memcmp(record, expected, RECORD_SIZE)) {
			fprintf(stderr, "stream mismatch at record %u\n", n);
			failed = 1; break;
		}
		for (int i = 0; i < RECORD_SIZE; ++i) {
			actual_crc = crc_byte(actual_crc, record[i]);
		}
		count = n + 1;
		for (unsigned i = 0; i < 3; ++i) {
			if (count != (i + 1) * (TOTAL / 4)) continue;
			if (identity(child, data[1], data[0], st.st_ino, stages[i]) ||
			    cutover(driver, stages[i], child, data[0], data[1],
				    st.st_ino) ||
			    identity(child, data[1], data[0], st.st_ino, stages[i])) {
				failed = 1; break;
			}
			printf("STAGE stage=%s count=%u mode=%s\n", stages[i], count,
				driver ? "driver" : routed_linux ? "routed-linux" : "baseline");
			fflush(stdout);
		}
		if (failed) break;
	}
	if (failed) kill(child, SIGKILL);
	/* Keep the parent's references open for route statistics and detach. */
	int status;
	if (waitpid(child, &status, 0) != child || !WIFEXITED(status) ||
	    WEXITSTATUS(status)) failed = 1;
	if (count != TOTAL || ~actual_crc != EXPECTED_CRC32) failed = 1;
	if (routed_linux) {
		struct ebpfos_fops_route_request request = {};
		request.fd = data[0];
		if (ioctl(route_control, EBPFOS_FOPS_ROUTE_IOC_STATS,
			  &request) || request.linux_entries < TOTAL)
			failed = 1;
		printf("LINUX_ROUTE read_entries=%lu\n",
		       (unsigned long)request.linux_entries);
		if (ioctl(route_control, EBPFOS_FOPS_ROUTE_IOC_DETACH,
			  &request)) failed = 1;
		request.fd = data[1];
		if (ioctl(route_control, EBPFOS_FOPS_ROUTE_IOC_STATS,
			  &request) || request.linux_entries < TOTAL)
			failed = 1;
		printf("LINUX_ROUTE write_entries=%lu\n",
		       (unsigned long)request.linux_entries);
		if (ioctl(route_control, EBPFOS_FOPS_ROUTE_IOC_DETACH,
			  &request)) failed = 1;
		close(route_control);
	}
	close(data[1]); close(data[0]);
	printf("STREAM mode=%s records=%u crc32=%08x expected=%08x result=%s\n",
		driver ? "driver" : routed_linux ? "routed-linux" : "baseline",
		count, ~actual_crc,
		EXPECTED_CRC32, failed ? "FAIL" : "PASS");
	return failed ? 1 : 0;
}
