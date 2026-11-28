// SPDX-License-Identifier: GPL-2.0
#define _GNU_SOURCE
#include <errno.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#include "../kselftest_harness.h"

#define THREADS 4
#define RECORDS 16384
#define TOTAL (THREADS * RECORDS)

struct worker {
	int fd;
	unsigned int id;
	bool reading;
	pthread_barrier_t *barrier;
	atomic_uint *seen;
	int error;
};

static void *transfer(void *arg)
{
	struct worker *w = arg;
	unsigned int i;

	pthread_barrier_wait(w->barrier);
	for (i = 0; i < RECORDS; i++) {
		uint32_t value = w->id * RECORDS + i;
		ssize_t n;

		do {
			n = w->reading ? read(w->fd, &value, sizeof(value)) :
				write(w->fd, &value, sizeof(value));
		} while (n < 0 && errno == EINTR);
		if (n != sizeof(value) || value >= TOTAL) {
			w->error = 1;
			break;
		}
		if (w->reading)
			atomic_fetch_add(&w->seen[value], 1);
	}
	return NULL;
}

FIXTURE(memfd_pos) {
	int fd;
	atomic_uint *seen;
};

FIXTURE_SETUP(memfd_pos)
{
	self->fd = memfd_create("position", MFD_CLOEXEC);
	if (self->fd < 0 && errno == ENOSYS)
		SKIP(return, "memfd_create unavailable");
	ASSERT_GE(self->fd, 0);
	self->seen = calloc(TOTAL, sizeof(*self->seen));
	ASSERT_NE(self->seen, NULL);
	for (unsigned int i = 0; i < TOTAL; i++)
		atomic_init(&self->seen[i], 0);
}

FIXTURE_TEARDOWN(memfd_pos)
{
	close(self->fd);
	free(self->seen);
}

static int run_workers(int fd, bool reading, atomic_uint *seen)
{
	pthread_barrier_t barrier;
	pthread_t threads[THREADS];
	struct worker workers[THREADS];
	int ret = 0;
	unsigned int i;

	if (pthread_barrier_init(&barrier, NULL, THREADS))
		return 1;
	for (i = 0; i < THREADS; i++) {
		workers[i] = (struct worker) {
			.fd = fd, .id = i, .reading = reading,
			.barrier = &barrier, .seen = seen,
		};
		/* The harness isolates this test in a child; abort on setup failure. */
		if (pthread_create(&threads[i], NULL, transfer, &workers[i]))
			abort();
	}
	for (i = 0; i < THREADS; i++) {
		if (pthread_join(threads[i], NULL) || workers[i].error)
			ret = 1;
	}
	pthread_barrier_destroy(&barrier);
	return ret;
}

/* Concurrent writes sharing an open file description must not overlap. */
TEST_F(memfd_pos, shared_write)
{
	struct stat st;
	uint32_t value;
	unsigned int i;

	ASSERT_EQ(run_workers(self->fd, false, self->seen), 0);
	ASSERT_EQ(fstat(self->fd, &st), 0);
	ASSERT_EQ(st.st_size, (off_t)(TOTAL * sizeof(value)));
	ASSERT_EQ(lseek(self->fd, 0, SEEK_CUR), st.st_size);
	ASSERT_EQ(lseek(self->fd, 0, SEEK_SET), 0);
	for (i = 0; i < TOTAL; i++) {
		ASSERT_EQ(read(self->fd, &value, sizeof(value)), sizeof(value));
		ASSERT_LT(value, TOTAL);
		atomic_fetch_add(&self->seen[value], 1);
	}
	for (i = 0; i < TOTAL; i++)
		ASSERT_EQ(atomic_load(&self->seen[i]), 1);
}

/* Concurrent reads must consume every record exactly once. */
TEST_F(memfd_pos, shared_read)
{
	uint32_t i;

	for (i = 0; i < TOTAL; i++)
		ASSERT_EQ(write(self->fd, &i, sizeof(i)), sizeof(i));
	ASSERT_EQ(lseek(self->fd, 0, SEEK_SET), 0);
	ASSERT_EQ(run_workers(self->fd, true, self->seen), 0);
	ASSERT_EQ(lseek(self->fd, 0, SEEK_CUR), (off_t)(TOTAL * sizeof(i)));
	for (i = 0; i < TOTAL; i++)
		ASSERT_EQ(atomic_load(&self->seen[i]), 1);
}

TEST_HARNESS_MAIN
