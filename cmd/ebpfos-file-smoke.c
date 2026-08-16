// SPDX-License-Identifier: MIT
#include "ebpfos_uapi.h"

#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/wait.h>
#include <unistd.h>

#define ARRAY_SIZE(_array) (sizeof(_array) / sizeof((_array)[0]))

static const char smoke_path[] = "/tmp/ebpfos-live-smoke";
static const char efault_path[] = "/tmp/ebpfos-enroll-efault";
static const char mapped_path[] = "/tmp/ebpfos-enroll-mapped";

#define MMAP_RACE_ITERATIONS 48U
#define MMAP_RACE_DELAY_US 4000U

enum mmap_race_schedule {
	MMAP_RACE_PARENT_DELAY,
	MMAP_RACE_CHILD_DELAY,
	MMAP_RACE_NO_DELAY,
};

struct mmap_race_result {
	int succeeded;
	int error;
};

static uint64_t digest_bytes(const unsigned char *bytes, size_t size)
{
	uint64_t digest = 0xcbf29ce484222325ULL;
	size_t index;

	for (index = 0; index < size; index++)
		digest = (digest ^ bytes[index]) * 0x100000001b3ULL;
	return digest;
}

static unsigned int encoded_major(uint64_t device)
{
	return (unsigned int)((device >> 8) & 0xfffU);
}

static unsigned int encoded_minor(uint64_t device)
{
	return (unsigned int)((device & 0xffU) | ((device >> 12) & 0xfff00U));
}

static int expect_gate_failure(long long result, int first_errno,
			       int second_errno,
			       const char *operation)
{
	if (result == -1 && (errno == first_errno || errno == second_errno))
		return 0;
	fprintf(stderr, "%s unexpectedly succeeded or returned errno=%d\n",
		operation, errno);
	return -1;
}

static int transfer_exact(int fd, void *buffer, size_t size, int write_data)
{
	unsigned char *cursor = buffer;

	while (size) {
		ssize_t transferred = write_data ? write(fd, cursor, size) :
			read(fd, cursor, size);

		if (transferred < 0) {
			if (errno == EINTR)
				continue;
			return -1;
		}
		if (!transferred) {
			errno = EPIPE;
			return -1;
		}
		cursor += transferred;
		size -= (size_t)transferred;
	}
	return 0;
}

static int pin_current_to_cpu(unsigned int cpu)
{
	cpu_set_t set;

	CPU_ZERO(&set);
	CPU_SET(cpu, &set);
	return sched_setaffinity(0, sizeof(set), &set);
}

static int
verify_existing_mmap_blocks_enrollment(int control, size_t page_size)
{
	struct ebpfos_ioc_file_enroll enroll = { .file_fd = -1 };
	struct ebpfos_ioc_file_status status = { .file_fd = -1 };
	void *mapping = MAP_FAILED;
	int file = -1;
	int failed = -1;

	file = open(mapped_path, O_CREAT | O_EXCL | O_RDWR | O_CLOEXEC, 0600);
	if (file < 0 || ftruncate(file, (off_t)page_size)) {
		perror("initialize pre-mapped enrollment file");
		goto out;
	}
	mapping = mmap(NULL, page_size, PROT_READ, MAP_SHARED, file, 0);
	if (mapping == MAP_FAILED) {
		perror("create mapping before enrollment");
		goto out;
	}
	enroll.file_fd = file;
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_ENROLL, &enroll) != -1 ||
	    errno != EBUSY) {
		fprintf(stderr, "existing mmap enrollment result mismatch: %d\n",
			errno);
		goto out;
	}
	status.file_fd = file;
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_STATUS, &status) != -1 ||
	    errno != ENOENT) {
		fprintf(stderr, "blocked enrollment published a route: %d\n",
			errno);
		goto out;
	}
	failed = 0;
out:
	if (mapping != MAP_FAILED)
		munmap(mapping, page_size);
	if (file >= 0)
		close(file);
	unlink(mapped_path);
	return failed;
}

static int run_mmap_enrollment_race(int control, size_t page_size,
				    unsigned int iteration,
				    enum mmap_race_schedule schedule,
				    int *enroll_won)
{
	struct ebpfos_ioc_file_enroll enroll = { .file_fd = -1 };
	struct mmap_race_result child_result = { .succeeded = -1 };
	int command_pipe[2] = { -1, -1 };
	int result_pipe[2] = { -1, -1 };
	char path[128];
	char token = 'S';
	int enroll_error;
	int enroll_succeeded;
	int child_status;
	int file = -1;
	pid_t child = -1;
	int failed = -1;

	if (snprintf(path, sizeof(path), "/tmp/ebpfos-mmap-race-%ld-%u",
		     (long)getpid(), iteration) >= (int)sizeof(path))
		return -1;
	file = open(path, O_CREAT | O_EXCL | O_RDWR | O_CLOEXEC, 0600);
	if (file < 0 || ftruncate(file, (off_t)page_size)) {
		perror("initialize mmap/enrollment race file");
		goto out;
	}
	if (pipe(command_pipe) || pipe(result_pipe)) {
		perror("create mmap/enrollment race pipes");
		goto out;
	}

	child = fork();
	if (child < 0) {
		perror("fork mmap/enrollment racer");
		goto out;
	}
	if (!child) {
		void *mapping = MAP_FAILED;

		close(command_pipe[1]);
		close(result_pipe[0]);
		close(control);
		if (transfer_exact(command_pipe[0], &token, sizeof(token), 0))
			_exit(100);
		if (pin_current_to_cpu(1)) {
			child_result.error = errno;
		} else {
			if (schedule == MMAP_RACE_CHILD_DELAY)
				usleep(MMAP_RACE_DELAY_US);
			errno = 0;
			mapping = mmap(NULL, page_size, PROT_READ, MAP_SHARED,
				       file, 0);
			child_result.succeeded = mapping != MAP_FAILED;
			child_result.error = child_result.succeeded ? 0 : errno;
		}
		if (transfer_exact(result_pipe[1], &child_result,
				   sizeof(child_result), 1) ||
		    transfer_exact(command_pipe[0], &token, sizeof(token), 0))
			_exit(101);
		if (mapping != MAP_FAILED)
			munmap(mapping, page_size);
		close(file);
		close(command_pipe[0]);
		close(result_pipe[1]);
		_exit(0);
	}

	close(command_pipe[0]);
	command_pipe[0] = -1;
	close(result_pipe[1]);
	result_pipe[1] = -1;
	if (transfer_exact(command_pipe[1], &token, sizeof(token), 1)) {
		perror("start mmap/enrollment racer");
		goto out;
	}
	if (schedule == MMAP_RACE_PARENT_DELAY)
		usleep(MMAP_RACE_DELAY_US);
	enroll.file_fd = file;
	errno = 0;
	enroll_succeeded = ioctl(control, EBPFOS_IOC_FILE_ENROLL, &enroll) == 0;
	enroll_error = enroll_succeeded ? 0 : errno;
	if (transfer_exact(result_pipe[0], &child_result,
			   sizeof(child_result), 0)) {
		perror("read mmap/enrollment race result");
		goto out;
	}
	token = 'R';
	if (transfer_exact(command_pipe[1], &token, sizeof(token), 1)) {
		perror("release mmap/enrollment racer");
		goto out;
	}
	if (waitpid(child, &child_status, 0) != child ||
	    !WIFEXITED(child_status) || WEXITSTATUS(child_status)) {
		fprintf(stderr, "mmap/enrollment racer child failed\n");
		goto out;
	}
	child = -1;

	if (child_result.succeeded < 0 ||
	    enroll_succeeded == child_result.succeeded ||
	    (!enroll_succeeded && enroll_error != EBUSY) ||
	    (!child_result.succeeded && child_result.error != EBUSY)) {
		fprintf(stderr, "mmap/enrollment race mismatch iter=%u schedule=%d",
			iteration, schedule);
		fprintf(stderr, " enroll=%d/%d mmap=%d/%d\n",
			enroll_succeeded, enroll_error, child_result.succeeded,
			child_result.error);
		goto out;
	}
	*enroll_won = enroll_succeeded;
	failed = 0;
out:
	if (child > 0) {
		kill(child, SIGKILL);
		waitpid(child, NULL, 0);
	}
	if (command_pipe[0] >= 0)
		close(command_pipe[0]);
	if (command_pipe[1] >= 0)
		close(command_pipe[1]);
	if (result_pipe[0] >= 0)
		close(result_pipe[0]);
	if (result_pipe[1] >= 0)
		close(result_pipe[1]);
	if (file >= 0)
		close(file);
	unlink(path);
	return failed;
}

static int verify_mmap_enrollment_races(int control, size_t page_size,
					unsigned int *enroll_wins,
					unsigned int *mmap_wins)
{
	unsigned int delayed_enroll_wins = 0;
	unsigned int delayed_mmap_wins = 0;
	unsigned int iteration;

	if (signal(SIGPIPE, SIG_IGN) == SIG_ERR) {
		perror("ignore SIGPIPE for mmap/enrollment race");
		return -1;
	}
	if (sysconf(_SC_NPROCESSORS_ONLN) < 2) {
		fprintf(stderr, "mmap/enrollment race requires two online CPUs\n");
		return -1;
	}
	if (pin_current_to_cpu(0)) {
		perror("pin mmap/enrollment parent to CPU 0");
		return -1;
	}
	*enroll_wins = 0;
	*mmap_wins = 0;
	for (iteration = 0; iteration < MMAP_RACE_ITERATIONS; iteration++) {
		enum mmap_race_schedule schedule = iteration % 3;
		int enroll_won;

		if (run_mmap_enrollment_race(control, page_size, iteration,
					     schedule, &enroll_won))
			return -1;
		if (enroll_won) {
			(*enroll_wins)++;
			if (schedule == MMAP_RACE_CHILD_DELAY)
				delayed_enroll_wins++;
		} else {
			(*mmap_wins)++;
			if (schedule == MMAP_RACE_PARENT_DELAY)
				delayed_mmap_wins++;
		}
	}
	if (!*enroll_wins || !*mmap_wins || !delayed_enroll_wins ||
	    !delayed_mmap_wins) {
		fprintf(stderr, "mmap/enrollment schedules lacked both winners:");
		fprintf(stderr, " %u/%u delayed=%u/%u\n", *enroll_wins,
			*mmap_wins, delayed_enroll_wins, delayed_mmap_wins);
		return -1;
	}
	return 0;
}

static int verify_failed_enrollment_cleanup(int control)
{
	static const unsigned char content[] = "enrollment-rollback";
	struct ebpfos_ioc_file_status status = { .file_fd = -1 };
	struct ebpfos_ioc_file_enroll *request;
	long page_size = sysconf(_SC_PAGESIZE);
	void *page = MAP_FAILED;
	int file = -1;
	int failed = -1;

	if (page_size <= 0)
		return -1;
	file = open(efault_path,
		    O_CREAT | O_EXCL | O_RDWR | O_APPEND | O_CLOEXEC, 0600);
	if (file < 0 || write(file, content, sizeof(content) - 1) !=
			(ssize_t)sizeof(content) - 1) {
		perror("initialize enrollment rollback file");
		goto out;
	}
	page = mmap(NULL, (size_t)page_size, PROT_READ | PROT_WRITE,
		    MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	if (page == MAP_FAILED) {
		perror("mmap enrollment request");
		goto out;
	}
	request = page;
	memset(request, 0, sizeof(*request));
	request->file_fd = file;
	if (mprotect(page, (size_t)page_size, PROT_READ)) {
		perror("mprotect enrollment request");
		goto out;
	}
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_ENROLL, request) != -1 ||
	    errno != EFAULT) {
		fprintf(stderr, "read-only enrollment did not fail with EFAULT: %d\n",
			errno);
		goto out;
	}
	status.file_fd = file;
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_FILE_STATUS, &status) != -1 ||
	    errno != ENOENT) {
		fprintf(stderr, "failed enrollment left a published route: %d\n",
			errno);
		goto out;
	}
	if (write(file, "!", 1) != 1) {
		perror("native write after failed enrollment");
		goto out;
	}
	failed = 0;
out:
	if (page != MAP_FAILED)
		munmap(page, (size_t)page_size);
	if (file >= 0)
		close(file);
	unlink(efault_path);
	return failed;
}

int main(void)
{
	static const unsigned char prefix[] = "native-prefix\n";
	struct ebpfos_ioc_file_enroll enroll = { .file_fd = -1 };
	struct ebpfos_ioc_file_status status = { .file_fd = -1 };
	struct ebpfos_ioc_file_status dup_status = { .file_fd = -1 };
	struct ebpfos_ioc_file_status reopen_status = { .file_fd = -1 };
	unsigned char record[96];
	unsigned char expected[sizeof(prefix) - 1 + sizeof(record)];
	unsigned char observed[sizeof(expected)];
	struct stat before;
	struct stat after;
	void *mapping;
	ssize_t result;
	int control = -1;
	int dup_file = -1;
	int file = -1;
	int reopen_file = -1;
	int failed = 1;
	int gate_failed = 0;
	long page_size;
	unsigned int enroll_wins;
	unsigned int mmap_wins;
	size_t index;

	for (index = 0; index < ARRAY_SIZE(record); index++)
		record[index] = (unsigned char)('A' + index % 26);
	memcpy(record, "route-smoke-0001", sizeof("route-smoke-0001") - 1);
	memcpy(expected, prefix, sizeof(prefix) - 1);
	memcpy(expected + sizeof(prefix) - 1, record, sizeof(record));

	file = open(smoke_path,
		    O_CREAT | O_EXCL | O_RDWR | O_APPEND | O_CLOEXEC, 0600);
	if (file < 0) {
		perror("open tmpfs smoke file");
		goto out;
	}
	if (write(file, prefix, sizeof(prefix) - 1) != (ssize_t)sizeof(prefix) - 1 ||
	    fstat(file, &before)) {
		perror("initialize tmpfs smoke file");
		goto out;
	}

	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (control < 0) {
		perror("open /dev/ebpfos");
		goto out;
	}
	page_size = sysconf(_SC_PAGESIZE);
	if (page_size <= 0 ||
	    verify_existing_mmap_blocks_enrollment(control, (size_t)page_size) ||
	    verify_mmap_enrollment_races(control, (size_t)page_size,
					 &enroll_wins, &mmap_wins))
		goto out;
	if (verify_failed_enrollment_cleanup(control))
		goto out;
	enroll.file_fd = file;
	if (ioctl(control, EBPFOS_IOC_FILE_ENROLL, &enroll)) {
		perror("EBPFOS_IOC_FILE_ENROLL");
		goto out;
	}
	if (!enroll.route_id || !enroll.provider_id || !enroll.file_cookie ||
	    enroll.epoch != 0 || enroll.inode_number != (uint64_t)before.st_ino ||
	    encoded_major(enroll.device) != major(before.st_dev) ||
	    encoded_minor(enroll.device) != minor(before.st_dev) ||
	    enroll.snapshot_size != sizeof(prefix) - 1 ||
	    enroll.snapshot_digest != digest_bytes(prefix, sizeof(prefix) - 1)) {
		fprintf(stderr, "file enrollment identity/snapshot mismatch\n");
		goto out;
	}

	result = write(file, record, sizeof(record));
	if (result != (ssize_t)sizeof(record)) {
		fprintf(stderr, "routed append returned %zd errno=%d\n", result,
			errno);
		goto out;
	}
	result = pread(file, observed, sizeof(observed), 0);
	if (result != (ssize_t)sizeof(observed) ||
	    memcmp(observed, expected, sizeof(expected))) {
		fprintf(stderr, "routed read mismatch result=%zd\n", result);
		goto out;
	}
	if (fstat(file, &after) || before.st_dev != after.st_dev ||
	    before.st_ino != after.st_ino ||
	    after.st_size != (off_t)sizeof(expected)) {
		fprintf(stderr, "live tmpfs identity/visible-size changed\n");
		goto out;
	}

	dup_file = dup(file);
	reopen_file = open(smoke_path, O_RDWR | O_APPEND | O_CLOEXEC);
	if (dup_file < 0 || reopen_file < 0) {
		perror("open identity comparison descriptors");
		goto out;
	}
	dup_status.file_fd = dup_file;
	reopen_status.file_fd = reopen_file;
	if (ioctl(control, EBPFOS_IOC_FILE_STATUS, &dup_status) ||
	    ioctl(control, EBPFOS_IOC_FILE_STATUS, &reopen_status)) {
		perror("EBPFOS_IOC_FILE_STATUS identity comparison");
		goto out;
	}
	if (dup_status.route_id != enroll.route_id ||
	    reopen_status.route_id != enroll.route_id ||
	    dup_status.inode_number != enroll.inode_number ||
	    reopen_status.inode_number != enroll.inode_number ||
	    dup_status.file_cookie != enroll.file_cookie ||
	    !reopen_status.file_cookie ||
	    reopen_status.file_cookie == enroll.file_cookie) {
		fprintf(stderr, "OFD cookie identity oracle mismatch\n");
		goto out;
	}

	errno = 0;
	mapping = mmap(NULL, 4096, PROT_READ, MAP_SHARED, file, 0);
	if (mapping != MAP_FAILED) {
		munmap(mapping, 4096);
		fprintf(stderr, "managed mmap unexpectedly succeeded\n");
		goto out;
	}
	gate_failed |= expect_gate_failure(-1, EBUSY, EOPNOTSUPP,
					   "managed mmap");
	errno = 0;
	gate_failed |= expect_gate_failure(ftruncate(file, 0), EBUSY,
					   EOPNOTSUPP, "managed truncate");
	errno = 0;
	gate_failed |= expect_gate_failure(fallocate(file, 0, 0, 4096), EBUSY,
					   EOPNOTSUPP, "managed fallocate");
	errno = 0;
	gate_failed |= expect_gate_failure(lseek(file, 0, SEEK_DATA), EBUSY,
					   EOPNOTSUPP, "managed SEEK_DATA");
	if (gate_failed)
		goto out;

	status.file_fd = file;
	if (ioctl(control, EBPFOS_IOC_FILE_STATUS, &status)) {
		perror("EBPFOS_IOC_FILE_STATUS");
		goto out;
	}
	if (status.route_id != enroll.route_id ||
	    status.provider_id != enroll.provider_id || status.epoch != 0 ||
	    status.file_cookie != enroll.file_cookie ||
	    status.inode_number != enroll.inode_number ||
	    status.visible_size != sizeof(expected) ||
	    status.snapshot_size != sizeof(prefix) - 1 ||
	    status.snapshot_digest != enroll.snapshot_digest ||
	    status.last_sequence != 2 || status.read_calls != 1 ||
	    status.write_calls != 1 || status.read_bytes != sizeof(expected) ||
	    status.write_bytes != sizeof(record) ||
	    status.native_read_body_calls != 1 ||
	    status.native_write_body_calls != 1 || status.rejected_calls < 3 ||
	    status.active_calls != 0 ||
	    status.route_state != EBPFOS_FILE_ROUTE_ACTIVE ||
	    status.provider_kind != EBPFOS_PROVIDER_NATIVE ||
	    status.inode_mode != (uint32_t)after.st_mode ||
	    status.inode_uid != (uint32_t)after.st_uid ||
	    status.inode_gid != (uint32_t)after.st_gid ||
	    !(status.file_flags & O_APPEND)) {
		fprintf(stderr, "file route status oracle mismatch\n");
		goto out;
	}

	printf("EBPFOS_REAL_FILE_ROUTE_SMOKE_PASS route=%llu provider=%llu",
	       (unsigned long long)status.route_id,
	       (unsigned long long)status.provider_id);
	printf(" cookie=%llu inode=%llu size=%llu rejected=%llu",
	       (unsigned long long)status.file_cookie,
	       (unsigned long long)status.inode_number,
	       (unsigned long long)status.visible_size,
	       (unsigned long long)status.rejected_calls);
	printf(" enroll_wins=%u mmap_wins=%u\n", enroll_wins, mmap_wins);
	failed = 0;
out:
	if (reopen_file >= 0)
		close(reopen_file);
	if (dup_file >= 0)
		close(dup_file);
	if (control >= 0)
		close(control);
	if (file >= 0)
		close(file);
	unlink(smoke_path);
	return failed;
}
