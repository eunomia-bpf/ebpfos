#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/types.h>
#include <unistd.h>

static int marker;
static char data[4096];

static void mark(const char *state, const char *operation)
{
	char text[96];
	int n = snprintf(text, sizeof(text), "E2OP %s %s\n", state, operation);
	if (write(marker, text, n) != n)
		perror("trace_marker");
}

static int result(const char *name, ssize_t actual, ssize_t expected)
{
	printf("E2_RESULT %s got=%zd expected=%zd errno=%d\n",
	       name, actual, expected, errno);
	fflush(stdout);
	return actual == expected ? 0 : 1;
}

int main(void)
{
	int p[2], q[2], file, output, failures = 0;
	marker = open("/sys/kernel/tracing/trace_marker", O_WRONLY);
	if (marker < 0 || pipe(p) || pipe(q)) return 2;
	memset(data, 0x41, sizeof(data));
	mark("BEGIN", "pipe_write");
	ssize_t count = write(p[1], data, sizeof(data));
	mark("END", "pipe_write");
	failures += result("pipe_write", count, sizeof(data));
	mark("BEGIN", "pipe_read");
	count = read(p[0], data, sizeof(data));
	mark("END", "pipe_read");
	failures += result("pipe_read", count, sizeof(data));
	file = open("/mnt/e2file", O_CREAT | O_RDWR | O_TRUNC, 0600);
	output = open("/mnt/e2out", O_CREAT | O_RDWR | O_TRUNC, 0600);
	if (file < 0 || output < 0) return 3;
	mark("BEGIN", "tmpfs_write");
	count = write(file, data, sizeof(data));
	mark("END", "tmpfs_write");
	failures += result("tmpfs_write", count, sizeof(data));
	lseek(file, 0, SEEK_SET);
	mark("BEGIN", "tmpfs_read");
	count = read(file, data, sizeof(data));
	mark("END", "tmpfs_read");
	failures += result("tmpfs_read", count, sizeof(data));
	lseek(file, 0, SEEK_SET);
	mark("BEGIN", "splice_file_pipe");
	count = splice(file, NULL, q[1], NULL, sizeof(data), 0);
	mark("END", "splice_file_pipe");
	failures += result("splice_file_pipe", count, sizeof(data));
	mark("BEGIN", "splice_pipe_file");
	count = splice(q[0], NULL, output, NULL, sizeof(data), 0);
	mark("END", "splice_pipe_file");
	failures += result("splice_pipe_file", count, sizeof(data));
	close(file); close(output);
	close(p[0]); close(p[1]); close(q[0]); close(q[1]);
	close(marker);
	return failures ? 1 : 0;
}
