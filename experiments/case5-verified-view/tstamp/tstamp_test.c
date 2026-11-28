/* Does a timestamp exactly at the filesystem's own s_time_max/s_time_min keep
 * its subsecond part? Frozen c6426300d8 clears tv_nsec whenever the clamped
 * seconds equal either limit; upstream 55a0c9100064 (merged 2026-11-05, after
 * v7.1.8) clears it only when clamping changed tv_sec.
 *
 * The program discovers the limits itself, so no number is assumed: the
 * largest (smallest) seconds value whose read-back equals the requested value
 * is the endpoint. It then sets the endpoint with nsec 123456789 and reports
 * the stored nsec. A mid-range request gives the granularity, so a
 * whole-second filesystem reports "not applicable" instead of a verdict.
 *
 * argv[1]: directory to create its one file in (default /service-data).
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

#define NSEC 123456789
static const char *path;

static int put(int64_t sec, long nsec)
{
	struct timespec ts[2];
	ts[0].tv_sec = 0; ts[0].tv_nsec = UTIME_OMIT;
	ts[1].tv_sec = (time_t)sec; ts[1].tv_nsec = nsec;
	if (utimensat(AT_FDCWD, path, ts, 0))
		return -errno;
	return 0;
}

static int64_t stored(long *nsec)
{
	struct stat st;
	if (stat(path, &st))
		return INT64_MIN;
	*nsec = st.st_mtim.tv_nsec;
	return (int64_t)st.st_mtim.tv_sec;
}

/* Largest seconds value kept as requested (== s_time_max). */
static int64_t max_limit(void)
{
	int64_t lo = 0, hi = (int64_t)1 << 62;
	while (lo < hi) {
		int64_t mid = lo + (hi - lo + 1) / 2;
		long nsec;
		if (put(mid, 0) || stored(&nsec) != mid)
			hi = mid - 1;
		else
			lo = mid;
	}
	return lo;
}

/* Smallest seconds value kept as requested (== s_time_min), or the search
 * floor when the filesystem accepts everything down to it. */
static int64_t min_limit(void)
{
	int64_t lo = -((int64_t)1 << 62), hi = 0;
	while (lo < hi) {
		int64_t mid = lo + (hi - lo) / 2;
		long nsec;
		if (put(mid, 0) || stored(&nsec) != mid)
			lo = mid + 1;
		else
			hi = mid;
	}
	return lo;
}

int main(int argc, char **argv)
{
	const char *dir = argc > 1 ? argv[1] : "/service-data";
	char name[512];
	int64_t max, min, mid;
	long nsec, nsec_mid, nsec_max, nsec_min;

	snprintf(name, sizeof(name), "%s/tstamp-test", dir);
	mkdir(dir, 0755);
	int fd = open(name, O_CREAT | O_RDWR, 0644);
	if (fd < 0) { printf("open %s: %s\n", name, strerror(errno)); return 3; }
	close(fd);
	path = name;

	max = max_limit();
	min = min_limit();
	mid = max / 2;

	int failed = 0;
	if (put(max, NSEC) || stored(&nsec_max) != max) failed = 1;
	if (put(min, NSEC) || stored(&nsec_min) != min) failed = 1;
	if (put(mid, NSEC) || stored(&nsec) != mid) failed = 1;
	nsec_mid = nsec;

	printf("path=%s\ns_time_max=%" PRId64 "\ns_time_min=%" PRId64 "\n"
	       "mid_sec=%" PRId64 "\nmid_nsec=%ld\nmax_nsec=%ld\nmin_nsec=%ld\n",
	       name, max, min, mid, nsec_mid, nsec_max, nsec_min);

	if (failed) { printf("RESULT=error\n"); return 3; }
	if (nsec_mid != NSEC) { printf("RESULT=na\r\n"); return 2; }
	int kept = nsec_max == NSEC && (min <= -((int64_t)1 << 61) || nsec_min == NSEC);
	printf("RESULT=%s\n", kept ? "kept" : "cleared");
	return kept ? 0 : 1;
}
