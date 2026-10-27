// SPDX-License-Identifier: GPL-2.0-only
#include "component_version.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

struct member {
 char *name, *target;
 struct bpf_program *program;
 int fd, entry;
 char *log;
};
struct rt_component_version {
 struct bpf_object_skeleton *skeleton;
 struct bpf_object *object;
 void *data;
 struct member *members;
 size_t count, entry_count;
};
static pthread_once_t handlers_once = PTHREAD_ONCE_INIT;
static int handler_error;
static void handlers(void)
{
 int id = libbpf_register_prog_handler("component/", BPF_PROG_TYPE_TRACING,
                                       BPF_TRACE_REPLACE, NULL);
 if (id < 0) {handler_error = id;return;}
 id = libbpf_register_prog_handler("component.native/", BPF_PROG_TYPE_NATIVE,
                                   BPF_TRACE_ENTRY, NULL);
 handler_error = id < 0 ? id : 0;
}
static int compare_member(const void *left, const void *right)
{ return strcmp(((const struct member *)left)->name, ((const struct member *)right)->name); }
static struct member *find_member(struct rt_component_version *version, const char *name)
{
 struct member key = {.name = (char *)name};
 return bsearch(&key, version->members, version->count, sizeof(key), compare_member);
}
void rt_component_version_close(struct rt_component_version *version)
{
 if (!version) return;
 if (version->skeleton) bpf_object__destroy_skeleton(version->skeleton);
 for (size_t i = 0; i < version->count; ++i) {
  if (!version->skeleton && version->members[i].fd >= 0) close(version->members[i].fd);
  free(version->members[i].name);free(version->members[i].target);free(version->members[i].log);
 }
 free(version->data);free(version->members);free(version);
}
static int allocate(const char *const *members, size_t count,
                    const char *const *entries, size_t entry_count,
                    struct rt_component_version **out)
{
 if (!count || !entry_count || entry_count > count || count > UINT32_MAX) return -EINVAL;
 struct rt_component_version *v = calloc(1, sizeof(*v));
 if (!v) return -ENOMEM;
 v->members = calloc(count, sizeof(*v->members));
 if (!v->members) {free(v);return -ENOMEM;}
 v->count = count;
 for (size_t i = 0; i < count; ++i) v->members[i].fd = -1;
 for (size_t i = 0; i < count; ++i) {
  v->members[i].name = strdup(members[i]);
  if (!v->members[i].name) {rt_component_version_close(v);return -ENOMEM;}
 }
 qsort(v->members, count, sizeof(*v->members), compare_member);
 for (size_t i = 1; i < count; ++i)
  if (!strcmp(v->members[i-1].name, v->members[i].name)) {rt_component_version_close(v);return -EEXIST;}
 for (size_t i = 0; i < entry_count; ++i) {
  struct member *member = find_member(v, entries[i]);
  if (!member || member->entry) {rt_component_version_close(v);return -EINVAL;}
  member->entry = 1;
 }
 v->entry_count = entry_count;*out = v;return 0;
}
int rt_component_version_open(const char *path, const char *const *members, size_t count,
                             const char *const *entries, size_t entry_count,
                             struct rt_component_version **out)
{
 struct rt_component_version *v;struct stat status;struct bpf_program *program;
 int error, fd;
 *out = NULL;pthread_once(&handlers_once, handlers);
 if (handler_error) return handler_error;
 error = allocate(members,count,entries,entry_count,&v);if (error) return error;
 fd = open(path,O_RDONLY);if (fd < 0) {error = -errno;goto fail;}
 if (fstat(fd,&status)) {error = -errno;close(fd);goto fail;}
 v->data = malloc(status.st_size);
 if (!v->data) {error = -ENOMEM;close(fd);goto fail;}
 size_t offset = 0;
 while (offset < (size_t)status.st_size) {
  ssize_t n = read(fd,(char *)v->data+offset,status.st_size-offset);
  if (n < 0 && errno == EINTR) continue;
  if (n <= 0) {error = n < 0 ? -errno : -EIO;close(fd);goto fail;}
  offset += n;
 }
 close(fd);
 v->skeleton = calloc(1,sizeof(*v->skeleton));
 if (!v->skeleton) {error = -ENOMEM;goto fail;}
 v->skeleton->sz = sizeof(*v->skeleton);v->skeleton->name = "component";
 v->skeleton->data = v->data;v->skeleton->data_sz = status.st_size;v->skeleton->obj = &v->object;
 error = bpf_object__open_skeleton(v->skeleton,NULL);if (error) goto fail;
 bpf_object__for_each_program(program,v->object) {
  const char *section = bpf_program__section_name(program);
  struct member *member;const char *target;int native = !strncmp(section,"component.native/",17);
  if (native) {
   const char *split = strchr(section+17,'/');
   if (!split || split == section+17 || !split[1]) {error = -EINVAL;goto fail;}
   char *name = strndup(section+17,split-(section+17));
   if (!name) {error = -ENOMEM;goto fail;}
   member = find_member(v,name);free(name);target = split+1;
  } else {
   if (strncmp(section,"component/",10)) {error = -EPROTO;goto fail;}
   member = find_member(v,section+10);target = section+10;
  }
  if (!member) {error = -E2BIG;goto fail;}
  if (member->program) {error = -EEXIST;goto fail;}
  member->target = strdup(target);if (!member->target) {error = -ENOMEM;goto fail;}
  member->program = program;
  if (!native) bpf_program__set_flags(program,bpf_program__flags(program)|BPF_F_EBPFOS_COMPONENT);
 }
 for (size_t i = 0; i < count; ++i)
  if (!v->members[i].program) {error = -ENOENT;goto fail;}
 *out = v;return 0;
fail:
 rt_component_version_close(v);return error;
}
static int pin_path(char *buffer, size_t size, const char *directory, size_t index)
{ return snprintf(buffer,size,"%s/%zu",directory,index) >= (int)size ? -ENAMETOOLONG : 0; }
int rt_component_version_reopen(const char *directory, const char *const *members, size_t count,
                               const char *const *entries, size_t entry_count,
                               struct rt_component_version **out)
{
 struct rt_component_version *v;char path[PATH_MAX];*out = NULL;
 int error = allocate(members,count,entries,entry_count,&v);if (error) return error;
 for (size_t i = 0; i < count; ++i) {
  error = pin_path(path,sizeof(path),directory,i);if (error) goto fail;
  v->members[i].fd = bpf_obj_get(path);
  if (v->members[i].fd < 0) {error = v->members[i].fd;goto fail;}
 }
 *out = v;return 0;
fail:
 rt_component_version_close(v);return error;
}
int rt_component_version_load(struct rt_component_version *v, const char *logs)
{
 int error;char path[PATH_MAX];
 if (!v->skeleton) return -EINVAL;
 for (size_t i = 0; i < v->count; ++i) {
  error = bpf_program__set_attach_target(v->members[i].program,0,v->members[i].target);
  if (error) return error;
 }
 if (logs) {
  if (mkdir(logs,0700) && errno != EEXIST) return -errno;
  for (size_t i = 0; i < v->count; ++i) {
   v->members[i].log = calloc(65536,1);if (!v->members[i].log) return -ENOMEM;
   bpf_program__set_log_buf(v->members[i].program,v->members[i].log,65536);
   bpf_program__set_log_level(v->members[i].program,2);
  }
 }
 error = bpf_object__load_skeleton(v->skeleton);
 for (size_t i = 0; i < v->count; ++i) {
  if (!error) v->members[i].fd = bpf_program__fd(v->members[i].program);
  if (logs && !pin_path(path,sizeof(path),logs,i)) {
   FILE *file = fopen(path,"w");
   if (file) {fwrite(v->members[i].log,1,strlen(v->members[i].log),file);fclose(file);}
  }
 }
 return error;
}
int rt_component_version_pin(struct rt_component_version *v, const char *directory)
{
 char path[PATH_MAX];size_t i;int error;
 if (mkdir(directory,0700)) return -errno;
 for (i = 0; i < v->count; ++i) {
  error = pin_path(path,sizeof(path),directory,i);if (error) break;
  error = bpf_obj_pin(v->members[i].fd,path);if (error) break;
 }
 if (i == v->count) return 0;
 while (i) {--i;if (!pin_path(path,sizeof(path),directory,i)) unlink(path);}
 rmdir(directory);return error;
}
int rt_component_version_unpin(struct rt_component_version *v, const char *directory)
{
 char path[PATH_MAX];int error;
 for (size_t i = 0; i < v->count; ++i) {
  error = pin_path(path,sizeof(path),directory,i);if (error) return error;
  if (unlink(path)) return -errno;
 }
 return rmdir(directory) ? -errno : 0;
}
size_t rt_component_version_count(const struct rt_component_version *v) {return v->count;}
const char *rt_component_version_member(const struct rt_component_version *v, size_t i)
{return i < v->count ? v->members[i].name : NULL;}
int rt_component_version_program(const struct rt_component_version *v, size_t i)
{return i < v->count ? v->members[i].fd : -EINVAL;}
static int entry_programs(const struct rt_component_version *v, int **out)
{
 int *programs = calloc(v->entry_count,sizeof(*programs));size_t n = 0;
 if (!programs) return -ENOMEM;
 for (size_t i = 0; i < v->count; ++i) if (v->members[i].entry) programs[n++] = v->members[i].fd;
 *out = programs;return 0;
}
static int create_link(struct rt_component_version *v, const char *module, int cgroup)
{
 struct btf *base = btf__load_vmlinux_btf(), *types = NULL;
 uint32_t *targets = NULL, id = 0;int btffd = 0, *programs = NULL, error;
 error = libbpf_get_error(base);if (error) return error;
 if (module) {
  btffd = -1;
  while (!bpf_btf_get_next_id(id,&id)) {
   struct bpf_btf_info info = {};char name[256] = {};uint32_t size = sizeof(info);
   int fd = bpf_btf_get_fd_by_id(id);if (fd < 0) continue;
   info.name = (uintptr_t)name;info.name_len = sizeof(name);
   if (!bpf_btf_get_info_by_fd(fd,&info,&size) && info.kernel_btf && !strcmp(name,module)) {btffd = fd;break;}
   close(fd);
  }
  if (btffd < 0) {error = -ENOENT;goto done;}
  types = btf__load_from_kernel_by_id_split(id,base);
  error = libbpf_get_error(types);if (error) {types = NULL;goto done;}
 }
 targets = calloc(v->entry_count,sizeof(*targets));if (!targets) {error = -ENOMEM;goto done;}
 error = entry_programs(v,&programs);if (error) goto done;
 size_t n = 0;
 for (size_t i = 0; i < v->count; ++i) if (v->members[i].entry) {
  int target = btf__find_by_name_kind(types ? types : base,v->members[i].name,BTF_KIND_FUNC);
  if (target < 0) {error = target;goto done;}targets[n++] = target;
 }
 LIBBPF_OPTS(bpf_link_create_opts, options,
  .entry.count = v->entry_count,.entry.target_btf_ids = targets,.entry.prog_fds = programs);
 error = bpf_link_create(0,cgroup >= 0 ? cgroup : btffd,
                         cgroup >= 0 ? BPF_CGROUP_ENTRY : BPF_TRACE_ENTRY,&options);
done:
 if (btffd > 0) close(btffd);btf__free(types);btf__free(base);free(targets);free(programs);return error;
}
int rt_component_version_link(struct rt_component_version *v, const char *module)
{ return create_link(v,module,-1); }
int rt_component_version_bind_cgroup(struct rt_component_version *v, const char *directory)
{
 int fd = open(directory,O_RDONLY|O_DIRECTORY|O_CLOEXEC);
 if (fd < 0) return -errno;
 int result = create_link(v,NULL,fd);close(fd);return result;
}
int rt_component_version_update(struct rt_component_version *v, int link,
                                const struct rt_component_version *expected)
{
 int *programs = NULL, *previous = NULL;
 if (expected && expected->entry_count != v->entry_count) return -EINVAL;
 int error = entry_programs(v,&programs);if (error) return error;
 if (expected) {error = entry_programs(expected,&previous);if (error) {free(programs);return error;}}
 LIBBPF_OPTS(bpf_link_update_opts, options,.flags = expected ? BPF_F_REPLACE : 0,
  .entry.count = v->entry_count,.entry.prog_fds = programs,.entry.old_prog_fds = previous);
 error = bpf_link_update(link,0,&options);free(programs);free(previous);return error;
}
int rt_component_link_open(const char *pin) {return bpf_obj_get(pin);}
int rt_component_link_pin(int link, const char *pin) {return bpf_obj_pin(link,pin);}
int rt_component_link_detach(int link) {return bpf_link_detach(link);}
int rt_component_link_info(int link, uint32_t *targets, uint32_t *programs,
                           uint32_t *count, uint64_t *revision, uint32_t *detached,
                           uint32_t *btf_object_id, uint64_t *cgroup_id)
{
 struct bpf_link_info info = {};uint32_t size = sizeof(info);
 info.entry.count = *count;info.entry.target_btf_ids = (uintptr_t)targets;info.entry.prog_ids = (uintptr_t)programs;
 int error = bpf_link_get_info_by_fd(link,&info,&size);if (error) return error;
 if (info.type != BPF_LINK_TYPE_ENTRY) return -EINVAL;
 *count = info.entry.count;*revision = info.entry.revision;*detached = info.entry.detached;
 *btf_object_id = info.entry.target_btf_obj_id;*cgroup_id = info.entry.cgroup_id;return 0;
}
int rt_component_program_info(int fd, uint32_t *id, uint32_t *type)
{
 struct bpf_prog_info info = {};uint32_t size = sizeof(info);
 int error = bpf_prog_get_info_by_fd(fd,&info,&size);if (error) return error;
 *id = info.id;*type = info.type;return 0;
}
const char *rt_component_libbpf_version(void) {return libbpf_version_string();}
const char *rt_component_program_type(uint32_t type) {return libbpf_bpf_prog_type_str(type);}
