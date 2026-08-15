// SPDX-License-Identifier: MIT
/*
 * Deliberately eBPFOS-unaware workload.  It knows only that fd 3 is a POSIX
 * cell-like file, fd 4 supplies batches, and fd 5 acknowledges them.
 */
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>

#define CELL_FD 3
#define COMMAND_FD 4
#define ACK_FD 5

struct workload_command {
	uint32_t operations;
	uint32_t reserved;
	uint64_t delta;
};

struct workload_ack {
	uint64_t operations_done;
	uint64_t expected_value;
	int32_t error;
	uint32_t reserved;
};

static int read_full(int fd, void *buffer, size_t length)
{
	char *cursor = buffer;

	while (length) {
		ssize_t count = read(fd, cursor, length);

		if (count == 0)
			return 1;
		if (count < 0) {
			if (errno == EINTR)
				continue;
			return -1;
		}
		cursor += count;
		length -= (size_t)count;
	}
	return 0;
}

static int write_full(int fd, const void *buffer, size_t length)
{
	const char *cursor = buffer;

	while (length) {
		ssize_t count = write(fd, cursor, length);

		if (count < 0) {
			if (errno == EINTR)
				continue;
			return -1;
		}
		cursor += count;
		length -= (size_t)count;
	}
	return 0;
}

int main(void)
{
	struct stat before, after;
	struct workload_command command;
	struct workload_ack ack = { 0 };
	const pid_t pid = getpid();
	uint64_t expected = 0;
	uint64_t total = 0;
	int failed = 0;

	if (fstat(CELL_FD, &before)) {
		perror("workload fstat(begin)");
		return 1;
	}

	for (;;) {
		int read_result = read_full(COMMAND_FD, &command, sizeof(command));

		if (read_result != 0) {
			if (read_result < 0)
				perror("workload command");
			return 1;
		}
		if (!command.operations)
			break;

		for (uint32_t i = 0; i < command.operations; i++) {
			uint64_t observed = 0;

			if (write_full(CELL_FD, &command.delta,
				       sizeof(command.delta)) ||
			    read_full(CELL_FD, &observed, sizeof(observed))) {
				ack.error = errno ? errno : EIO;
				failed = 1;
				break;
			}
			expected += command.delta;
			total++;
			if (observed != expected) {
				ack.error = EILSEQ;
				failed = 1;
				break;
			}
		}

		ack.operations_done = total;
		ack.expected_value = expected;
		if (write_full(ACK_FD, &ack, sizeof(ack))) {
			perror("workload ack");
			return 1;
		}
		if (failed)
			return 1;
	}

	if (fstat(CELL_FD, &after)) {
		perror("workload fstat(end)");
		return 1;
	}
	if (before.st_dev != after.st_dev || before.st_ino != after.st_ino ||
	    getpid() != pid) {
		fprintf(stderr, "workload identity changed\n");
		return 1;
	}

	ack.operations_done = total;
	ack.expected_value = expected;
	if (write_full(ACK_FD, &ack, sizeof(ack))) {
		perror("workload final ack");
		return 1;
	}
	printf("EBPFOS_WORKLOAD_IDENTITY pid=%ld fd=%d dev=%llu ino=%llu "
	       "operations=%llu value=%llu\n",
	       (long)pid, CELL_FD, (unsigned long long)before.st_dev,
	       (unsigned long long)before.st_ino, (unsigned long long)total,
	       (unsigned long long)expected);
	puts("EBPFOS_POSIX_WORKLOAD_PASS");
	return 0;
}
