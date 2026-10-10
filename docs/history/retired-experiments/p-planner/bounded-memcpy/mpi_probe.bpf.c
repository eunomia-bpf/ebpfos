// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
typedef unsigned int u32;
typedef unsigned long long u64;
typedef unsigned char u8;

struct mpi {
	int alloced, nlimbs, nbits, sign;
	u32 flags;
	u64 *d;
};

struct request {
	u64 limb;
	u32 capacity;
	u32 expected_size;
	u32 expected_rc;
	u32 expected_sign;
	u8 expected[8];
};

extern int mpi_read_buffer(struct mpi *a, u8 *buf, u32 capacity,
			   u32 *nbytes, int *sign);

SEC("syscall/mpi_read_probe")
int mpi_read_probe(struct request *request)
{
	u64 limb = request->limb;
	u8 output[8] = {0xa5, 0xa5, 0xa5, 0xa5,
			0xa5, 0xa5, 0xa5, 0xa5};
	struct mpi number = {.alloced = 1, .nlimbs = 1,
		.sign = 1, .d = &limb};
	u32 nbytes = 0;
	int sign = 0;
	int rc = mpi_read_buffer(&number, output, request->capacity,
				 &nbytes, &sign);

	if (rc != (int)request->expected_rc)
		return 1;
	if (nbytes != request->expected_size || sign != (int)request->expected_sign)
		return 2;
	for (int i = 0; i < 8; i++)
		if (output[i] != request->expected[i])
			return 3;
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
