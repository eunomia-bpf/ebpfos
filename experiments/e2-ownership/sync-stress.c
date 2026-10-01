#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/epoll.h>
#include <sys/eventfd.h>
#include <sys/socket.h>
#include <unistd.h>

enum { REPEATS = 24, BYTES = 64 };
static int trace_fd;

static void marker(const char *text)
{
	char line[96];
	int n = snprintf(line, sizeof(line), "E2STRESS %s\n", text);
	if (write(trace_fd, line, n) != n) abort();
}

static void *pipe_writer(void *arg)
{
	int fd = *(int *)arg;
	char buf[BYTES] = {1};
	for (int i = 0; i < REPEATS; i++) {
		size_t done = 0;
		while (done < sizeof(buf)) {
			ssize_t n = write(fd, buf + done, sizeof(buf) - done);
			if (n <= 0) return (void *)1;
			done += n;
		}
	}
	return NULL;
}

static void *pipe_reader(void *arg)
{
	int fd = *(int *)arg;
	char buf[BYTES];
	for (int i = 0; i < REPEATS; i++) {
		size_t done = 0;
		while (done < sizeof(buf)) {
			ssize_t n = read(fd, buf + done, sizeof(buf) - done);
			if (n <= 0) return (void *)1;
			done += n;
		}
	}
	return NULL;
}

static int group(const char *name, void *(*writer)(void *), void *(*reader)(void *),
		 int *write_fd, int *read_fd)
{
	pthread_t threads[4];
	void *result;
	char event[64];
	snprintf(event, sizeof(event), "BEGIN %s", name);
	marker(event);
	for (int i = 0; i < 2; i++)
		if (pthread_create(&threads[i], NULL, writer, write_fd)) return 1;
	for (int i = 2; i < 4; i++)
		if (pthread_create(&threads[i], NULL, reader, read_fd)) return 1;
	int failed = 0;
	for (int i = 0; i < 4; i++) {
		if (pthread_join(threads[i], &result)) return 1;
		failed |= result != NULL;
	}
	snprintf(event, sizeof(event), "END %s", name);
	marker(event);
	printf("E2_STRESS_RESULT %s ops=%d status=%d\n", name, 4 * REPEATS, failed);
	fflush(stdout);
	return failed;
}

struct splice_args { int source, sink; };
static void *splice_writer(void *arg)
{
	struct splice_args *a = arg;
	for (int i = 0; i < 2 * REPEATS; i++)
		if (splice(a->source, NULL, a->sink, NULL, BYTES, 0) != BYTES) return (void *)1;
	return NULL;
}
static void *splice_reader(void *arg) { return splice_writer(arg); }

struct epoll_args { int event, epoll; };
static void *epoll_writer(void *arg)
{
	struct epoll_args *a = arg;
	uint64_t one = 1;
	for (int i = 0; i < 2 * REPEATS; i++)
		if (write(a->event, &one, sizeof(one)) != sizeof(one)) return (void *)1;
	return NULL;
}
static void *epoll_reader(void *arg)
{
	struct epoll_args *a = arg;
	struct epoll_event event;
	uint64_t one;
	for (int i = 0; i < 2 * REPEATS; i++) {
		if (epoll_wait(a->epoll, &event, 1, 1000) != 1) return (void *)1;
		if (read(a->event, &one, sizeof(one)) != sizeof(one)) return (void *)1;
	}
	return NULL;
}

int main(void)
{
	int pipefd[2], splice_pipe[2], sockets[2];
	trace_fd = open("/sys/kernel/tracing/trace_marker", O_WRONLY);
	if (trace_fd < 0 || pipe(pipefd) || pipe(splice_pipe) ||
	    socketpair(AF_UNIX, SOCK_STREAM, 0, sockets)) return 2;
	if (group("pipe", pipe_writer, pipe_reader, &pipefd[1], &pipefd[0])) return 3;
	int source = open("/mnt/e2-stress-source", O_CREAT | O_RDWR | O_TRUNC, 0600);
	int sink = open("/mnt/e2-stress-sink", O_CREAT | O_RDWR | O_TRUNC, 0600);
	if (source < 0 || sink < 0) return 4;
	char block[2 * REPEATS * BYTES] = {1};
	if (write(source, block, sizeof(block)) != sizeof(block) || lseek(source, 0, SEEK_SET))
		return 5;
	struct splice_args producer = {source, splice_pipe[1]};
	struct splice_args consumer = {splice_pipe[0], sink};
	pthread_t a, b;
	marker("BEGIN splice");
	if (pthread_create(&a, NULL, splice_writer, &producer) ||
	    pthread_create(&b, NULL, splice_reader, &consumer)) return 6;
	void *ra, *rb;
	if (pthread_join(a, &ra) || pthread_join(b, &rb) || ra || rb) return 7;
	marker("END splice");
	printf("E2_STRESS_RESULT splice ops=%d status=0\n", 4 * REPEATS);
	int efd = eventfd(0, EFD_SEMAPHORE | EFD_CLOEXEC);
	int epfd = epoll_create1(EPOLL_CLOEXEC);
	if (efd < 0 || epfd < 0) return 8;
	struct epoll_event event = {.events = EPOLLIN, .data.fd = efd};
	if (epoll_ctl(epfd, EPOLL_CTL_ADD, efd, &event)) return 9;
	struct epoll_args e = {efd, epfd};
	marker("BEGIN epoll");
	if (pthread_create(&a, NULL, epoll_writer, &e) ||
	    pthread_create(&b, NULL, epoll_reader, &e)) return 10;
	if (pthread_join(a, &ra) || pthread_join(b, &rb) || ra || rb) return 11;
	marker("END epoll");
	printf("E2_STRESS_RESULT epoll ops=%d status=0\n", 4 * REPEATS);
	if (group("unix", pipe_writer, pipe_reader, &sockets[0], &sockets[1])) return 12;
	fflush(stdout);
	return 0;
}
