// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include <errno.h>
#include <linux/bpf.h>
#include <pthread.h>
#include <sched.h>
#include <stdarg.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include <bpf/bpf.h>
#include <bpf/libbpf.h>

#include "mvp-root.generated.h"

#define XDP_DROP 1U
#define XDP_PASS 2U
#define ROOT_READER_THREADS 4U
#define ROOT_READER_MIN_OBSERVATIONS 256U
#define ROOT_READER_LIMIT 200000U
#define ROOT_WRITER_RACES 64U
#define ROOT_ID_RETIRE_ATTEMPTS 5000U

struct root_map_value {
	uint32_t lock;
	uint32_t reserved;
	struct ebpfos_mvp_root_state state;
	struct ebpfos_mvp_root_staged staged;
};

struct root_image {
	struct bpf_object *object;
	int map_fd;
	int reader_fd;
	int writer_fd;
	uint32_t map_id;
	uint32_t reader_id;
	uint32_t writer_id;
};

struct run_result {
	struct ebpfos_mvp_root_transaction output;
	uint32_t action;
	int error;
};

struct concurrent_counts {
	atomic_uint pre;
	atomic_uint post;
	atomic_uint mixed;
	atomic_uint errors;
	atomic_uint engaged;
	atomic_uint writer_active;
	atomic_uint stop;
};

struct reader_thread {
	const struct root_image *image;
	const struct ebpfos_mvp_root_state *before;
	const struct ebpfos_mvp_root_state *after;
	struct concurrent_counts *counts;
};

struct writer_thread {
	const struct root_image *image;
	pthread_barrier_t *ready;
	pthread_barrier_t *release;
	struct ebpfos_mvp_root_transaction request;
	struct run_result result;
};

_Static_assert(sizeof(struct root_map_value) == 192,
	       "root map value ABI drift");
_Static_assert(sizeof(struct ebpfos_mvp_root_transaction) == 144,
	       "root transaction ABI drift");

static int libbpf_log(enum libbpf_print_level level, const char *format,
		      va_list arguments)
{
	if (level == LIBBPF_DEBUG)
		return 0;
	return vfprintf(stderr, format, arguments);
}

static int fd_id(int fd, int program, uint32_t *id)
{
	struct bpf_prog_info program_info = {};
	struct bpf_map_info map_info = {};
	uint32_t size = program ? sizeof(program_info) : sizeof(map_info);
	void *info = program ? (void *)&program_info : (void *)&map_info;

	if (bpf_obj_get_info_by_fd(fd, info, &size))
		return -1;
	*id = program ? program_info.id : map_info.id;
	return *id ? 0 : -1;
}

static int load_image(const char *path, struct root_image *image)
{
	struct bpf_program *program;
	struct bpf_program *reader;
	struct bpf_program *writer;
	struct bpf_map *map;
	long error;

	memset(image, 0, sizeof(*image));
	image->map_fd = image->reader_fd = image->writer_fd = -1;
	image->object = bpf_object__open_file(path, NULL);
	error = libbpf_get_error(image->object);
	if (error) {
		image->object = NULL;
		errno = (int)-error;
		return -1;
	}
	bpf_object__for_each_program(program, image->object)
		if (bpf_program__set_type(program, BPF_PROG_TYPE_XDP))
			goto error;
	if (bpf_object__load(image->object))
		goto error;
	map = bpf_object__find_map_by_name(image->object,
					   "ebpfos_mvp_active_root");
	reader = bpf_object__find_program_by_name(image->object,
						  "ebpfos_mvp_root_read");
	writer = bpf_object__find_program_by_name(image->object,
						  "ebpfos_mvp_root_transaction");
	if (!map || !reader || !writer)
		goto protocol;
	image->map_fd = bpf_map__fd(map);
	image->reader_fd = bpf_program__fd(reader);
	image->writer_fd = bpf_program__fd(writer);
	if (image->map_fd < 0 || image->reader_fd < 0 || image->writer_fd < 0 ||
	    fd_id(image->map_fd, 0, &image->map_id) ||
	    fd_id(image->reader_fd, 1, &image->reader_id) ||
	    fd_id(image->writer_fd, 1, &image->writer_id))
		goto error;
	return 0;

protocol:
	errno = EPROTO;
error:
	bpf_object__close(image->object);
	image->object = NULL;
	return -1;
}

static int wait_retired(uint32_t id, int program)
{
	unsigned int attempt;

	for (attempt = 0; attempt < ROOT_ID_RETIRE_ATTEMPTS; attempt++) {
		int fd;

		errno = 0;
		fd = program ? bpf_prog_get_fd_by_id(id) :
			bpf_map_get_fd_by_id(id);
		if (fd < 0)
			return errno == ENOENT ? 0 : -1;
		if (close(fd))
			return -1;
		usleep(1000);
	}
	errno = ETIMEDOUT;
	return -1;
}

static int close_and_check_retired(struct root_image *image)
{
	uint32_t map_id = image->map_id;
	uint32_t reader_id = image->reader_id;
	uint32_t writer_id = image->writer_id;

	bpf_object__close(image->object);
	image->object = NULL;
	/* Programs hold their map until deferred/RCU release completes. */
	return wait_retired(reader_id, 1) || wait_retired(writer_id, 1) ||
	       wait_retired(map_id, 0) ? -1 : 0;
}

static int set_map(const struct root_image *image,
		   const struct root_map_value *value)
{
	uint32_t key = 0;

	return bpf_map_update_elem(image->map_fd, &key, value, BPF_F_LOCK);
}

static int get_map(const struct root_image *image, struct root_map_value *value)
{
	uint32_t key = 0;

	memset(value, 0, sizeof(*value));
	return bpf_map_lookup_elem_flags(image->map_fd, &key, value, BPF_F_LOCK);
}

static int run_xdp(int fd, const void *input, size_t size, void *output,
		   uint32_t *action)
{
	LIBBPF_OPTS(bpf_test_run_opts, options,
		.data_in = input,
		.data_size_in = size,
		.data_out = output,
		.data_size_out = size,
		.repeat = 1,
	);

	memset(output, 0, size);
	if (bpf_prog_test_run_opts(fd, &options))
		return -1;
	if (options.data_size_out != size) {
		errno = EPROTO;
		return -1;
	}
	*action = options.retval;
	return 0;
}

static struct ebpfos_mvp_root_state old_state(uint64_t epoch)
{
	struct ebpfos_mvp_root_state state = {
		.epoch = epoch,
		.authority = 1,
		.descriptor = { 0x1111111111111111ULL, 0x2222222222222222ULL,
				0x3333333333333333ULL, 0x4444444444444444ULL },
		.matrix = { 0xaaaaaaaaaaaaaaaaULL, 0xbbbbbbbbbbbbbbbbULL,
			    0xccccccccccccccccULL, 0xddddddddddddddddULL },
		.role_count = 1,
	};

	return state;
}

static struct ebpfos_mvp_root_state published_state(uint64_t epoch)
{
	struct ebpfos_mvp_root_state state = {
		.epoch = epoch,
		.authority = EBPFOS_MVP_ROOT_AUTHORITY_CEILING,
		.descriptor = { EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_0,
				EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_1,
				EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_2,
				EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_3 },
		.matrix = { EBPFOS_MVP_ROOT_MATRIX_WORD_0,
			    EBPFOS_MVP_ROOT_MATRIX_WORD_1,
			    EBPFOS_MVP_ROOT_MATRIX_WORD_2,
			    EBPFOS_MVP_ROOT_MATRIX_WORD_3 },
		.role_count = EBPFOS_MVP_ROOT_ROLE_COUNT,
	};

	return state;
}

static struct ebpfos_mvp_root_staged staged(uint64_t grant_id,
					    uint64_t authority)
{
	struct ebpfos_mvp_root_staged value = {
		.grant_id = grant_id,
		.authority = authority,
		.descriptor = { EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_0,
				EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_1,
				EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_2,
				EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_3 },
		.matrix = { EBPFOS_MVP_ROOT_MATRIX_WORD_0,
			    EBPFOS_MVP_ROOT_MATRIX_WORD_1,
			    EBPFOS_MVP_ROOT_MATRIX_WORD_2,
			    EBPFOS_MVP_ROOT_MATRIX_WORD_3 },
		.role_count = EBPFOS_MVP_ROOT_ROLE_COUNT,
		.admitted_roles = EBPFOS_MVP_ROOT_ROLE_COUNT,
		.grant_state = EBPFOS_MVP_ROOT_GRANT_STAGED,
	};

	return value;
}

static struct ebpfos_mvp_root_transaction request(uint64_t epoch,
						   uint64_t grant_id)
{
	struct ebpfos_mvp_root_transaction value = {
		.expected_epoch = epoch,
		.target_epoch = epoch + 1,
		.target_authority = EBPFOS_MVP_ROOT_AUTHORITY_CEILING,
		.grant_id = grant_id,
		.role_count = EBPFOS_MVP_ROOT_ROLE_COUNT,
		.action = EBPFOS_MVP_ROOT_ACTION_PUBLISH,
	};

	return value;
}

static int same_state(const struct ebpfos_mvp_root_state *left,
		      const struct ebpfos_mvp_root_state *right)
{
	return !memcmp(left, right, sizeof(*left));
}

static int run_writer(const struct root_image *image,
		      const struct ebpfos_mvp_root_transaction *input,
		      struct run_result *result)
{
	result->error = run_xdp(image->writer_fd, input, sizeof(*input),
				&result->output, &result->action);
	return result->error;
}

static int authority_amplification_test(const struct root_image *image)
{
	struct root_map_value before = { .state = old_state(40) };
	struct root_map_value after;
	struct ebpfos_mvp_root_transaction input = request(40, 0xa001);
	struct run_result result;

	/* The request names the full ceiling; active plus test-staged authority is 3. */
	before.staged = staged(input.grant_id, 2);
	if (set_map(image, &before) || run_writer(image, &input, &result) ||
	    result.action != XDP_DROP ||
	    result.output.result != EBPFOS_MVP_ROOT_RESULT_REJECTED ||
	    result.output.error != EBPFOS_MVP_ROOT_ERROR_AUTHORITY ||
	    result.output.grant_state != EBPFOS_MVP_ROOT_GRANT_BURNED ||
	    !same_state(&result.output.observed, &before.state) ||
	    get_map(image, &after) || !same_state(&after.state, &before.state) ||
	    after.staged.grant_state != EBPFOS_MVP_ROOT_GRANT_BURNED) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}

static void *writer_thread_main(void *opaque)
{
	struct writer_thread *thread = opaque;

	pthread_barrier_wait(thread->ready);
	pthread_barrier_wait(thread->release);
	run_writer(thread->image, &thread->request, &thread->result);
	return NULL;
}

static int writer_serialization_test(const struct root_image *image,
				     uint64_t *last_epoch)
{
	uint64_t epoch = 100;
	unsigned int round;

	for (round = 0; round < ROOT_WRITER_RACES; round++) {
		struct root_map_value value = { .state = round ?
			published_state(epoch) : old_state(epoch) };
		struct writer_thread threads[2] = {};
		pthread_barrier_t ready;
		pthread_barrier_t release;
		pthread_t ids[2];
		unsigned int success = 0;
		unsigned int rejected = 0;
		unsigned int index;

		value.staged = staged(0xb000 + round,
			EBPFOS_MVP_ROOT_AUTHORITY_CEILING & ~value.state.authority);
		if (set_map(image, &value) || pthread_barrier_init(&ready, NULL, 3) ||
		    pthread_barrier_init(&release, NULL, 3))
			return -1;
		for (index = 0; index < 2; index++) {
			threads[index].image = image;
			threads[index].ready = &ready;
			threads[index].release = &release;
			threads[index].request = request(epoch, value.staged.grant_id);
			if (pthread_create(&ids[index], NULL, writer_thread_main,
					   &threads[index]))
				return -1;
		}
		pthread_barrier_wait(&ready);
		pthread_barrier_wait(&release);
		for (index = 0; index < 2; index++) {
			if (pthread_join(ids[index], NULL) || threads[index].result.error)
				return -1;
			if (threads[index].result.action == XDP_PASS &&
			    threads[index].result.output.result ==
				EBPFOS_MVP_ROOT_RESULT_PUBLISHED &&
			    threads[index].result.output.grant_state ==
				EBPFOS_MVP_ROOT_GRANT_CONSUMED)
				success++;
			else if (threads[index].result.action == XDP_DROP &&
				 threads[index].result.output.result ==
					 EBPFOS_MVP_ROOT_RESULT_REJECTED &&
				 threads[index].result.output.error ==
					 EBPFOS_MVP_ROOT_ERROR_GRANT &&
				 threads[index].result.output.grant_state ==
					 EBPFOS_MVP_ROOT_GRANT_CONSUMED)
				rejected++;
		}
		pthread_barrier_destroy(&release);
		pthread_barrier_destroy(&ready);
		if (success != 1 || rejected != 1)
			return -1;
		epoch++;
	}
	*last_epoch = epoch;
	return 0;
}

static void *reader_thread_main(void *opaque)
{
	struct reader_thread *thread = opaque;
	struct ebpfos_mvp_root_state input = {};
	struct ebpfos_mvp_root_state output;
	unsigned int iteration;

	for (iteration = 0; iteration < ROOT_READER_LIMIT &&
		     !atomic_load_explicit(&thread->counts->stop,
					   memory_order_relaxed); iteration++) {
		uint32_t action = 0;
		unsigned int engaged = atomic_load_explicit(
			&thread->counts->writer_active, memory_order_acquire);

		if (run_xdp(thread->image->reader_fd, &input, sizeof(input),
			    &output, &action) || action != XDP_PASS) {
			atomic_fetch_add(&thread->counts->errors, 1);
			continue;
		}
		engaged |= atomic_load_explicit(&thread->counts->writer_active,
						memory_order_acquire);
		if (engaged)
			atomic_fetch_add(&thread->counts->engaged, 1);
		if (same_state(&output, thread->before))
			atomic_fetch_add(&thread->counts->pre, 1);
		else if (same_state(&output, thread->after))
			atomic_fetch_add(&thread->counts->post, 1);
		else
			atomic_fetch_add(&thread->counts->mixed, 1);
	}
	return NULL;
}

static int wait_count(atomic_uint *count, unsigned int minimum)
{
	struct timespec start;
	struct timespec now;

	if (clock_gettime(CLOCK_MONOTONIC, &start))
		return -1;
	for (;;) {
		if (atomic_load_explicit(count, memory_order_relaxed) >= minimum)
			return 0;
		if (clock_gettime(CLOCK_MONOTONIC, &now))
			return -1;
		if (now.tv_sec - start.tv_sec >= 10) {
			errno = ETIMEDOUT;
			return -1;
		}
		sched_yield();
	}
}

static int reader_publication_test(const struct root_image *image,
				   int expect_mixed,
				   struct concurrent_counts *counts)
{
	struct ebpfos_mvp_root_state before_state = old_state(500);
	struct ebpfos_mvp_root_state after_state = published_state(501);
	struct root_map_value value = { .state = before_state };
	struct ebpfos_mvp_root_transaction input = request(500, 0xc001);
	struct reader_thread reader = {
		.image = image, .before = &before_state, .after = &after_state,
		.counts = counts,
	};
	struct run_result result = {};
	pthread_t threads[ROOT_READER_THREADS];
	unsigned int index;

	memset(counts, 0, sizeof(*counts));
	value.staged = staged(input.grant_id,
		EBPFOS_MVP_ROOT_AUTHORITY_CEILING & ~value.state.authority);
	if (set_map(image, &value))
		return -1;
	for (index = 0; index < ROOT_READER_THREADS; index++)
		if (pthread_create(&threads[index], NULL, reader_thread_main, &reader))
			return -1;
	if (wait_count(&counts->pre, ROOT_READER_MIN_OBSERVATIONS))
		goto stop;
	atomic_store_explicit(&counts->writer_active, 1, memory_order_release);
	if (run_writer(image, &input, &result))
		atomic_fetch_add(&counts->errors, 1);
	atomic_store_explicit(&counts->writer_active, 0, memory_order_release);
	if (result.action != XDP_PASS ||
	    result.output.result != EBPFOS_MVP_ROOT_RESULT_PUBLISHED ||
	    !same_state(&result.output.observed, &after_state))
		atomic_fetch_add(&counts->errors, 1);
	if (wait_count(expect_mixed ? &counts->mixed : &counts->post,
		       expect_mixed ? 1U : ROOT_READER_MIN_OBSERVATIONS))
		atomic_fetch_add(&counts->errors, 1);
stop:
	atomic_store_explicit(&counts->stop, 1, memory_order_release);
	for (index = 0; index < ROOT_READER_THREADS; index++)
		if (pthread_join(threads[index], NULL))
			return -1;
	if (atomic_load(&counts->errors) || !atomic_load(&counts->pre) ||
	    !atomic_load(&counts->post) || !atomic_load(&counts->engaged) ||
	    (expect_mixed ? !atomic_load(&counts->mixed) :
			    atomic_load(&counts->mixed))) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}

int main(int argc, char **argv)
{
	const char *canonical = argc > 1 ? argv[1] :
		"/opt/components/mvp-root-transaction.bpf.o";
	const char *mutant = argc > 2 ? argv[2] :
		"/opt/components/mvp-root-unlocked-mutant.bpf.o";
	struct concurrent_counts canonical_counts;
	struct concurrent_counts mutant_counts;
	struct root_image image;
	uint64_t race_epoch = 0;
	uint32_t canonical_map_id;
	uint32_t canonical_reader_id;
	uint32_t canonical_writer_id;

	libbpf_set_print(libbpf_log);
	if (load_image(canonical, &image)) {
		perror("load canonical MVP root transaction");
		return 1;
	}
	canonical_map_id = image.map_id;
	canonical_reader_id = image.reader_id;
	canonical_writer_id = image.writer_id;
	if (authority_amplification_test(&image) ||
	    writer_serialization_test(&image, &race_epoch) ||
	    reader_publication_test(&image, 0, &canonical_counts)) {
		perror("canonical MVP root transaction oracle");
		return 1;
	}
	if (close_and_check_retired(&image)) {
		perror("canonical MVP root BPF ID retirement");
		return 1;
	}
	if (load_image(mutant, &image)) {
		perror("load unlocked MVP root mutant");
		return 1;
	}
	if (reader_publication_test(&image, 1, &mutant_counts)) {
		perror("unlocked MVP root mixed-state engagement oracle");
		return 1;
	}
	if (close_and_check_retired(&image)) {
		perror("mutant MVP root BPF ID retirement");
		return 1;
	}
	printf("EBPFOS_MVP_ROOT_AUTHORITY_PASS request_ceiling=REJECT "
	       "active_staged_union=ENFORCED test_staged_grant=1 "
	       "admission_binding=NOT_IMPLEMENTED grant=BURNED active_epoch=40\n");
	printf("EBPFOS_MVP_ROOT_WRITER_SERIALIZATION_PASS races=%u participants=2 "
	       "success_per_epoch=1 reject_per_epoch=1 last_epoch=%llu "
	       "primitive=bpf-spin-lock epoch_compare=LOCKED\n",
	       ROOT_WRITER_RACES, (unsigned long long)race_epoch);
	printf("EBPFOS_MVP_ROOT_READER_ATOMIC_PASS readers=%u pre=%u post=%u "
	       "engaged=%u mixed=%u lock=bpf-spin-lock\n",
	       ROOT_READER_THREADS, atomic_load(&canonical_counts.pre),
	       atomic_load(&canonical_counts.post),
	       atomic_load(&canonical_counts.engaged),
	       atomic_load(&canonical_counts.mixed));
	printf("EBPFOS_MVP_ROOT_MIXED_MUTANT_PASS readers=%u mixed=%u "
	       "unsafe_image=REJECTED_AS_PUBLICATION\n", ROOT_READER_THREADS,
	       atomic_load(&mutant_counts.mixed));
	printf("EBPFOS_MVP_ROOT_REGISTRY_PASS writer_bpf_id=%u reader_bpf_id=%u "
	       "map_bpf_id=%u ids_retired=3 role_artifacts_admitted=0 "
	       "role_upgrade=0 hardware_root_claim=NOT_MADE roles_closed=0\n",
	       canonical_writer_id, canonical_reader_id, canonical_map_id);
	return 0;
}
