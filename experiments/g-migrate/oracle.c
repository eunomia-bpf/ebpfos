// SPDX-License-Identifier: GPL-2.0
#include <linux/eventfd.h>
#include <linux/fdtable.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/ioctl.h>
#include <linux/kernel.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/pipe_fs_i.h>
#include <linux/slab.h>
#include <linux/spinlock.h>
#include "graph.h"
#include "generated.h"

#define G_EVENTFD _IO('g', 1)
#define G_PIPE _IO('g', 2)
#define G_EVENTFD_FAULT _IO('g', 3)
#define G_PIPE_FAULT _IO('g', 4)
#define ARENA_BYTES 65536
extern int g_test_brd(void);

struct handles {
	void *values[128];
	unsigned int count;
	unsigned int allocations, fail_at;
};

static unsigned long long to_handle(const void *p, void *opaque)
{
	struct handles *h = opaque;
	unsigned int i;
	for (i = 0; i < h->count; i++)
		if (h->values[i] == p) return i + 1;
	if (h->count == ARRAY_SIZE(h->values)) return 0;
	h->values[h->count++] = (void *)p;
	return h->count;
}

static void *from_handle(unsigned long long id, void *opaque)
{
	struct handles *h = opaque;
	return id && id <= h->count ? h->values[id - 1] : NULL;
}

static void *g_alloc(unsigned int size, void *opaque)
{
	struct handles *h = opaque;

	if (++h->allocations == h->fail_at)
		return NULL;
	return kzalloc(size, GFP_KERNEL);
}

static void g_release(void *p, void *opaque)
{
	kfree(p);
}

static void g_init_lock(void *p, const char *name, void *opaque)
{
	if (strstr(name, "mutex")) mutex_init((struct mutex *)p);
	else spin_lock_init((spinlock_t *)p);
}

static int equal(const struct gm_type *type, const void *native,
		 const void *clone)
{
	unsigned int i;
	for (i = 0; i < type->nfields; i++) {
		const struct gm_field *f = &type->fields[i];
		const unsigned char *a = native + f->offset;
		const unsigned char *b = clone + f->offset;
		unsigned int j, count = 1;
		if (f->kind == GM_SCALAR || f->kind == GM_FOREIGN) {
			if (memcmp(a, b, f->size)) return -EINVAL;
		} else if (f->kind == GM_OWNED) {
			const void *aa = *(void *const *)a;
			const void *bb = *(void *const *)b;
			if (!!aa != !!bb) return -EINVAL;
			if (!aa) continue;
			if (f->count_size)
				memcpy(&count, (const unsigned char *)native +
				       f->count_offset, f->count_size);
			for (j = 0; j < count; j++) {
				const struct gm_type *child = &gm_types[f->child];
				if (equal(child, (const unsigned char *)aa + j * child->size,
					  (const unsigned char *)bb + j * child->size))
					return -EINVAL;
			}
		}
	}
	return 0;
}

static int round_trip(unsigned int type_id, const void *native, bool fault)
{
	struct handles *handles;
	struct gm_arena arena = {};
	struct gm_ops ops = {
		.to_handle = to_handle, .from_handle = from_handle,
		.alloc = g_alloc, .release = g_release, .init_lock = g_init_lock,
	};
	void *clone = NULL;
	unsigned int root_offset = 0;
	int rc;

	handles = kzalloc(sizeof(*handles), GFP_KERNEL);
	arena.base = kzalloc(ARENA_BYTES, GFP_KERNEL);
	if (!handles || !arena.base) { rc = -ENOMEM; goto out; }
	arena.capacity = ARENA_BYTES;
	arena.origin = type_id ? 8192 : 4096;
	ops.opaque = handles;
	if (type_id == 0) {
		unsigned long flags;
		spinlock_t *lock = (void *)((unsigned char *)native +
					  gm_types[0].fields[1].offset);
		spin_lock_irqsave(lock, flags);
		rc = gm_export(gm_types, GM_NTYPES, type_id, native,
			       &arena, &ops, &root_offset);
		spin_unlock_irqrestore(lock, flags);
	} else {
		rc = gm_export(gm_types, GM_NTYPES, type_id, native,
			       &arena, &ops, &root_offset);
	}
	if (rc) goto out;
	if (fault)
		handles->fail_at = type_id ? 2 : 1;
	rc = gm_import(gm_types, GM_NTYPES, type_id, &arena,
		       root_offset, &ops, &clone);
	if (fault) {
		pr_info("G_IMPORT_FAULT type=%s arena_bytes=%u error=%d allocations=%u\n",
			gm_types[type_id].name, arena.used, rc,
			handles->allocations);
		rc = rc == -ENOMEM ? -EIO : -EPROTO;
		goto out;
	}
	if (rc) goto out;
	rc = equal(&gm_types[type_id], native, clone);
	pr_info("G_MIGRATE type=%s arena_bytes=%u origin=%u root=%u foreign_handles=%u equal=%d\n",
		gm_types[type_id].name, arena.used, arena.origin,
		root_offset, handles->count, !rc);
out:
	gm_free_import(gm_types, GM_NTYPES, type_id, clone, &ops);
	kfree(arena.base);
	kfree(handles);
	return rc;
}

static long g_ioctl(struct file *control, unsigned int cmd, unsigned long arg)
{
	struct file *file;
	void *native;
	int rc;
	if (cmd == G_EVENTFD || cmd == G_EVENTFD_FAULT) {
		file = fget((int)arg);
		if (!file) return -EBADF;
		if (strcmp(file->f_path.dentry->d_name.name, "[eventfd]")) {
			fput(file);
			return -EINVAL;
		}
		native = file->private_data;
		/* Generated BTF offset of wqh.lock is checked by the schema. */
		if (gm_types[0].fields[1].offset != 8) { fput(file); return -EINVAL; }
		rc = round_trip(0, native, cmd == G_EVENTFD_FAULT);
		fput(file);
		return rc;
	}
	if (cmd != G_PIPE && cmd != G_PIPE_FAULT) return -ENOTTY;
	file = fget((int)arg);
	if (!file) return -EBADF;
	if (!S_ISFIFO(file_inode(file)->i_mode) || !file->private_data) {
		fput(file);
		return -EINVAL;
	}
	native = file->private_data;
	mutex_lock(&((struct pipe_inode_info *)native)->mutex);
	rc = round_trip(1, native, cmd == G_PIPE_FAULT);
	mutex_unlock(&((struct pipe_inode_info *)native)->mutex);
	fput(file);
	return rc;
}

static const struct file_operations g_fops = {
	.owner = THIS_MODULE,
	.unlocked_ioctl = g_ioctl,
};
static struct miscdevice g_device = {
	.minor = MISC_DYNAMIC_MINOR, .name = "g-migrate", .fops = &g_fops,
};
static int __init g_init(void)
{
	int rc = g_test_brd();
	if (rc) return rc;
	return misc_register(&g_device);
}
static void __exit g_exit(void) { misc_deregister(&g_device); }
module_init(g_init);
module_exit(g_exit);
MODULE_LICENSE("GPL");
