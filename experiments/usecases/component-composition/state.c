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
 *   split  the two processes are in *different* cgroups while one kernel
 *          implementation is published into each. The descriptor crosses
 *          from the first to the second, and both read the same inode. Which
 *          body each read runs is then a fact about the switch, not an
 *          attribution: the cgroup rule selects per task, so a shared object
 *          follows the caller's composition rather than its own.
 *
 *   reclaim  after the loader has closed every descriptor it held, look each
 *            published program id up through the bpf syscall. A released
 *            program disappears once its final grace period passes; a live
 *            reference keeps it findable. This is the reclamation
 *            observation, and it is a separate process so nothing it holds
 *            keeps the program alive.
 *
 *   defer  queue kernel work (an AIO write) in one process, then let the
 *          publisher switch the composition and wait for the work to finish.
 *          What the deferred work observes is a fact recorded by the kernel's
 *          own completion path, not an attribution from timestamps.
 *
 *   defer  queue kernel work (an AIO write, and a POSIX timer) in one
 *          process, then let the publisher switch the composition and wait
 *          for the work to finish. What the deferred work observes is a fact
 *          recorded by the kernel's own completion path, not an attribution
 *          from timestamps. A timer is the second kind: the kernel's timer
 *          wheel fires it, not this process's syscall path.
 *
 *   pause  run a loop of getpid(2) as an application would, recording each
 *          call's latency, and report the longest gap. The publisher switches
 *          the composition while the loop runs, so the maximum is an
 *          application-side measure of the switch pause: the loop's own view
 *          of the moment the kernel changed, not the loader's control time.
 *
 * usage: compose-state pass PATH | compose-state block |
 *        compose-state split PATH GROUP | compose-state reclaim DELAY ID... |
 *        compose-state defer PATH SECONDS | compose-state pause SECONDS |
 *        compose-state switch NAME
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/aio_abi.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <linux/bpf.h>
#include <signal.h>
#include <sys/socket.h>
#include <sys/syscall.h>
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
	/* Entry and exit on the guest's own monotonic clock: a read outstanding
	 * across the publication is then an interval in the record, and the
	 * body that served it is the witness's answer for that interval. */
	printf("block read %zd byte %d waited_ns %llu entered_ns %llu returned_ns %llu\n",
	       got, got == 1 ? byte : -1, now_ns() - start, start, now_ns());
	fflush(stdout);
	waitpid(writer, &status, 0);
	close(fds[0]);
	return got == 1 ? 0 : 3;
}

/* Both processes hold one inode; each is in its own cgroup, so each read is
 * selected by that cgroup's published version. */
static int split(const char *path, const char *group)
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
		int received = -1, procs;
		char pid[32];

		close(pair[0]);
		/* Join the other cgroup before receiving, so this task's own
		 * composition selects the body its read runs. */
		procs = open(group, O_WRONLY);
		if (procs >= 0) {
			int n = snprintf(pid, sizeof(pid), "%d", (int)getpid());

			if (write(procs, pid, (size_t)n) != n)
				perror("cgroup.procs");
			close(procs);
		} else {
			perror(group);
		}
		step("child-joined");
		message.msg_iov = &vector;
		message.msg_iovlen = 1;
		message.msg_control = control;
		message.msg_controllen = sizeof(control);
		if (recvmsg(pair[1], &message, 0) < 0) {
			perror("recvmsg");
			_exit(2);
		}
		header = CMSG_FIRSTHDR(&message);
		if (!header)
			_exit(3);
		memcpy(&received, CMSG_DATA(header), sizeof(received));
		step("child-received");
		got = read(received, &byte, 1);
		printf("split child read %zd byte %d\n", got, got == 1 ? byte : -1);
		fflush(stdout);
		sleep(2);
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
		step("parent-open");
		got = read(fd, &byte, 1);
		printf("split parent read %zd byte %d\n", got, got == 1 ? byte : -1);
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
		step("parent-sent");
		/* Keep the object live and read again from this side. */
		got = read(fd, &byte, 1);
		printf("split parent re-read %zd byte %d\n", got, got == 1 ? byte : -1);
		fflush(stdout);
		waitpid(child, &status, 0);
		printf("split receiver status %d\n",
		       WIFEXITED(status) ? WEXITSTATUS(status) : -1);
		close(fd);
	}
	return 0;
}

/* A program id lookup through the bpf syscall, the same query the loader uses. */
static int program_fd(unsigned id)
{
	union bpf_attr attr = {0};

	attr.prog_id = id;
	return (int)syscall(__NR_bpf, BPF_PROG_GET_FD_BY_ID, &attr, sizeof(attr));
}

/* A retired program's JIT image and its auxiliary allocations live in
 * vmalloc areas, and /proc/vmallocinfo lists every live one with its size
 * and caller. Counting only the areas a BPF or module allocation names makes
 * the figure the memory the retirement actually returned, rather than the
 * machine's whole vmalloc total, which other work moves at the same time. */
static int bpf_area(const char *line)
{
	return strstr(line, "bpf_jit") || strstr(line, "_module_alloc") ||
	       strstr(line, "bpf_prog") || strstr(line, "bpf_jit_binary");
}

static unsigned long long bpf_vmalloc_bytes(void)
{
	char line[512];
	unsigned long long total = 0;
	FILE *file = fopen("/proc/vmallocinfo", "r");

	if (!file)
		return 0;
	while (fgets(line, sizeof(line), file)) {
		/* Each line begins "0xSTART-0xEND SIZE caller+0xoff/0xlen ...". */
		char *dash = strchr(line, '-');
		unsigned long long size = 0;

		if (!dash || !bpf_area(line))
			continue;
		if (sscanf(dash + 1, "%*x %llu", &size) == 1)
			total += size;
	}
	fclose(file);
	return total;
}

static int reclaim(int argc, char **argv)
{
	unsigned delay = (unsigned)strtoul(argv[2], NULL, 10);
	unsigned long long before, after;
	int i;

	step("reclaim-waiting");
	before = bpf_vmalloc_bytes();
	printf("reclaim vmalloc_before %llu\n", before);
	fflush(stdout);
	sleep(delay);
	for (i = 3; i < argc; ++i) {
		unsigned id = (unsigned)strtoul(argv[i], NULL, 10);
		int fd = program_fd(id);
		int error = fd < 0 ? errno : 0;

		if (fd >= 0)
			close(fd);
		printf("reclaim program %u present %d errno %d after %u s\n",
		       id, fd >= 0, error, delay);
		fflush(stdout);
	}
	/* A second grace period: the first one retired the program after the
	 * detach, this one lets the deferred free run so the areas are gone. */
	sleep(3);
	after = bpf_vmalloc_bytes();
	printf("reclaim vmalloc_after %llu vmalloc_returned %lld\n", after,
	       (long long)before - (long long)after);
	fflush(stdout);
	step("reclaim-done");
	return 0;
}

/* Deferred work outstanding across a switch: a write is submitted through the
 * kernel's asynchronous path, the composition is switched while the work is
 * still outstanding, and the completion is collected afterwards. The
 * completion's own result is the observation; the elapsed time is reported,
 * not interpreted. An AIO context belongs to the process that created it, so
 * one process submits and collects, sleeping the switch window between. */
static int defer(const char *path, unsigned seconds)
{
	aio_context_t context = 0;
	struct iocb cb;
	struct iocb *list[1];
	struct io_event event;
	struct timespec wait = {.tv_sec = (time_t)seconds, .tv_nsec = 0};
	struct timespec none = {0, 0};
	unsigned long long start;
	char byte = 'd';
	int fd;
	long got;

	fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0600);
	if (fd < 0) {
		perror("open");
		return 1;
	}
	if (syscall(__NR_io_setup, 2L, &context) < 0) {
		/* No AIO in this configuration: a plain write is the mechanical
		 * equivalent, and it says so rather than passing for AIO. */
		ssize_t wrote = pwrite(fd, &byte, 1, 0);

		printf("defer fallback pwrite %zd\n", wrote);
		fflush(stdout);
		close(fd);
		return wrote == 1 ? 0 : 2;
	}
	memset(&cb, 0, sizeof(cb));
	cb.aio_fildes = fd;
	cb.aio_lio_opcode = IOCB_CMD_PWRITE;
	cb.aio_buf = (unsigned long)&byte;
	cb.aio_nbytes = 1;
	cb.aio_offset = 0;
	list[0] = &cb;
	if (syscall(__NR_io_submit, context, 1L, list) < 0) {
		perror("io_submit");
		close(fd);
		return 2;
	}
	step("defer-submitted");
	/* A second kind of deferred work: a one-shot relative timer. Nothing in
	 * this process's syscall path runs at expiry — the timer wheel does — so
	 * a completion here says the timer's own context survived the switch. */
	{
		struct itimerspec fire = {.it_value = {.tv_sec = (time_t)seconds}};
		struct sigevent spec = {.sigev_notify = SIGEV_NONE};
		timer_t timer;
		int armed = timer_create(CLOCK_MONOTONIC, &spec, &timer) == 0 &&
		    timer_settime(timer, 0, &fire, NULL) == 0;
		/* The timer is armed before the loader publishes and the wheel
		 * disarms it 3 s later, so its own interval is the one that
		 * brackets the switch: armed_ns is on the guest's monotonic
		 * clock, the same one the loader stamps with. */
		unsigned long long armed_ns = armed ? now_ns() : 0;

		printf("defer timer_armed %d\n", armed);
		printf("defer timer_armed_ns %llu\n", armed_ns);
		fflush(stdout);
		if (armed) {
			struct itimerspec left;
			int fired;

			while (nanosleep(&wait, &wait) && errno == EINTR)
				;
			/* A disarmed timer has a zero it_value: the wheel ran it. */
			fired = timer_gettime(timer, &left) == 0 &&
				left.it_value.tv_sec == 0 && left.it_value.tv_nsec == 0;
			printf("defer timer_fired %d\n", fired);
			printf("defer timer_fired_ns %llu\n", now_ns());
			fflush(stdout);
			timer_delete(timer);
		} else {
			while (nanosleep(&wait, &wait) && errno == EINTR)
				;
		}
	}
	start = now_ns();
	got = syscall(__NR_io_getevents, context, 0L, 1L, &event, &none);
	/* The absolute instants ride on the same clock the loader stamps its
	 * publication with, so an item queued before the switch and completing
	 * after it is an ordering inside the record, not an inference. */
	printf("defer events %ld res %lld res2 %lld waited_ns %llu started_ns %llu completed_ns %llu\n",
	       got, got > 0 ? (long long)event.res : -1LL,
	       got > 0 ? (long long)event.res2 : -1LL, now_ns() - start,
	       start, now_ns());
	fflush(stdout);
	close(fd);
	return got > 0 ? 0 : 3;
}

/* The switch boundary, in the same clock the deferred probe stamps its
 * events with: printed around the publication so a deferred item's queue time
 * and completion time can be ordered against it. An item queued before this
 * instant and completed after it crossed the switch; a phase that merely shows
 * completion cannot say that (KOPS, 2026-11-13). */
static int switch_mark(const char *which)
{
	step(which);
	return 0;
}

/* The application's own view of the switch: a loop of the cheapest syscall
 * an application issues. Each call's latency is measured, so the longest gap
 * is the pause the switch produced as this process felt it. The distribution
 * is reported too, because one outlier on a shared host is not a pause. */
static int pause_loop(unsigned seconds)
{
	unsigned long long start = now_ns(), limit = seconds * 1000000000ull;
	unsigned long long longest = 0, total = 0, samples = 0;
	unsigned long long p99 = 0, buckets[8] = {0};
	unsigned long long *latencies;
	unsigned long long elapsed;
	size_t at = 0, cap = 1 << 20;
	unsigned long long begin, delta;

	latencies = calloc(cap, sizeof(*latencies));
	if (!latencies) {
		perror("calloc");
		return 1;
	}
	step("pause-loop-start");
	while ((elapsed = now_ns() - start) < limit) {
		begin = now_ns();
		(void)getpid();
		delta = now_ns() - begin;
		total += delta;
		++samples;
		if (delta > longest)
			longest = delta;
		if (delta < 1000)
			++buckets[0];
		else if (delta < 10000)
			++buckets[1];
		else if (delta < 100000)
			++buckets[2];
		else if (delta < 1000000)
			++buckets[3];
		else if (delta < 10000000)
			++buckets[4];
		else
			++buckets[5];
		if (at < cap)
			latencies[at++] = delta;
	}
	step("pause-loop-end");
	/* The 99th percentile without a sort of the whole array: count how many
	 * samples are at or below each candidate from the buckets' own edges.
	 * With one million samples the coarse figure is enough to say whether
	 * the maximum is an isolated outlier. */
	{
		unsigned long long edges[6] = {1000, 10000, 100000, 1000000,
					       10000000, ~0ull};
		unsigned long long cumulative = 0;
		size_t i;

		for (i = 0; i < 6; ++i) {
			cumulative += buckets[i];
			if (cumulative * 100 >= samples * 99) {
				p99 = edges[i];
				break;
			}
		}
	}
	printf("pause samples %llu mean_ns %llu max_ns %llu p99_under_ns %llu "
	       "over_100us %llu over_1ms %llu over_10ms %llu elapsed_ns %llu\n",
	       samples, samples ? total / samples : 0, longest, p99,
	       buckets[2] + buckets[3] + buckets[4] + buckets[5],
	       buckets[3] + buckets[4] + buckets[5],
	       buckets[4] + buckets[5], now_ns() - start);
	fflush(stdout);
	free(latencies);
	return 0;
}
int main(int argc, char **argv)
{
	if (argc >= 4 && !strcmp(argv[1], "reclaim"))
		return reclaim(argc, argv);
	if (argc == 4 && !strcmp(argv[1], "split"))
		return split(argv[2], argv[3]);
	if (argc == 4 && !strcmp(argv[1], "defer"))
		return defer(argv[2], (unsigned)strtoul(argv[3], NULL, 10));
	if (argc == 3 && !strcmp(argv[1], "pause"))
		return pause_loop((unsigned)strtoul(argv[2], NULL, 10));
	if (argc == 3 && !strcmp(argv[1], "pass"))
		return pass(argv[2]);
	if (argc == 2 && !strcmp(argv[1], "block"))
		return block();
	if (argc == 3 && !strcmp(argv[1], "switch"))
		return switch_mark(argv[2]);
	return 2;
}

