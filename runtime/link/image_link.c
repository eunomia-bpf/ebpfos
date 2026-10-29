// SPDX-License-Identifier: GPL-2.0-only
/* Load the complete prepared set, publish one entry link, run, then restore.
 * No per-call dispatch or accounting is installed. Trusted frame records are
 * compiler inputs, not verifier proofs. Source/component checks precede this.
 */
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "entry_bpf.h"

struct frame { char *name; uint32_t size; };
struct object {
 char *path, *frames_path;
 struct bpf_object *bpf;
 struct frame *frames;
 size_t nframes;
 int *handlers;
 size_t nhandlers;
 struct object *next;
};
struct entry {
 struct object *object;
 char *program, *target;
 unsigned tier;
 uint32_t target_id;
 int fd;
 uint32_t *sizes;
};
static struct object *objects;
static struct entry *entries;
static size_t count;
static int source_fd;

static bool reserve_file_descriptors(struct rlimit *original)
{
 if (getrlimit(RLIMIT_NOFILE, original)) return false;
 struct rlimit limit = *original;
 limit.rlim_cur = limit.rlim_max;
 FILE *file = fopen("/proc/sys/fs/nr_open", "re");
 unsigned long long ceiling;
 if (file) {
  if (fscanf(file, "%llu", &ceiling) == 1 && ceiling > limit.rlim_cur) {
   limit.rlim_cur = ceiling;limit.rlim_max = ceiling;
  }
  fclose(file);
 }
 if (setrlimit(RLIMIT_NOFILE, &limit)) {
  limit = *original;limit.rlim_cur = limit.rlim_max;
  (void)setrlimit(RLIMIT_NOFILE, &limit);
 }
 return true;
}

static int prepare_program(struct bpf_program *program,
                           struct bpf_prog_load_opts *opts, long cookie)
{
 struct object *object = (void *)cookie;
 struct entry *entry = NULL;
 for (size_t i = 0; i < count; ++i)
  if (entries[i].object == object && !strcmp(entries[i].program, bpf_program__name(program)))
   entry = &entries[i];
 if (!entry) return -ENOENT;
 if (entry->target_id) {
  opts->attach_btf_id = entry->target_id;
  opts->attach_btf_obj_fd = source_fd;
 }
 if (entry->tier != BPF_PROG_TIER_TRUSTED) return 0;
 if (!opts->func_info_cnt || opts->func_info_rec_size < sizeof(struct bpf_func_info))
  return -EINVAL;
 free(entry->sizes);
 entry->sizes = calloc(opts->func_info_cnt, sizeof(*entry->sizes));
 if (!entry->sizes) return -ENOMEM;
 for (uint32_t i = 0; i < opts->func_info_cnt; ++i) {
  const struct bpf_func_info *info = (const void *)((const char *)opts->func_info + i * opts->func_info_rec_size);
  const struct btf_type *type = btf__type_by_id(bpf_object__btf(object->bpf), info->type_id);
  if (!type || !btf_is_func(type)) return -EINVAL;
  const char *name = btf__name_by_offset(bpf_object__btf(object->bpf), type->name_off);
  size_t j;
  for (j = 0; j < object->nframes; ++j)
   if (!strcmp(name, object->frames[j].name)) break;
  if (j == object->nframes) {
   fprintf(stderr, "%s: no compiler stack size for %s\n", object->path, name);
   return -ENOENT;
  }
  entry->sizes[i] = object->frames[j].size;
 }
 opts->trusted_stack_sizes = entry->sizes;
 opts->trusted_stack_size_cnt = opts->func_info_cnt;
 return 0;
}

static int read_frames(struct object *object)
{
 if (!strcmp(object->frames_path, "-")) return 0;
 FILE *file = fopen(object->frames_path, "r");
 if (!file) return -errno;
 char *line = NULL;size_t length = 0;int rc = 0;
 while (getline(&line, &length, file) >= 0) {
  char *tab = strchr(line, '\t'), *end;
  if (!tab) {rc = -EINVAL;break;}
  *tab++ = 0;errno = 0;
  unsigned long size = strtoul(tab, &end, 10);
  if (!*line || errno || end == tab || size > UINT32_MAX ||
      (*end && strcmp(end, "\n"))) {rc = -EINVAL;break;}
  for (size_t i = 0; i < object->nframes; ++i)
   if (!strcmp(line, object->frames[i].name)) {rc = -EINVAL;break;}
  if (rc) break;
  struct frame *frames = reallocarray(object->frames, object->nframes + 1, sizeof(*frames));
  if (!frames) {rc = -ENOMEM;break;}
  object->frames = frames;
  char *name = strdup(line);
  if (!name) {rc = -ENOMEM;break;}
  object->frames[object->nframes++] = (struct frame){name, size};
 }
 if (ferror(file)) rc = -EIO;
 free(line);fclose(file);return rc;
}

static int read_plan(const char *path)
{
 FILE *file = fopen(path, "r");
 if (!file) return -errno;
 char *line = NULL;size_t length = 0;int rc = 0;
 while (getline(&line, &length, file) >= 0) {
  char *cursor = line, *field[5];
  line[strcspn(line, "\r\n")] = 0;
  for (size_t i = 0; i < 5; ++i) field[i] = strsep(&cursor, "\t");
  uint32_t target_id = 0;
  if (cursor) {
   char *end;errno = 0;
   unsigned long value = strtoul(cursor, &end, 10);
   if (errno || end == cursor || *end || !value || value > UINT32_MAX) {rc = -EINVAL;break;}
   target_id = value;
  }
  for (size_t i = 0; i < 5; ++i)
   if (!field[i] || !*field[i]) rc = -EINVAL;
  if (rc) break;
  unsigned tier = !strcmp(field[3], "trusted") ? BPF_PROG_TIER_TRUSTED : BPF_PROG_TIER_VERIFIED;
  if (strcmp(field[3], "trusted") && strcmp(field[3], "verified")) {rc = -EINVAL;break;}
  for (size_t i = 0; i < count; ++i)
   if ((!strcmp(entries[i].target, field[2]) && entries[i].target_id == target_id) ||
       (!strcmp(entries[i].object->path, field[0]) && !strcmp(entries[i].program, field[1]))) rc = -EINVAL;
  if (rc) break;
  struct object *object;
  for (object = objects; object; object = object->next)
   if (!strcmp(object->path, field[0])) break;
  if (!object) {
   object = calloc(1, sizeof(*object));
   if (!object) {rc = -ENOMEM;break;}
   object->next = objects;objects = object;
   object->path = strdup(field[0]);object->frames_path = strdup(field[4]);
   if (!object->path || !object->frames_path) {rc = -ENOMEM;break;}
  } else if (strcmp(object->frames_path, field[4])) {rc = -EINVAL;break;}
  struct entry *grown = reallocarray(entries, count + 1, sizeof(*entries));
  if (!grown) {rc = -ENOMEM;break;}
  entries = grown;
  entries[count] = (struct entry){.object = object, .program = strdup(field[1]),
                 .target = strdup(field[2]), .tier = tier, .target_id = target_id, .fd = -1};
  ++count;
  if (!entries[count-1].program || !entries[count-1].target) {rc = -ENOMEM;break;}
 }
 if (ferror(file)) rc = -EIO;
 free(line);fclose(file);return rc ?: (count ? 0 : -EINVAL);
}

static int load_object(struct object *object)
{
 int rc = read_frames(object);
 if (rc) return rc;
 struct bpf_object *probe = bpf_object__open_file(object->path, NULL);
 if (libbpf_get_error(probe)) return libbpf_get_error(probe);
 struct bpf_program *program;
 bpf_object__for_each_program(program, probe) {
  struct libbpf_prog_handler_opts opts = {
   .sz = sizeof(opts), .cookie = (long)object, .prog_prepare_load_fn = prepare_program,
  };
  int id = libbpf_register_prog_handler(bpf_program__section_name(program),
                          BPF_PROG_TYPE_TRACING, BPF_TRACE_REPLACE, &opts);
  if (id < 0) {rc = id;break;}
  int *ids = reallocarray(object->handlers, object->nhandlers + 1, sizeof(*ids));
  if (!ids) {libbpf_unregister_prog_handler(id);rc = -ENOMEM;break;}
  object->handlers = ids;object->handlers[object->nhandlers++] = id;
 }
 bpf_object__close(probe);
 if (rc) return rc;
 object->bpf = bpf_object__open_file(object->path, NULL);
 rc = libbpf_get_error(object->bpf);
 if (rc) {object->bpf = NULL;return rc;}
 /* Entry replacement keeps native operations tables and their function
  * addresses. The packager's operations maps are placeholders for table
  * version publication, which this owner does not request. A real program
  * reference still fails relocation when its map has no file descriptor.
  */
 struct bpf_map *map;
 bpf_object__for_each_map(map, object->bpf)
  if (bpf_map__type(map) == BPF_MAP_TYPE_OPERATIONS)
   bpf_map__set_autocreate(map, false);
 bpf_object__for_each_program(program, object->bpf) bpf_program__set_autoload(program, false);
 for (size_t i = 0; i < count; ++i) {
  struct entry *entry = &entries[i];
  if (entry->object != object) continue;
  program = bpf_object__find_program_by_name(object->bpf, entry->program);
  if (!program) return -ENOENT;
  bpf_program__set_autoload(program, true);
  bpf_program__set_flags(program, BPF_F_EBPFOS_COMPONENT |
                       (entry->tier == BPF_PROG_TIER_TRUSTED ? BPF_F_TRUSTED_KERNEL : 0));
  rc = bpf_program__set_attach_target(program, 0, entry->target);
  if (rc) return rc;
 }
 rc = bpf_object__load(object->bpf);
 /* A loaded object will only be closed, never auto-attached or reloaded.
  * Drop these handlers before opening the next object with the same sections.
  */
 for (size_t i = 0; i < object->nhandlers; ++i) libbpf_unregister_prog_handler(object->handlers[i]);
 object->nhandlers = 0;
 if (rc) return rc;
 for (size_t i = 0; i < count; ++i) {
  struct entry *entry = &entries[i];
  if (entry->object != object) continue;
  entry->fd = bpf_program__fd(bpf_object__find_program_by_name(object->bpf, entry->program));
  struct bpf_prog_info info = {};uint32_t size = sizeof(info);
  if (bpf_prog_get_info_by_fd(entry->fd, &info, &size)) return -errno;
  if (info.tier != entry->tier) return -EINVAL;
  printf("loaded\t%s\t%s\t%u\t%u\n", entry->target,
         info.tier == BPF_PROG_TIER_TRUSTED ? "trusted" : "verified", info.id, info.jited_prog_len);
 }
 return 0;
}

static int source_btf(const char *module, struct btf **types)
{
 struct btf *base = btf__load_vmlinux_btf();
 if (libbpf_get_error(base)) return libbpf_get_error(base);
 if (!module) {*types = base;return 0;}
 uint32_t id = 0;int found = -ENOENT;
 while (!bpf_btf_get_next_id(id, &id)) {
  int fd = bpf_btf_get_fd_by_id(id);
  char name[256] = {};struct bpf_btf_info info = {.name = (uintptr_t)name, .name_len = sizeof(name)};
  uint32_t size = sizeof(info);
  if (fd < 0) continue;
  if (!bpf_btf_get_info_by_fd(fd, &info, &size) && !strcmp(name, module)) {
   *types = btf__load_from_kernel_by_id_split(id, base);
   if (libbpf_get_error(*types)) {found = libbpf_get_error(*types);*types = NULL;close(fd);}
   else found = fd;
   break;
  }
  close(fd);
 }
 if (found < 0) btf__free(base);
 /* A split BTF borrows base; keep it alive until cleanup in main. */
 return found;
}

int main(int argc, char **argv)
{
 const char *module = NULL;char *cgroup = NULL;
 int arg = 1, rc = 0, link = -1, btf_fd = -1, cgroup_fd = -1;
 struct btf *types = NULL;uint32_t *targets = NULL;int *programs = NULL;
 struct rlimit workload_files;
 bool restore_files = false;
 if (argc > 3 && !strcmp(argv[arg], "--module")) {module = argv[arg+1];arg += 2;}
 else if (argc > 3 && !strcmp(argv[arg], "--cgroup")) {
  cgroup = realpath(argv[arg+1], NULL);
  if (!cgroup) {perror("cgroup");return 1;}
  arg += 2;
 }
 if (argc < arg+3 || strcmp(argv[arg+1], "--")) {
  fprintf(stderr, "usage: image-link [--module NAME | --cgroup PATH] IMAGE.tsv -- COMMAND [ARG...]\n");free(cgroup);return 2;
 }
 setvbuf(stdout, NULL, _IOLBF, 0);
 rc = read_plan(argv[arg]);
 if (rc) goto done;
 restore_files = reserve_file_descriptors(&workload_files);
 /* Relative object/frame paths in the plan resolve beside the plan. */
 char *folder = strdup(argv[arg]);
 if (!folder) {rc = -ENOMEM;goto done;}
 char *slash = strrchr(folder, '/');
 if (slash) {*slash = 0;if (chdir(*folder ? folder : "/")) rc = -errno;}
 free(folder);
 if (rc) goto done;
 btf_fd = source_btf(module, &types);
 if (btf_fd < 0) {rc = btf_fd;goto done;}
 source_fd = btf_fd;
 if (cgroup) {
  cgroup_fd = open(cgroup, O_RDONLY | O_DIRECTORY | O_CLOEXEC);
  if (cgroup_fd < 0) {rc = -errno;goto done;}
 }
 targets = calloc(count, sizeof(*targets));programs = calloc(count, sizeof(*programs));
 if (!targets || !programs || count > UINT32_MAX) {rc = -ENOMEM;goto done;}
 for (size_t i = 0; i < count; ++i) {
  int id = entries[i].target_id ?: btf__find_by_name_kind(types, entries[i].target, BTF_KIND_FUNC);
  if (id < 0) {
   fprintf(stderr, "native target %s: %s (%d)\n", entries[i].target, strerror(-id), id);
   rc = id;goto done;
  }
  const struct btf_type *type = btf__type_by_id(types, id);
  if (!type || !btf_is_func(type) || strcmp(entries[i].target, btf__name_by_offset(types, type->name_off))) {
   rc = -EINVAL;goto done;
  }
  targets[i] = id;
 }
 for (struct object *object = objects; object; object = object->next) {
  rc = load_object(object);
  if (rc) {fprintf(stderr, "load %s: %s (%d)\n", object->path, strerror(-rc), rc);goto done;}
 }
 for (size_t i = 0; i < count; ++i) programs[i] = entries[i].fd;
 link = cgroup ? rt_entry_link_create_cgroup(cgroup_fd, targets, programs, count) :
                 rt_entry_link_create(btf_fd, targets, programs, count);
 if (link < 0) {rc = -errno;goto done;}
 printf("linked\t%zu\n", count);
 pid_t child = fork();
 if (child < 0) {rc = -errno;goto done;}
 if (!child) {
  if (cgroup) {
   /* Join once, before exec. The existing syscall boundary publishes the
    * selected kernel view; the supervisor and peers stay in their groups.
    */
   int procs = openat(cgroup_fd, "cgroup.procs", O_WRONLY | O_CLOEXEC);
   if (procs < 0 || write(procs, "0", 1) != 1) {perror("join canary cgroup");_exit(126);}
   close(procs);close(cgroup_fd);
  }
  if (restore_files && setrlimit(RLIMIT_NOFILE, &workload_files)) {
   perror("workload file limit");_exit(126);
  }
  execvp(argv[arg+2], &argv[arg+2]);perror("workload");_exit(127);
 }
 int status;
 while (waitpid(child, &status, 0) < 0) if (errno != EINTR) {rc = -errno;goto done;}
 rc = WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
done:
 if (link >= 0) {
  if (bpf_link_detach(link)) {perror("detach");if (!rc) rc = -errno;}
  else printf("restored\t%zu\n", count);
  close(link);
 }
 for (struct object *object = objects, *next; object; object = next) {
  next = object->next;bpf_object__close(object->bpf);
  for (size_t i = 0; i < object->nhandlers; ++i) libbpf_unregister_prog_handler(object->handlers[i]);
  for (size_t i = 0; i < object->nframes; ++i) free(object->frames[i].name);
  free(object->frames);free(object->handlers);free(object->path);free(object->frames_path);free(object);
 }
 for (size_t i = 0; i < count; ++i) {free(entries[i].program);free(entries[i].target);free(entries[i].sizes);}
 free(entries);free(targets);free(programs);
 struct btf *base = module && types && !libbpf_get_error(types) ? (struct btf *)btf__base_btf(types) : NULL;
 if (!libbpf_get_error(types)) btf__free(types);
 btf__free(base);if (btf_fd > 0) close(btf_fd);
 if (cgroup_fd >= 0) close(cgroup_fd);
 free(cgroup);
 if (rc < 0) {fprintf(stderr, "image-link: %s (%d)\n", strerror(-rc), rc);return 1;}
 return rc;
}
