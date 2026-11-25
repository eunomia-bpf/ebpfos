// SPDX-License-Identifier: GPL-2.0-only
/* The per-bio population adapter the W2 layout verdict asks for.
 *
 * A bio has no spare field to hold its lease, and its allocation is a slab
 * object with a caller-owned front_pad, so the lease lives in a small
 * pointer-keyed table instead: one entry per live bio, created at first use and
 * removed when the bio is uninitialised. The epoch transaction only reads and
 * writes entries of bios that are already live and stopped.
 *
 * The removal site is bio_uninit(): every bio passes through it before its
 * storage is returned (bio_free, the percpu cache and the explicit
 * bio_init/bio_uninit users all call it), so a key can never outlive its bio
 * and a reallocated bio cannot inherit a stale entry.
 *
 * Enablement: CONFIG_LINK_MIGRATION lays this file out against the running
 * BTF; without it every function is a stub and nothing allocates.
 */
#include <linux/bio.h>
#include <linux/blk_types.h>
#include <linux/slab.h>
#include <linux/xarray.h>
#include <linux/export.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>
#include <linux/bio-lease.h>
#include "epoch_snapshot.h"

/* Upper bound of live bios in one stopped migration transaction. */
#define RT_EPOCH_BIO_CAPACITY 4096

#ifdef CONFIG_LINK_MIGRATION

#define BIO_LEASE_BYTES 16

struct bio_lease {
	struct bio *bio;
	u64 deadline_ns;
	u64 request_id;
};

static DEFINE_XARRAY_ALLOC(bio_leases);
static DEFINE_SPINLOCK(bio_lease_lock);

static void *bio_lease_targets[RT_EPOCH_BIO_CAPACITY];
static unsigned char bio_lease_backup[RT_EPOCH_BIO_CAPACITY * BIO_LEASE_BYTES];
static struct rt_epoch_snapshot bio_lease_snapshot = {
	.targets = bio_lease_targets,
	.backup = bio_lease_backup,
	.capacity = RT_EPOCH_BIO_CAPACITY,
	.record_bytes = BIO_LEASE_BYTES,
};

/* The record the epoch converts is the two fields, not the wrapper. */
static void *bio_lease_fields(struct bio_lease *lease)
{
	return &lease->deadline_ns;
}

/* First use: give this bio a lease entry, or return the existing one. */
struct bio_lease *bio_lease_get(struct bio *bio)
{
	unsigned long index = (unsigned long)bio;
	struct bio_lease *lease;

	xa_lock(&bio_leases);
	lease = xa_load(&bio_leases, index);
	if (!lease) {
		lease = kzalloc(sizeof(*lease), GFP_ATOMIC);
		if (lease) {
			lease->bio = bio;
			if (xa_err(xa_store(&bio_leases, index, lease, GFP_ATOMIC)))
				lease = NULL;
		}
	}
	xa_unlock(&bio_leases);
	return lease;
}

/* Removal: the bio is going away, so its entry must not outlive it. */
void bio_lease_put(struct bio *bio)
{
	unsigned long index = (unsigned long)bio;
	struct bio_lease *lease;

	xa_lock(&bio_leases);
	lease = xa_erase(&bio_leases, index);
	xa_unlock(&bio_leases);
	kfree(lease);
}

/* Read the current lease of a bio, or zero when it has none. */
void bio_lease_read(struct bio *bio, u64 *deadline_ns, u64 *request_id)
{
	unsigned long index = (unsigned long)bio;
	struct bio_lease *lease;

	*deadline_ns = 0;
	*request_id = 0;
	xa_lock(&bio_leases);
	lease = xa_load(&bio_leases, index);
	if (lease) {
		*deadline_ns = lease->deadline_ns;
		*request_id = lease->request_id;
	}
	xa_unlock(&bio_leases);
}

static int prepare(void *buffer, unsigned int bytes)
{
	struct bio_lease *lease;
	unsigned long index;
	int error = 0;

	error = rt_epoch_snapshot_begin(&bio_lease_snapshot, buffer, bytes);
	if (error)
		return error;
	/* Every live bio entry, in one stopped transaction. */
	xa_lock(&bio_leases);
	xa_for_each(&bio_leases, index, lease) {
		error = rt_epoch_snapshot_add(&bio_lease_snapshot, buffer,
					      bio_lease_fields(lease));
		if (error)
			break;
	}
	xa_unlock(&bio_leases);
	if (error)
		return error;
	rt_epoch_snapshot_finish(&bio_lease_snapshot, buffer);
	return 0;
}

static int commit(const void *buffer, unsigned int bytes, unsigned int reverse)
{
	const struct rt_epoch_population_header *frame = buffer;
	unsigned int i;

	if (reverse > 1)
		return -EINVAL;
	if (!bio_lease_snapshot.ready || frame->count != bio_lease_snapshot.count)
		return -EINVAL;
	for (i = 0; i < bio_lease_snapshot.count; ++i)
		rt_epoch_snapshot_write(&bio_lease_snapshot,
					 bio_lease_snapshot.targets[i],
					 rt_epoch_const_records(buffer) + i * BIO_LEASE_BYTES);
	return rt_epoch_snapshot_commit(&bio_lease_snapshot, buffer, bytes);
}

static int restore(void)
{
	if (bio_lease_snapshot.ready)
		rt_epoch_snapshot_restore(&bio_lease_snapshot);
	return 0;
}

__bpf_kfunc_start_defs();
__bpf_kfunc int bpf_bio_lease_prepare(void *buffer, unsigned int bytes)
{
	return prepare(buffer, bytes);
}
__bpf_kfunc int bpf_bio_lease_commit(const void *buffer, unsigned int bytes,
				     unsigned int reverse)
{
	return commit(buffer, bytes, reverse);
}
__bpf_kfunc int bpf_bio_lease_restore(void)
{
	return restore();
}
__bpf_kfunc_end_defs();

BTF_KFUNCS_START(bio_lease_kfunc_ids)
BTF_ID_FLAGS(func, bpf_bio_lease_prepare)
BTF_ID_FLAGS(func, bpf_bio_lease_commit)
BTF_ID_FLAGS(func, bpf_bio_lease_restore)
BTF_KFUNCS_END(bio_lease_kfunc_ids)

static const struct btf_kfunc_id_set bio_lease_kfunc_set = {
	.owner = THIS_MODULE,
	.set = &bio_lease_kfunc_ids,
};

static int __init bio_lease_epoch_init(void)
{
	return register_btf_kfunc_id_set(BPF_PROG_TYPE_UNSPEC, &bio_lease_kfunc_set);
}
late_initcall(bio_lease_epoch_init);

#else /* CONFIG_LINK_MIGRATION */

struct bio_lease *bio_lease_get(struct bio *bio)
{
	return NULL;
}
void bio_lease_put(struct bio *bio) {}
void bio_lease_read(struct bio *bio, u64 *deadline_ns, u64 *request_id)
{
	*deadline_ns = 0;
	*request_id = 0;
}

#endif /* CONFIG_LINK_MIGRATION */