/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef _LINUX_BIO_LEASE_H
#define _LINUX_BIO_LEASE_H
/* The request lease of one bio, held outside the bio because the object has
 * no spare field and its slab storage carries a caller-owned front_pad.
 * The entry is keyed by the bio pointer and removed at bio_uninit(), the one
 * point every bio passes through before its storage returns.
 */
struct bio;
struct bio_lease;

struct bio_lease *bio_lease_get(struct bio *bio);
void bio_lease_put(struct bio *bio);
void bio_lease_read(struct bio *bio, u64 *deadline_ns, u64 *request_id);

#endif /* _LINUX_BIO_LEASE_H */
