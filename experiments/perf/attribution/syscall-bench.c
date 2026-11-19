/* One syscall loop per invocation, for the per-call cost on each image.
 *
 * Each mode runs `n` iterations of the same syscall and prints the wall time
 * in nanoseconds and the iteration count, so the driver reads one number per
 * run and puts the two images side by side:
 *
 *   exec      fork+execve of a tiny static program (the loop body is a child)
 *   mmap      mmap 1 MiB anonymous, touch every page, munmap
 *   read      read 64 KiB from a page-cache-resident file into a buffer
 *   write     write 64 KiB to /dev/null through a 64 KiB buffer
 *   pipe      write 4 KiB then read it back on one pipe
 *   socket    a UNIX stream socketpair round trip of 1 KiB
 *   getpid    one getpid, the cheapest syscall, as a floor
 *
 * Static build, no libc allocation on the loop path beyond the buffers set up
 * once, so the number is the syscall path rather than the allocator.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define PAGE 4096
#define EXEC_PATH "/bench-body"

static long now_ns(void) {
	struct timespec ts;
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return ts.tv_sec * 1000000000L + ts.tv_nsec;
}

static void fail(const char *what) {
	fprintf(stderr, "%s: %s\n", what, strerror(errno));
	exit(1);
}

/* The child of an exec iteration: exit immediately, so the parent measures
 * the whole fork+execve+wait path and not the program's own work. */
static void exec_once(void) {
	pid_t child = fork();
	if (child < 0) fail("fork");
	if (child == 0) {
		char *const argv[] = {(char *)EXEC_PATH, NULL};
		char *const envp[] = {NULL};
		execve(EXEC_PATH, argv, envp);
		_exit(127);
	}
	int status = 0;
	if (waitpid(child, &status, 0) < 0) fail("waitpid");
}

/* Diagnostic only: hold an explicitly touched anonymous mapping across fork.
 * Existing benchmark modes and their setup remain unchanged. */
static void fork_once(void) {
	pid_t child = fork();
	if (child < 0) fail("profile fork");
	if (!child) _exit(0);
	int status;
	if (waitpid(child, &status, 0) != child || !WIFEXITED(status) || WEXITSTATUS(status))
		fail("profile waitpid");
}

int main(int argc, char **argv) {
	if (argc != 3) {
		fprintf(stderr, "usage: syscall-bench MODE ITERATIONS\n");
		return 2;
	}
	const char *mode = argv[1];
	long n = strtol(argv[2], NULL, 10);
	if (n <= 0) return 2;
	int profile_fork = !strcmp(mode, "fork-map");
	size_t map_bytes = 0;
	char *mapped = NULL;
	if (profile_fork) {
		const char *pages = getenv("PROFILE_FORK_PAGES");
		char *end = NULL;
		unsigned long value = pages ? strtoul(pages, &end, 10) : 0;
		if ((pages && (!*pages || *end || *pages == '-')) || value > SIZE_MAX / PAGE)
			return 2;
		map_bytes = value * PAGE;
		int advice_error = 0;
		if (map_bytes) {
			mapped = mmap(NULL, map_bytes, PROT_READ | PROT_WRITE,
					MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
			if (mapped == MAP_FAILED) fail("profile mapping");
			if (madvise(mapped, map_bytes, MADV_NOHUGEPAGE)) advice_error = errno;
			for (size_t at = 0; at < map_bytes; at += PAGE) mapped[at] = 1;
		}
		fprintf(stderr, "PROFILE_FORK_MAPPING pages=%lu bytes=%zu touched=1 nohuge_advice_errno=%d\n", value, map_bytes, advice_error);
		/* Small kernels can omit THP and reject its advice. Preserve observed
		 * page geometry instead of claiming advice succeeded or changing a config. */
		if (map_bytes) {
			FILE *smaps = fopen("/proc/self/smaps", "r");
			if (smaps) {
				char line[512]; int selected = 0;
				while (fgets(line, sizeof(line), smaps)) {
					unsigned long begin, end;
					if (sscanf(line, "%lx-%lx", &begin, &end) == 2)
						selected = begin <= (uintptr_t)mapped && (uintptr_t)mapped < end;
					if (selected && (!strncmp(line,"KernelPageSize:",15) ||
						!strncmp(line,"MMUPageSize:",12) || !strncmp(line,"AnonHugePages:",14)))
						fprintf(stderr,"PROFILE_FORK_SMAPS %s",line);
				}
				fclose(smaps);
			} else fprintf(stderr,"PROFILE_FORK_SMAPS unavailable errno=%d\n",errno);
		}
	}

	char *file = getenv("BENCH_FILE");
	char *buffer = malloc(64 * 1024);
	if (!buffer) fail("malloc");
	memset(buffer, 'x', 64 * 1024);

	int fd = -1, pair[2] = {-1, -1};
	if (!strcmp(mode, "read")) {
		fd = open(file ? file : "/data/payload", O_RDONLY);
		if (fd < 0) fail("open");
	} else if (!strcmp(mode, "write")) {
		fd = open("/dev/null", O_WRONLY);
		if (fd < 0) fail("open");
	} else if (!strcmp(mode, "pipe")) {
		if (pipe(pair)) fail("pipe");
	} else if (!strcmp(mode, "socket")) {
		if (socketpair(AF_UNIX, SOCK_STREAM, 0, pair)) fail("socketpair");
	} else if (strcmp(mode, "mmap") && strcmp(mode, "exec") && strcmp(mode, "getpid") && !profile_fork) {
		fprintf(stderr, "unknown mode %s\n", mode);
		return 2;
	}

	long start = now_ns();
	for (long i = 0; i < n; ++i) {
		if (profile_fork) {
			fork_once();
		} else if (!strcmp(mode, "getpid")) {
			if (getpid() <= 0) fail("getpid");
		} else if (!strcmp(mode, "exec")) {
			exec_once();
		} else if (!strcmp(mode, "mmap")) {
			char *area = mmap(NULL, 1 << 20, PROT_READ | PROT_WRITE,
					  MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
			if (area == MAP_FAILED) fail("mmap");
			for (int page = 0; page < (1 << 20) / PAGE; ++page) area[page * PAGE] = 1;
			if (munmap(area, 1 << 20)) fail("munmap");
		} else if (!strcmp(mode, "read")) {
			if (pread(fd, buffer, 64 * 1024, 0) < 0) fail("pread");
		} else if (!strcmp(mode, "write")) {
			if (write(fd, buffer, 64 * 1024) != 64 * 1024) fail("write");
		} else if (!strcmp(mode, "pipe")) {
			if (write(pair[1], buffer, PAGE) != PAGE) fail("pipe write");
			if (read(pair[0], buffer, PAGE) != PAGE) fail("pipe read");
		} else if (!strcmp(mode, "socket")) {
			if (write(pair[1], buffer, 1024) != 1024) fail("socket write");
			if (read(pair[0], buffer, 1024) != 1024) fail("socket read");
		}
	}
	long elapsed = now_ns() - start;
	if (mapped && munmap(mapped, map_bytes)) fail("profile unmap");
	printf("%s,%ld,%ld\n", mode, n, elapsed);
	return 0;
}
