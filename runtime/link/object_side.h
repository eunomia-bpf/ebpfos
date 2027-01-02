/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef RT_OBJECT_SIDE_H
#define RT_OBJECT_SIDE_H

#ifdef __KERNEL__
#include <linux/errno.h>
#include <linux/livepatch.h>
#include <linux/slab.h>

/* Native first-use/lifetime adapter, not an ordinary-call accessor. The owner
 * supplies a live original object, its existing exclusion, drained operations
 * and aliases, and a complete free hook. Cache the returned pointer only after
 * success; ordinary methods use it directly. Free the side state before the
 * original allocation can be reused, after draining every cached side pointer.
 *
 * Reserve id for this adapter within the object lifetime; do not mix raw
 * klp_shadow users into that group. version names its prepared BTF layout, shared
 * only by compatible versions; the link plan retains the complete BTF hashes.
 * Neither a token nor this helper proves layout compatibility or lifetime.
 * Payload alignment is at most that of unsigned long long. Constructors and
 * destructors run under the livepatch shadow spinlock and must not sleep. A
 * failed constructor must release its own partial resources and restore any
 * original/external state it touched. Return zero or a negative Linux errno.
 * Keep their module
 * code alive until every object using it has been freed. This adapter requires
 * CONFIG_LIVEPATCH; it uses the kernel's existing table, not a new registry.
 */
typedef int (*rt_side_init_fn)(void *object, void *data, void *context);
typedef void (*rt_side_destroy_fn)(void *object, void *data);

struct rt_side_layout {
	unsigned long id;
	unsigned long long version;
	size_t bytes;
	rt_side_init_fn init;
	rt_side_destroy_fn destroy;
};

struct rt_side_storage {
	size_t bytes;
	unsigned long long version;
	rt_side_destroy_fn destroy;
	unsigned long long data[];
};

struct rt_side_construction {
	const struct rt_side_layout *layout;
	void *context;
	int error;
};

static inline int rt_side_construct(void *object, void *shadow, void *opaque)
{
	struct rt_side_storage *storage = shadow;
	struct rt_side_construction *work = opaque;
	const struct rt_side_layout *layout = work->layout;
	int error = layout->init ? layout->init(object, storage->data, work->context) : 0;

	work->error = error;
	if (error)
		return error;
	storage->bytes = layout->bytes;
	storage->version = layout->version;
	storage->destroy = layout->destroy;
	return 0;
}

static inline void rt_side_destruct(void *object, void *shadow)
{
	struct rt_side_storage *storage = shadow;

	if (storage->destroy)
		storage->destroy(object, storage->data);
}

/* out is unchanged on every failure, including a failed first construction.
 * An existing group is never resized or reinitialized by this operation.
 * A representation/meaning change needs the owned migration epoch instead.
 */
static inline int rt_side_first(void *object, const struct rt_side_layout *layout,
				gfp_t flags, void *context, void **out)
{
	struct rt_side_construction work = { .layout = layout, .context = context };
	struct rt_side_storage *storage;

	
	storage = klp_shadow_get_or_alloc(object, layout->id,
			sizeof(*storage) + layout->bytes, flags, rt_side_construct, &work);
	if (!storage)
		return work.error ? work.error : -ENOMEM;
	*out = storage->data;
	return 0;
}

static inline void rt_side_forget(void *object, unsigned long id)
{
	klp_shadow_free(object, id, rt_side_destruct);
}

struct rt_side_request {
	const struct rt_side_layout *layout;
	void *context;
};

struct rt_side_prepared {
	void *data;
	unsigned long id;
	bool created;
};

/* Prepare a complete added-field set at the same owner quiet boundary. On an
 * error, destroy newly created groups in reverse order, retain preexisting
 * groups and leave every out element unchanged. Repeated group IDs may share
 * one payload. Only after success may the owner publish these data pointers.
 * requests/out must have count live elements; constructors keep descriptors
 * and existing groups unchanged and undo their own external failure effects.
 */
static inline int rt_side_first_many(void *object,
		const struct rt_side_request *requests, size_t count, gfp_t flags,
		void **out)
{
	struct rt_side_prepared *prepared;
	size_t done;
	int error;

	if (!count)
		return 0;
	
	prepared = kcalloc(count, sizeof(*prepared), flags);
	if (!prepared)
		return -ENOMEM;
	for (done = 0; done < count; ++done) {
		const struct rt_side_layout *layout = requests[done].layout;

		prepared[done].id = layout->id;
		prepared[done].created = !klp_shadow_get(object, layout->id);
		error = rt_side_first(object, layout, flags, requests[done].context,
				&prepared[done].data);
		if (error)
			goto undo;
	}
	for (done = 0; done < count; ++done)
		out[done] = prepared[done].data;
	kfree(prepared);
	return 0;
undo:
	while (done) {
		--done;
		if (prepared[done].created)
			rt_side_forget(object, prepared[done].id);
	}
	kfree(prepared);
	return error;
}

#else

#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/vfs.h>
#include <sys/mount.h>
#include <linux/magic.h>

/* Long names survive in the map's BTF even when the kernel map name is
 * truncated. The compiler's value holds its original pointer followed only
 * by added fields. No Native object data is copied into this table. */
static inline int rt_side_object_map(const char *name)
{ return name&&!strncmp(name,"__side_objects_",15); }

static inline int rt_side_map_matches(const char *name,const struct btf *types,
                                      uint32_t value_id)
{
 const struct btf_type *value=types?btf__type_by_id(types,value_id):NULL;
 if(!value)return 0;
 const char *label=btf__name_by_offset(types,value->name_off);
 if(btf_is_datasec(value))return label&&!strcmp(label,name);
 return rt_side_object_map(name)&&btf_is_struct(value)&&label&&
  !strncmp(label,"__side_",7)&&!strcmp(label+7,name+15);
}

static inline int rt_side_maps_prepare(struct bpf_object *object)
{
 struct bpf_map *map;const struct btf *types=bpf_object__btf(object);
 int mounted=0;
 bpf_object__for_each_map(map,object) {
  if(!rt_side_object_map(bpf_map__name(map)))continue;
  if(!mounted) {
   struct statfs state;
   if(statfs("/sys/fs/bpf",&state)||state.f_type!=BPF_FS_MAGIC) {
    if(mkdir("/sys/fs/bpf",0755)&&errno!=EEXIST)return -errno;
    if(mount("bpf","/sys/fs/bpf","bpf",0,NULL))return -errno;
   }
   mounted=1;
  }
  if(bpf_map__max_entries(map))continue;
  const struct btf_type *value=btf__type_by_id(types,bpf_map__btf_value_type_id(map));
  long bytes=-EINVAL;
  if(value&&btf_is_struct(value))for(unsigned i=0;i<btf_vlen(value);++i) {
   const struct btf_member *member=btf_members(value)+i;
   const char *name=btf__name_by_offset(types,member->name_off);
   if(!name||strcmp(name,"original"))continue;
   int id=btf__resolve_type(types,member->type);
   const struct btf_type *pointer=id>0?btf__type_by_id(types,id):NULL;
   if(pointer&&btf_is_ptr(pointer))bytes=btf__resolve_size(types,pointer->type);
  }
  if(bytes<=0)return bytes?bytes:-EINVAL;
  long pages=sysconf(_SC_PHYS_PAGES),page_size=sysconf(_SC_PAGESIZE);
  if(pages<0||page_size<0)return errno?-errno:-EINVAL;
  uint64_t entries=(uint64_t)pages*(uint64_t)page_size/(uint64_t)bytes;
  int error=bpf_map__set_max_entries(map,entries>UINT32_MAX?UINT32_MAX:(entries?entries:1));
  if(error)return error;
 }
 return 0;
}

static inline int rt_side_object_maps_reuse(struct bpf_object *next,struct bpf_object *previous)
{
 struct bpf_map *map;
 bpf_object__for_each_map(map,next) {
  const char *name=bpf_map__name(map);if(!rt_side_object_map(name))continue;
  struct bpf_map *old=bpf_object__find_map_by_name(previous,name);
  if(!old||bpf_map__fd(old)<0)continue;
  int error=bpf_map__reuse_fd(map,bpf_map__fd(old));if(error)return error;
 }
 return 0;
}

#endif /* __KERNEL__ */
#endif
