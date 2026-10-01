// SPDX-License-Identifier: GPL-2.0
/* Synthetic brd layout test: real module BTF, real xarray/pages, no cutover. */
#include <linux/errno.h>
#include <linux/gfp.h>
#include <linux/kernel.h>
#include <linux/mm.h>
#include <linux/slab.h>
#include <linux/string.h>
#include <linux/xarray.h>
#include "graph.h"
#include "brd-generated.h"

int g_test_brd(void);

struct brd_handles { void *ptr[16]; unsigned int n; };
static unsigned long long brd_to_handle(const void *p, void *opaque)
{
	struct brd_handles *h = opaque;
	unsigned int i;
	for (i = 0; i < h->n; i++) if (h->ptr[i] == p) return i + 1;
	if (h->n == ARRAY_SIZE(h->ptr)) return 0;
	h->ptr[h->n++] = (void *)p;
	return h->n;
}
static void *brd_from_handle(unsigned long long id, void *opaque)
{
	struct brd_handles *h = opaque;
	return id && id <= h->n ? h->ptr[id - 1] : NULL;
}
static void *brd_alloc(unsigned int size, void *opaque)
{
	return kzalloc(size, GFP_KERNEL);
}
static void brd_release(void *p, void *opaque) { kfree(p); }

static int offset(const char *name)
{
	unsigned int i;
	for (i = 0; i < gm_types[0].nfields; i++)
		if (!strcmp(gm_types[0].fields[i].name, name))
			return gm_types[0].fields[i].offset;
	return -ENOENT;
}

int g_test_brd(void)
{
	struct brd_handles h = {};
	struct gm_ops ops = {.to_handle = brd_to_handle,
		.from_handle = brd_from_handle, .alloc = brd_alloc,
		.release = brd_release, .opaque = &h};
	struct gm_arena arena = {.capacity = 65536, .origin = 12288};
	unsigned char *native = NULL, *clone = NULL;
	struct xarray *xa, *copy;
	struct page *p1 = NULL, *p2 = NULL;
	unsigned int root;
	int pages_off = offset("brd_pages"), nr_off = offset("brd_nr_pages");
	int number_off = offset("brd_number"), rc = -EINVAL;
	if (pages_off < 0 || nr_off < 0 || number_off < 0) return -EINVAL;
	native = kzalloc(gm_types[0].size, GFP_KERNEL);
	arena.base = kzalloc(arena.capacity, GFP_KERNEL);
	p1 = alloc_page(GFP_KERNEL);
	p2 = alloc_page(GFP_KERNEL);
	if (!native || !arena.base || !p1 || !p2) { rc = -ENOMEM; goto out; }
	*(int *)(native + number_off) = 3;
	*(u64 *)(native + nr_off) = 2;
	xa = (void *)(native + pages_off);
	xa_init(xa);
	if (xa_err(xa_store(xa, 2, p1, GFP_KERNEL)) ||
	    xa_err(xa_store(xa, 9, p2, GFP_KERNEL))) goto out;
	rc = gm_export(gm_types, GM_NTYPES, 0, native, &arena, &ops, &root);
	if (rc) goto out;
	rc = gm_import(gm_types, GM_NTYPES, 0, &arena, root, &ops,
		       (void **)&clone);
	if (rc) goto out;
	copy = (void *)(clone + pages_off);
	if (*(int *)(clone + number_off) != 3 ||
	    *(u64 *)(clone + nr_off) != 2 ||
	    xa_load(copy, 2) != p1 || xa_load(copy, 9) != p2 ||
	    xa_load(copy, 3)) rc = -EINVAL;
	pr_info("G_MIGRATE type=brd_device synthetic=1 pages=2 arena_bytes=%u origin=%u root=%u equal=%d\n",
		arena.used, arena.origin, root, !rc);
out:
	gm_free_import(gm_types, GM_NTYPES, 0, clone, &ops);
	if (native) {
		if (p1 && p2) xa_destroy((void *)(native + pages_off));
		kfree(native);
	}
	if (p1) __free_page(p1);
	if (p2) __free_page(p2);
	kfree(arena.base);
	return rc;
}
