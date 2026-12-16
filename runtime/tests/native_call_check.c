// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
/* Load actual objects; execute only the explicitly requested fixture objects. */
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <stddef.h>
#include <stdint.h>
#include <sched.h>
#include <unistd.h>

/* Resolve component.write/<object>/<field> decl tags on the loaded program
 * against the vmlinux BTF and register the allowlist rows, the same way the
 * component loader does before load (runtime/link/component_version.c). */
static int prepare_write_rows(struct bpf_object *obj, struct bpf_program *program,
                              struct bpf_ebpfos_field_access *rows)
{
 const struct btf *object_btf = bpf_object__btf(obj);
 if (!object_btf) return 0;
 const struct bpf_func_info *info = bpf_program__func_info(program);
 uint32_t count = bpf_program__func_info_cnt(program);
 unsigned used = 0;
 for (uint32_t id = 1; id < btf__type_cnt(object_btf) && used < 16; ++id) {
  const struct btf_type *tag = btf__type_by_id(object_btf, id);
  if (!btf_is_decl_tag(tag) || btf_decl_tag(tag)->component_idx != -1) continue;
  const char *text = btf__name_by_offset(object_btf, tag->name_off);
  if (strncmp(text, "component.write/", 16)) continue;
  uint32_t owner = count;
  for (uint32_t j = 0; j < count; ++j)
   if (info[j].type_id == tag->type) owner = j;
  if (owner == count) continue;
  const char *split = strchr(text + 16, '/');
  if (!split || split == text + 16 || !split[1] || strchr(split + 1, '/')) return -EINVAL;
  static struct btf *native;
  if (!native) {
   struct btf *base = btf__load_vmlinux_btf();
   if (libbpf_get_error(base)) return -EINVAL;
   native = base;
  }
  char name[96];
  snprintf(name, sizeof(name), "%.*s", (int)(split - text - 16), text + 16);
  int variable = btf__find_by_name_kind(native, name, BTF_KIND_VAR);
  if (variable < 0) return variable;
  const struct btf_type *var = btf__type_by_id(native, variable);
  int record_id = btf__resolve_type(native, var->type);
  const struct btf_type *record = record_id > 0 ? btf__type_by_id(native, record_id) : NULL;
  if (!record || !btf_is_struct(record)) return -EINVAL;
  unsigned field = btf_vlen(record);
  for (unsigned j = 0; j < btf_vlen(record); ++j)
   if (!strcmp(split + 1, btf__name_by_offset(native, btf_members(record)[j].name_off)))
    field = j;
  if (field == btf_vlen(record)) return -ENOENT;
  struct btf_member cell = btf_members(record)[field];
  int leaf_id = btf__resolve_type(native, cell.type);
  const struct btf_type *leaf = leaf_id > 0 ? btf__type_by_id(native, leaf_id) : NULL;
  if (!leaf || !btf_is_int(leaf) || !leaf->size || leaf->size > 8 ||
      btf_member_bitfield_size(record, field) || btf_member_bit_offset(record, field) % 8)
   return -EINVAL;
  rows[used++] = (struct bpf_ebpfos_field_access){
   .btf_id = record_id, .offset = btf_member_bit_offset(record, field) / 8,
   .size = leaf->size, .func_info_idx = owner};
 }
 return used ? bpf_program__set_ebpfos_field_accesses(program, rows, used) : 0;
}

static int check_profile(struct bpf_program *prog, int fd, int safe, int trusted)
{
 __u32 policy = safe ? BPF_POLICY_SAFE : BPF_POLICY_LIVEPATCH;
 __u32 tier = trusted ? BPF_PROG_TIER_TRUSTED : BPF_PROG_TIER_VERIFIED;
 struct bpf_prog_info info = {};
 __u32 size = sizeof(info);
 int err = bpf_prog_get_info_by_fd(fd, &info, &size);

 if (err || size < offsetof(struct bpf_prog_info, safety_policy) + sizeof(info.safety_policy) ||
     !info.id || info.safety_policy != policy || info.tier != tier) {
  fprintf(stderr, "%s: info error=%d size=%u id=%u policy=%u tier=%u, expected policy=%u tier=%u\n",
          bpf_program__name(prog), err, size, info.id, info.safety_policy, info.tier, policy, tier);
  return -1;
 }
 return 0;
}

/* The same prepared program must load without the unused object record.
 * Only the second clone explicitly requests the fixture's payload. */
static int clone_with_record(struct bpf_program *prog, int safe, int *result)
{
 unsigned char record[4096];
 FILE *file = fopen("/2.records", "rb");
 if (!file) return -1;
 size_t len = fread(record, 1, sizeof(record), file);
 int complete = len && feof(file) && !ferror(file);
 fclose(file);
 if (!complete) return -1;

 int fd = bpf_program__clone(prog, NULL);
 if (fd < 0 || check_profile(prog, fd, safe, 0)) return -1;
 close(fd);
 struct bpf_prog_load_opts opts = {
  .sz = sizeof(opts), .native_seqs = record, .native_seqs_size = len,
 };
 fd = bpf_program__clone(prog, &opts);
 *result = fd < 0 ? fd : 0;
 if (fd < 0) return 0;
 int err = check_profile(prog, fd, safe, 0);
 close(fd);
 return err;
}

int main(int argc, char **argv)
{
 int execute = 0, component = 1, safe = 0, sleepable = 0, trusted = 0, first = 1;
 int explicit_record = 0;
 unsigned iterations = 256;
 int cpu = -1;
 while (first < argc && argv[first][0] == '-') {
  if (!strcmp(argv[first], "--execute")) execute = 1;
  else if (!strcmp(argv[first], "--explicit-record")) explicit_record = 1;
  else if (!strcmp(argv[first], "--plain")) component = 0;
  else if (!strcmp(argv[first], "--safe")) safe = 1;
  else if (!strcmp(argv[first], "--sleepable")) sleepable = 1;
  else if (!strcmp(argv[first], "--trusted")) trusted = 1;
  else if (!strcmp(argv[first], "--iterations") && first + 1 < argc)
   iterations = strtoul(argv[++first], NULL, 10);
  else if (!strcmp(argv[first], "--cpu") && first + 1 < argc)
   cpu = strtol(argv[++first], NULL, 10);
  else return 2;
  first++;
 }
 if (first == argc || (explicit_record && (execute || trusted || argc - first != 1))) return 2;
 if (cpu >= 0) {
  cpu_set_t affinity;
  CPU_ZERO(&affinity);CPU_SET(cpu, &affinity);
  if (sched_setaffinity(0, sizeof(affinity), &affinity)) return 8;
 }
 puts("object,loaded,error,runs");
 for (int i = first; i < argc; i++) {
  char path[128];
  char *log = calloc(1, 16 << 20);
  if (!log) return 3;
  struct bpf_object_open_opts opts = {
   .sz = sizeof(opts), .kernel_log_buf = log,
   .kernel_log_size = 16 << 20, .kernel_log_level = 2,
  };
  struct bpf_object *obj = bpf_object__open_file(argv[i], &opts);
  int rc = libbpf_get_error(obj);
  struct bpf_program *program = NULL;
  struct bpf_ebpfos_field_access (*requests)[16] = NULL;
  size_t count = 0;
  unsigned runs = 0;
  if (!rc) {
   bpf_object__for_each_program(program, obj) {
    if (component)
     bpf_program__set_flags(program, bpf_program__flags(program) | BPF_F_EBPFOS_COMPONENT);
    const char *section = bpf_program__section_name(program);
    if (component && !strncmp(section, "component/", 10)) {
     rc = bpf_program__set_attach_target(program, 0, section + 10);
     if (rc) break;
    }
    if (sleepable)
     bpf_program__set_flags(program, bpf_program__flags(program) | BPF_F_SLEEPABLE);
    if (trusted)
     bpf_program__set_flags(program, bpf_program__flags(program) | BPF_F_TRUSTED_KERNEL);
    if (safe) {
     rc = bpf_program__set_safety_policy(program, BPF_POLICY_SAFE);
     if (rc) break;
     count++;
    }
   }
  }
  if (!rc && count) {
   /* Relocate once for the whole object before resolving func_info owners. */
   rc = bpf_object__prepare(obj);
   if (!rc) {
    /* The setter borrows each program's request array through object load. */
    requests = calloc(count, sizeof(*requests));
    if (!requests) rc = -ENOMEM;
   }
   if (!rc) {
    size_t index = 0;
    bpf_object__for_each_program(program, obj) {
     rc = prepare_write_rows(obj, program, requests[index++]);
     if (rc) break;
    }
   }
  }
  if (!rc)
   rc = bpf_object__load(obj);
  /* A readback failure must never count as a verifier rejection. */
  if (!rc) {
   int checked = 0;
   bpf_object__for_each_program(program, obj) {
    if (!bpf_program__autoload(program)) continue;
    if (check_profile(program, bpf_program__fd(program), safe, trusted)) return 9;
    checked++;
   }
   if (!checked) return 9;
  }
  if (explicit_record && (rc || clone_with_record(bpf_object__next_program(obj, NULL), safe, &rc)))
   return 10;
  if (!rc && execute) {
   struct bpf_map *map;
   /* The preparation loops leave their iterator at the end. */
   int fd = bpf_program__fd(bpf_object__next_program(obj, NULL));
   int state = -1;
   if (fd < 0) return 6;
   bpf_object__for_each_map(map, obj)
    if (bpf_map__value_size(map) == sizeof(uint64_t) && strstr(bpf_map__name(map), ".bss"))
     state = bpf_map__fd(map);
   snprintf(path, sizeof(path), "/output/run-%d.csv", i - first);
   FILE *values = fopen(path, "w");
   if (!values) return 4;
   fputs("input,result\n", values);
   for (unsigned n = 0; n < iterations; n++) {
    uint64_t input = n * UINT64_C(0x9e3779b97f4a7c15) ^ ((uint64_t)n << 47);
    unsigned key = 0;
    if (state >= 0 && bpf_map_update_elem(state, &key, &input, BPF_ANY)) return 5;
    struct bpf_test_run_opts run = { .sz = sizeof(run) };
    if (bpf_prog_test_run_opts(fd, &run)) return 6;
    fprintf(values, "%llu,%u\n", (unsigned long long)input, run.retval);
    runs++;
   }
   fclose(values);
  }
  printf("%s,%d,%d,%u\n", argv[i], rc == 0, rc, runs);
  fflush(stdout);
  snprintf(path, sizeof(path), "/output/control-%d.verifier", i - first);
  FILE *file = fopen(path, "w");
  if (!file) return 7;
  fputs(log, file);
  fclose(file);
  if (!libbpf_get_error(obj)) bpf_object__close(obj);
  free(requests);
  free(log);
 }
 return 0;
}
