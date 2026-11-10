/* SPDX-License-Identifier: GPL-2.0-only
 *
 * The two remaining composition observations, as a guest experiment
 * controller (not a replacement component wrapper):
 *
 *   pass   an open file descriptor crosses process boundaries while one
 *          process's kernel implementation is being published and rolled back
 *          beneath it. The descriptor is sent with SCM_RIGHTS over a unix
 *          socket, so the receiving process reaches the same struct file and
 *          inode objects, not a copy.
 *
 *   block  a reader has a read(2) outstanding on a pipe when the publisher
 *          switches the composition; the writer completes it during the
 *          switched window and the call returns, so a blocked operation is
 *          outstanding across a switch and its wakeup runs afterwards.
 *
 * usage: compose-state pass PATH | compose-state block
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/types.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static unsigned long long now_ns(void)
{
	struct timespec t;

	clock_gettime(CLOCK_MONOTONIC, &t);
	return (unsigned long long)t.tv_sec * 1000000000ull + t.tv_nsec;
}

static void step(const char *name)
{
	printf("step %s %llu\n", name, now_ns());
	fflush(stdout);
}

static int pass(const char *path)
{
	int pair[2], status;
	pid_t child;
	char byte;
	ssize_t got;

	if (socketpair(AF_UNIX, SOCK_DGRAM, 0, pair)) {
		perror("socketpair");
		return 1;
	}
	child = fork();
	if (child < 0) {
		perror("fork");
		return 1;
	}
	if (!child) {
		char buffer[8] = {0};
		struct msghdr message = {0};
		struct iovec vector = {.iov_base = buffer, .iov_len = 1};
		char control[CMSG_SPACE(sizeof(int))] = {0};
		struct cmsghdr *header;
		int received = -1;

		close(pair[0]);
		message.msg_iov = &vector;
		message.msg_iovlen = 1;
		message.msg_control = control;
		message.msg_controllen = sizeof(control);
		if (recvmsg(pair[1], &message, 0) < 0) {
			perror("recvmsg");
			_exit(2);
		}
		header = CMSG_FIRSTHDR(&message);
		if (!header) {
			fprintf(stderr, "no control message\n");
			_exit(3);
		}
		memcpy(&received, CMSG_DATA(header), sizeof(received));
		step("received-descriptor");
		got = read(received, &byte, 1);
		printf("pass child read %zd byte %d\n", got, got == 1 ? byte : -1);
		fflush(stdout);
		sleep(3);
		close(received);
		_exit(got == 1 ? 0 : 4);
	}
	close(pair[1]);
	{
		int fd = open(path, O_RDONLY);
		struct msghdr message = {0};
		struct iovec vector = {.iov_base = (void *)"x", .iov_len = 1};
		char control[CMSG_SPACE(sizeof(int))] = {0};
		struct cmsghdr *header;

		if (fd < 0) {
			perror("open");
			return 1;
		}
		step("descriptor-open");
		got = read(fd, &byte, 1);
		printf("pass parent before %zd byte %d\n", got, got == 1 ? byte : -1);
		fflush(stdout);
		message.msg_iov = &vector;
		message.msg_iovlen = 1;
		message.msg_control = control;
		message.msg_controllen = sizeof(control);
		header = CMSG_FIRSTHDR(&message);
		header->cmsg_level = SOL_SOCKET;
		header->cmsg_type = SCM_RIGHTS;
		header->cmsg_len = CMSG_LEN(sizeof(fd));
		memcpy(CMSG_DATA(header), &fd, sizeof(fd));
		if (sendmsg(pair[0], &message, 0) < 0) {
			perror("sendmsg");
			return 1;
		}
		step("descriptor-sent");
		got = read(fd, &byte, 1);
		printf("pass parent after %zd byte %d\n", got, got == 1 ? byte : -1);
		fflush(stdout);
		waitpid(child, &status, 0);
		printf("pass receiver status %d\n",
		       WIFEXITED(status) ? WEXITSTATUS(status) : -1);
		close(fd);
	}
	return 0;
}

static int block(void)
{
	int fds[2], status;
	pid_t writer;
	char byte = 'b';
	ssize_t got;
	unsigned long long start;

	if (pipe(fds)) {
		perror("pipe");
		return 1;
	}
	writer = fork();
	if (writer < 0) {
		perror("fork");
		return 1;
	}
	if (!writer) {
		close(fds[0]);
		sleep(2);
		step("writer-ready");
		if (write(fds[1], &byte, 1) != 1) {
			perror("write");
			_exit(2);
		}
		step("writer-wrote");
		_exit(0);
	}
	close(fds[1]);
	step("reader-entering");
	start = now_ns();
	got = read(fds[0], &byte, 1);
	printf("block read %zd byte %d waited_ns %llu\n", got,
	       got == 1 ? byte : -1, now_ns() - start);
	fflush(stdout);
	waitpid(writer, &status, 0);
	close(fds[0]);
	return got == 1 ? 0 : 3;
}

int main(int argc, char **argv)
{
	if (argc == 3 && !strcmp(argv[1], "pass"))
		return pass(argv[2]);
	if (argc == 2 && !strcmp(argv[1], "block"))
		return block();
	return 2;
}
