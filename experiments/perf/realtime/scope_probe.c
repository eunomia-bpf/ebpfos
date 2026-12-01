/* Per-call latency of system calls that reach scheduler and timer functions.
 * Prints one line per test: name, calls, mean, p50, p99, max in nanoseconds.
 * The same binary runs inside and outside a published scope. */
#define _GNU_SOURCE
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

static long long now(void)
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return t.tv_sec * 1000000000LL + t.tv_nsec;
}

static int compare(const void *a, const void *b)
{
	long long x = *(const long long *)a, y = *(const long long *)b;
	return x < y ? -1 : x > y;
}

static void report(const char *name, long long *v, int n)
{
	double sum = 0;
	for (int i = 0; i < n; i++)
		sum += v[i];
	qsort(v, n, sizeof(*v), compare);
	printf("%s\t%d\t%.1f\t%lld\t%lld\t%lld\n", name, n, sum / n, v[n / 2], v[(int)(n * 0.99)], v[n - 1]);
	fflush(stdout);
}

static int pipe_a[2], pipe_b[2], rounds;

static void *echo(void *unused)
{
	char c;
	for (int i = 0; i < rounds; i++) {
		if (read(pipe_a[0], &c, 1) != 1 || write(pipe_b[1], &c, 1) != 1)
			break;
	}
	return NULL;
}

int main(int argc, char **argv)
{
	int calls = argc > 1 ? atoi(argv[1]) : 20000;
	long long *v = malloc(sizeof(*v) * calls);
	struct sched_param parameter = {.sched_priority = 40};
	cpu_set_t set;
	struct rusage usage;
	struct timespec request = {0, 50000}, probe;
	long long start;

	sched_setscheduler(0, SCHED_FIFO, &parameter);
#define MEASURE(name, call) do { \
	for (int i = 0; i < calls; i++) { start = now(); call; v[i] = now() - start; } \
	report(name, v, calls); } while (0)
	MEASURE("sched_yield", sched_yield());
	MEASURE("sched_getaffinity", sched_getaffinity(0, sizeof(set), &set));
	MEASURE("sched_setaffinity_all", sched_setaffinity(0, sizeof(set), &set));
	MEASURE("sched_getscheduler", sched_getscheduler(0));
	MEASURE("getrusage_self", getrusage(RUSAGE_SELF, &usage));
	MEASURE("clock_gettime_process_cputime", syscall(SYS_clock_gettime, CLOCK_PROCESS_CPUTIME_ID, &probe));
	MEASURE("clock_gettime_thread_cputime", syscall(SYS_clock_gettime, CLOCK_THREAD_CPUTIME_ID, &probe));
	MEASURE("clock_gettime_realtime_syscall", syscall(SYS_clock_gettime, CLOCK_REALTIME, &probe));
	calls /= 5;
	MEASURE("nanosleep_50us_total", nanosleep(&request, NULL));
	for (int i = 0; i < calls; i++) {
		long long deadline = now() + 50000;
		probe.tv_sec = deadline / 1000000000LL;
		probe.tv_nsec = deadline % 1000000000LL;
		clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &probe, NULL);
		v[i] = now() - deadline;
	}
	report("clock_nanosleep_abs_50us_late", v, calls);
	rounds = calls;
	if (pipe(pipe_a) || pipe(pipe_b))
		return 1;
	pthread_t thread;
	pthread_create(&thread, NULL, echo, NULL);
	char c = 'x';
	MEASURE("pipe_round_trip_two_threads", ({ write(pipe_a[1], &c, 1); read(pipe_b[0], &c, 1); }));
	pthread_join(thread, NULL);
	return 0;
}
