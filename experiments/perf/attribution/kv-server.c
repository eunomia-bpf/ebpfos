/* A key-value server and client in one process: a request/response workload.
 *
 * The server owns a small in-memory table and answers GET/PUT over a UNIX
 * stream socket; the client issues `n` requests and reads each reply. Both run
 * in one process with one thread each, so the measured work is the kernel's
 * socket, read, write and (for the file-backed variant) page-cache paths, not
 * a scheduler experiment.
 *
 *   kv-server UNIX_PATH REQUESTS [FILE_KEY]
 *
 * With FILE_KEY, every 4th request reads a key from a file through the page
 * cache, so the workload also crosses the file path that a real server's
 * persistence would. The file's contents are opaque: any 64 bytes will do,
 * including zeros.
 *
 * Static build, table allocated once, so the number is the request path.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>

#define KEYS 256
#define VALUE 64
#define MAX_REQUEST 128

struct table {
	char *value[KEYS];
	char *filevalue;
	int file_fd;
};

static long now_ns(void) {
	struct timespec ts;
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return ts.tv_sec * 1000000000L + ts.tv_nsec;
}

static void fail(const char *what) {
	fprintf(stderr, "%s: %s\n", what, strerror(errno));
	exit(1);
}

static void serve(struct table *table, int client, int requests) {
	char request[MAX_REQUEST];
	for (int n = 0; n < requests; ++n) {
		ssize_t got = read(client, request, sizeof request);
		if (got <= 0) fail("server read");
		request[got] = 0;
		int key = 0;
		if (sscanf(request, "GET %d", &key) != 1 || key < 0 || key >= KEYS) key = 0;
		const char *reply = table->value[key];
		/* A file-backed key goes through the page cache on every 4th request. */
		if (table->file_fd >= 0 && (n & 3) == 0) {
			if (pread(table->file_fd, table->filevalue, VALUE, 0) != VALUE) fail("server pread");
			reply = table->filevalue;
		}
		if (write(client, reply, VALUE) != VALUE) fail("server write");
	}
}

struct work {
	struct table *table;
	int client;
	int requests;
};

static void *server_thread(void *argument) {
	struct work *work = argument;
	serve(work->table, work->client, work->requests);
	return NULL;
}

int main(int argc, char **argv) {
	if (argc < 3) {
		fprintf(stderr, "usage: kv-server UNIX_PATH REQUESTS [FILE_KEY]\n");
		return 2;
	}
	const char *path = argv[1];
	int requests = atoi(argv[2]);

	struct table table = {.file_fd = -1};
	for (int key = 0; key < KEYS; ++key) {
		table.value[key] = malloc(VALUE);
		if (!table.value[key]) fail("malloc");
		snprintf(table.value[key], VALUE, "value-%03d-%s", key, "0123456789abcdef0123456789abcdef");
	}
	table.filevalue = malloc(VALUE);
	if (!table.filevalue) fail("malloc");
	if (argc > 3) {
		table.file_fd = open(argv[3], O_RDONLY);
		if (table.file_fd < 0) fail("open file key");
	}

	int listener = socket(AF_UNIX, SOCK_STREAM, 0);
	if (listener < 0) fail("socket");
	struct sockaddr_un address = {.sun_family = AF_UNIX};
	strncpy(address.sun_path, path, sizeof address.sun_path - 1);
	unlink(path);
	if (bind(listener, (struct sockaddr *)&address, sizeof address)) fail("bind");
	if (listen(listener, 1)) fail("listen");

	long start = now_ns();
	int client = socket(AF_UNIX, SOCK_STREAM, 0);
	if (client < 0) fail("client socket");
	if (connect(client, (struct sockaddr *)&address, sizeof address)) fail("connect");
	int server_side = accept(listener, NULL, NULL);
	if (server_side < 0) fail("accept");

	struct work work = {.table = &table, .client = server_side, .requests = requests};
	pthread_t thread;
	if (pthread_create(&thread, NULL, server_thread, &work)) fail("pthread_create");

	char request[MAX_REQUEST], reply[VALUE];
	for (int n = 0; n < requests; ++n) {
		int length = snprintf(request, sizeof request, "GET %d\n", n % KEYS);
		if (write(client, request, length) != length) fail("client write");
		ssize_t got = read(client, reply, sizeof reply);
		if (got != VALUE) fail("client read");
	}
	if (pthread_join(thread, NULL)) fail("pthread_join");
	long elapsed = now_ns() - start;
	printf("kv,%d,%ld\n", requests, elapsed);
	return 0;
}