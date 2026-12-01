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
#include <sys/mman.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <signal.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>
#include <zlib.h>
#include <libelf.h>
#include <gelf.h>
#include "entry_bpf.h"
#include "cgroup_rule.h"
#include "btf_slots.h"
#include "source_initializers.h"
#include "object_side.h"
/* Share the same binder with the whole-image loader, including embedded users. */
#include "../../tools/componentizer/idioms/field_authority.c"
#include "../../tools/componentizer/idioms/field_authority_load.c"

struct frame { char *name; uint32_t size; };
struct object {
 char *path, *frames_path;
 struct bpf_object *bpf;
 struct rt_source_native_storage *source_storage;
 void *data;size_t data_size;
 struct frame *frames;
 size_t nframes;
 unsigned prototype_functions; /* Diagnostic BTF-linkage edits, never code edits. */
 unsigned char *prototype_types;uint32_t prototype_type_count;
 struct entry *loading, *diagnostic;
 char *log;
 char *load_diagnostic;
 int load_error;
 int native_error;
 char *native_rejection;
 char *koperations;
 size_t koperations_size;
 struct object *next;
};
struct entry {
 struct object *object;
 char *program, *target;
 unsigned tier;      /* the manifest's verdict: the measurement's label */
 /* What the kernel actually ran, read from bpf_prog_info after the load.
  * Since every definition loads trusted (docs/design/changes.md, 2026-11-14),
  * this differs from `tier` for a definition the exporter marked verified.
  * The receipt keeps both: the label is the ledger, this is what executed. */
 unsigned execution_tier;
 enum bpf_prog_type program_type;
 enum bpf_attach_type attach_type;
 uint32_t program_flags, attach_id;
 bool automatic, table_only, field_proto;
 bool fd_owned;
 bool koperations_relocated;
 bool target_binding_attempted;int target_binding_error;
 size_t load_index; /* First row for this object/program; targets stay distinct. */
 uint32_t bodies; /* Actual libbpf function records submitted to BPF_PROG_LOAD. */
 bool prototype_entry_changed;
 int verified_error;
 int load_error;
 char *load_rejection;
 unsigned rejection_log_level;
 bool rejection_log_truncated;
 char *rejection, *verification;
 uint32_t target_id;
 uint32_t program_id;
 int fd;
 uint32_t *sizes;
};
static struct ebpfos_field_authority *field_authority;
static struct object *objects;
static struct entry *entries;
static size_t count;
static int source_fd;
static bool keep_native_components;
static bool verification_only;
/* Explicit experiment mode (todo24): normal-load manifest verified entries.
 * Ordinary image publication keeps its existing trusted loading policy. */
static bool load_verified_tiers;
/* Verify-only loads normally run the safety proof. A byte comparison also loads
 * the same compiled definition trusted, so the two written decisions are
 * compared on identical inputs; the only difference is this flag. */
static bool verify_trusted;
static bool private_prototypes; /* Load-only comparison; no execution or export. */
static bool observe_jit;
static bool compact_receipt;
/* Live transactions can keep sibling programs after an observed load failure.
 * Export/census callers of load_object retain their per-object protocol. */
static bool transaction_loads;
/* Optional cold-path observations, outside application execution. Clock and
 * query failures are reported without altering load/publication outcomes. */
static int64_t observation_ns(void)
{
 int saved = errno;struct timespec now;
 int result = clock_gettime(CLOCK_MONOTONIC, &now);
 errno = saved;
 return result ? -1 : (int64_t)now.tv_sec * 1000000000 + now.tv_nsec;
}
static void observe_control(const char *operation, int64_t begin)
{
 int saved = errno;int64_t end = observation_ns();
 /* The duration answers "how long did the switch pause", and the absolute
  * instant answers "when did it happen", in the guest's own CLOCK_MONOTONIC:
  * a probe that stamps its entry and exit on the same clock can then say
  * whether an operation was in flight across the switch (M10's temporal
  * version consistency). */
 printf("control_ns\t%s\t%lld\n", operation,
        (long long)(begin < 0 || end < 0 ? -1 : end - begin));
 if (begin >= 0) printf("control_at_ns\t%s\t%lld\t%lld\n", operation, (long long)begin, (long long)end);
 errno = saved;
}
/* The loader's reusable verifier log buffer. A log the kernel fills to its
 * last byte carries no terminator, so every reader of it is bounded by the
 * buffer, never by the string: strdup past the end copied adjacent heap text
 * into the receipt and made one batch's JSON invalid. */
#define VERIFIER_LOG_BYTES (4U * 1024U * 1024U)
static char *log_text(const char *log)
{
 if (!log || !*log) return NULL;
 return strndup(log, VERIFIER_LOG_BYTES);
}
/* A verifier run needs kernel memory in proportion to the states it keeps, and a
 * definition whose proof does not finish keeps them until the instruction limit.
 * In job 3309 (one guest, 7,125,268 kB) the guest's OOM killer took 16 loaders
 * this way, each with every program it had loaded; 17,918 definitions ended
 * without a program. A load that runs the verifier therefore runs in a child
 * process that is the preferred OOM victim, while the loader itself is not a
 * victim. The child's result and its verifier log come back through shared
 * memory; a child that does not return a result counts as a failed first
 * attempt, which the tier policy below already retries as trusted. */
struct attempt {volatile int rc, entry, load_error, native_error;};
static struct attempt *attempt;
static bool attempt_child;
static void oom_score_adjust(const char *value)
{
 int fd = open("/proc/self/oom_score_adj", O_WRONLY | O_CLOEXEC);
 if (fd < 0) return;
 ssize_t written = write(fd, value, strlen(value));
 (void)written;
 close(fd);
}
/* The receipt is rewritten whole, so a write per finished object costs the
 * receipt's size each time; one write per interval keeps the answers on disk. */
static bool receipt_due(void)
{
 static int64_t last;
 struct timespec now;
 if (clock_gettime(CLOCK_MONOTONIC, &now)) return true;
 int64_t seconds = now.tv_sec;
 if (last && seconds - last < 30) return false;
 last = seconds ?: 1;
 return true;
}
static unsigned rejection_log_level = 4;
static const struct btf *source_types;
static uint64_t *koperation_shifts;
struct image_method {char *field, *marker;struct entry *entry;};
struct image_table {
 char *name, *section;int fd;uint32_t offset, root, size;
 bool populated;int population_error;
 struct image_method *methods;size_t count;
 struct image_table *next;
};
static struct image_table *tables;


static bool reserve_file_descriptors(struct rlimit *original)
{
 if (getrlimit(RLIMIT_NOFILE, original)) return false;
 struct rlimit limit = *original;
 limit.rlim_cur = limit.rlim_max;
 /* Retain one descriptor per planned entry and the process's existing
  * headroom for loading each object. Minimal kernels need not expose sysctl. */
 if ((rlim_t)count <= RLIM_INFINITY - limit.rlim_cur) {
  limit.rlim_cur += count;limit.rlim_max = limit.rlim_cur;
 }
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

/* Symbolic load relocation, shared by publication and the AOT exporter.
 * This changes image-local IDs only; the registered operation and the kernel
 * still decide admission and emission. No instruction is added to a call. */
static int relocate_koperations(struct object *object, struct bpf_program *program)
{
 if (!object->koperations) return 0; /* Older objects keep their original load. */
 if (!koperation_shifts) {
  koperation_shifts = calloc(btf__type_cnt(source_types), sizeof(*koperation_shifts));
  if (!koperation_shifts) return -ENOMEM;
  for (uint32_t tag = 1; tag < btf__type_cnt(source_types); ++tag) {
   const struct btf_type *type = btf__type_by_id(source_types, tag);
   if (!btf_is_decl_tag(type) || btf_decl_tag(type)->component_idx != -1) continue;
   const char *name = btf__name_by_offset(source_types, type->name_off), *prefix = "bpf_kop_payload_id:";
   if (strncmp(name, prefix, strlen(prefix))) continue;
   char *end;unsigned shift = strtoul(name+strlen(prefix), &end, 10);
   if (!*end && shift < 52) koperation_shifts[type->type] |= 1ULL << shift;
  }
 }
 struct bpf_insn *insns = (void *)bpf_program__insns(program);
 size_t count = bpf_program__insn_cnt(program);
 for (size_t i = 0; i < count; ++i) {
  struct bpf_insn *call = &insns[i];
  if (call->code != (BPF_JMP | BPF_CALL) || call->src_reg != BPF_PSEUDO_KOP_CALL) continue;
  const char *cursor = object->koperations, *limit = cursor + object->koperations_size;char *end;
  unsigned old = call->imm;int id = 0;
  while (cursor < limit) {
   unsigned source = strtoul(cursor, &end, 10);
   if (end == cursor || *end || end >= limit) break;
   const char *name = end + 1, *next = memchr(name, 0, limit-name);
   if (!next) break;
   if (source == old) {
    id = btf__find_by_name_kind(source_types, name, BTF_KIND_FUNC);break;
   }
   cursor = next + 1;
  }
  if (id <= 0) return id ?: -ENOENT;
  if (i && insns[i-1].code == (BPF_ALU64 | BPF_MOV | BPF_K) &&
      insns[i-1].src_reg == BPF_PSEUDO_KOP_SIDECAR) {
   struct bpf_insn *side = &insns[i-1];
   uint64_t payload = side->dst_reg | ((uint64_t)(uint16_t)side->off << 4) | ((uint64_t)(uint32_t)side->imm << 20);
   /* The descriptor declares where its ID is packed. Translate that same
    * field along with the call while preserving every non-ID payload bit. */
   for (unsigned shift = 0; shift < 52; ++shift) {
    if (!(koperation_shifts[id] & (1ULL << shift)) || payload >> shift != old) continue;
    payload = ((uint64_t)id << shift) | (payload & ((1ULL << shift)-1));
    side->dst_reg = payload & 15;side->off = payload >> 4;side->imm = payload >> 20;
    break;
   }
  }
  call->imm = id;
 }
 return 0;
}

/* libbpf normally resolves a native name to Native BTF. A component retains
 * its own physical call prototype, including fixed operand lists for C
 * varargs. Keep the ELF relocation's exact declaration when selecting the
 * existing Source-BTF call boundary; its native-name tag still supplies the
 * address. Function records account for libbpf's appended private bodies. */
static int relocate_native_calls(struct object *object, struct bpf_program *program,
                                const struct bpf_prog_load_opts *opts)
{
 Elf *elf = elf_memory(object->data, object->data_size);
 if (!elf) return -EINVAL;
 struct btf *btf = bpf_object__btf(object->bpf);
 struct bpf_insn *insns = (void *)bpf_program__insns(program);
 unsigned translated = 0;
 for (uint32_t f = 0; f < opts->func_info_cnt; ++f) {
  const struct bpf_func_info *info = (const void *)((const char *)opts->func_info + f * opts->func_info_rec_size);
  const struct btf_type *function = btf__type_by_id(btf, info->type_id);
  const char *name = btf__name_by_offset(btf, function->name_off);
  Elf_Scn *symbols = NULL;GElf_Shdr symbol_header;GElf_Sym body = {};
  while ((symbols = elf_nextscn(elf, symbols))) {
   if (!gelf_getshdr(symbols, &symbol_header) || symbol_header.sh_type != SHT_SYMTAB) continue;
   Elf_Data *data = elf_getdata(symbols, NULL);
   for (size_t s = 0; s < symbol_header.sh_size / symbol_header.sh_entsize; ++s) {
    GElf_Sym symbol;if (!gelf_getsym(data, s, &symbol)) continue;
    if (GELF_ST_TYPE(symbol.st_info) == STT_FUNC && symbol.st_shndx != SHN_UNDEF &&
        !strcmp(elf_strptr(elf, symbol_header.sh_link, symbol.st_name), name)) {body = symbol;break;}
   }
   if (body.st_shndx) break;
  }
  if (!body.st_shndx) continue;
  Elf_Scn *section = NULL;
  while ((section = elf_nextscn(elf, section))) {
   GElf_Shdr header;
   if (!gelf_getshdr(section, &header) || header.sh_info != body.st_shndx ||
       (header.sh_type != SHT_REL && header.sh_type != SHT_RELA)) continue;
   Elf_Data *data = elf_getdata(section, NULL);
   Elf_Scn *symbol_section = elf_getscn(elf, header.sh_link);
   GElf_Shdr sh;if (!gelf_getshdr(symbol_section, &sh)) continue;
   Elf_Data *symbol_data = elf_getdata(symbol_section, NULL);
   for (size_t r = 0; r < header.sh_size / header.sh_entsize; ++r) {
    GElf_Rel rel;GElf_Rela rela;uint64_t offset, binding;
    if (header.sh_type == SHT_RELA) {
     if (!gelf_getrela(data, r, &rela)) continue;
     offset = rela.r_offset;binding = rela.r_info;
    } else {
     if (!gelf_getrel(data, r, &rel)) continue;
     offset = rel.r_offset;binding = rel.r_info;
    }
    if (offset < body.st_value || offset >= body.st_value + body.st_size) continue;
    GElf_Sym symbol;if (!gelf_getsym(symbol_data, GELF_R_SYM(binding), &symbol) || symbol.st_shndx != SHN_UNDEF) continue;
    const char *target = elf_strptr(elf, sh.sh_link, symbol.st_name);
    int id = btf__find_by_name_kind(btf, target, BTF_KIND_FUNC);
    if (id <= 0) continue;
    const char *native = NULL;
    for (uint32_t t = 1; t < btf__type_cnt(btf); ++t) {
     const struct btf_type *tag = btf__type_by_id(btf, t);
     if (btf_is_decl_tag(tag) && tag->type == (uint32_t)id &&
         btf_decl_tag(tag)->component_idx == -1 &&
         !strncmp(btf__name_by_offset(btf, tag->name_off), "ksym:name:", 10)) {
      native = btf__name_by_offset(btf, tag->name_off) + 10;break;
     }
    }
    if (!native) continue;
    int native_id = btf__find_by_name_kind(source_types, native, BTF_KIND_FUNC);
    const struct btf_type *native_function = native_id > 0 ? btf__type_by_id(source_types, native_id) : NULL;
    const struct btf_type *native_proto = native_function ? btf__type_by_id(source_types, native_function->type) : NULL;
    const struct btf_type *local_function = btf__type_by_id(btf, id);
    const struct btf_type *local_proto = btf__type_by_id(btf, local_function->type);
    /* This relocation class is the fixed physical list of a variadic
     * import. All other native calls keep their existing libbpf binding. */
    if (!native_proto || !btf_vlen(native_proto) ||
        btf_params(native_proto)[btf_vlen(native_proto)-1].type ||
        (btf_vlen(local_proto) && !btf_params(local_proto)[btf_vlen(local_proto)-1].type)) continue;
    size_t at = info->insn_off + (offset - body.st_value) / sizeof(*insns);
    if (at >= bpf_program__insn_cnt(program)) continue;
    struct bpf_insn *call = &insns[at];
    if (call->code != (BPF_JMP | BPF_CALL) || call->src_reg != BPF_PSEUDO_KFUNC_CALL) continue;
    call->imm = id;call->off = BPF_BTF_SOURCE;++translated;
   }
  }
 }
 elf_end(elf);
 if (translated) printf("source_native_calls\t%s\t%u\n", bpf_program__name(program), translated);
 return 0;
}

static int prepare_program(struct bpf_program *program,
                           struct bpf_prog_load_opts *opts, long cookie)
{
 struct entry *entry = (void *)cookie;
 struct object *object = entry->object;
 if (object->loading && object->loading != entry && object->loading->automatic) {
  free(object->loading->verification);
  object->loading->verification = log_text(object->log);
  if (!object->loading->verification) return -ENOMEM;
 }
 object->loading = entry;
 if (attempt_child) attempt->entry = (int)(entry - entries);
 int relocated = entry->koperations_relocated ? 0 : relocate_koperations(object, program);
 if (!relocated && !entry->koperations_relocated) relocated = relocate_native_calls(object, program, opts);
 if (relocated) return relocated;
 entry->koperations_relocated = true;
 if (entry->automatic || entry->tier == BPF_PROG_TIER_VERIFIED) object->log[0] = 0;
 /* Trusted function entries need no tracing trampoline. Publication still
  * checks the actual native prototype and execution context through L1/L6. */
 if (entry->tier == BPF_PROG_TIER_TRUSTED &&
     bpf_program__type(program) == BPF_PROG_TYPE_TRACING &&
     bpf_program__expected_attach_type(program) == BPF_TRACE_REPLACE) {
  opts->attach_btf_id = 0;opts->attach_btf_obj_fd = 0;
 } else if (entry->target_id && bpf_program__type(program) == BPF_PROG_TYPE_TRACING &&
     bpf_program__expected_attach_type(program) == BPF_TRACE_REPLACE) {
  opts->attach_btf_id = entry->target_id;
  opts->attach_btf_obj_fd = rt_btf_callable_source(source_types, source_fd, entry->target_id);
 }
 if (field_authority) {
  int rc = ebpfos_field_authority_prepare(bpf_object__btf(object->bpf), opts, field_authority);
  if (rc) return rc;
 }
 entry->bodies = opts->func_info_cnt;
 entry->prototype_entry_changed = false;
 if (private_prototypes && opts->func_info_cnt) {
  const struct bpf_func_info *root = opts->func_info;
  entry->prototype_entry_changed = root->type_id >= object->prototype_type_count ||
      object->prototype_types[root->type_id];
 }
 entry->program_type = bpf_program__type(program);
 entry->attach_type = opts->expected_attach_type;
 entry->program_flags = opts->prog_flags;
 entry->attach_id = opts->attach_btf_id;
 /* The image path loads every entry trusted (see the flags below), so every entry
  * supplies the legacy compiler stack sizes the kernel would otherwise take from BTF
  * alone. A verify-only run loads untrusted, so it keeps the old split. */
 opts->trusted_stack_sizes = NULL;opts->trusted_stack_size_cnt = 0;
 if ((verification_only || load_verified_tiers) && entry->tier != BPF_PROG_TIER_TRUSTED) return 0;
 if (!opts->func_info_cnt || opts->func_info_rec_size < sizeof(struct bpf_func_info))
  return 0; /* The kernel validates BTF and may supply native frame records. */
 free(entry->sizes);
 entry->sizes = calloc(opts->func_info_cnt, sizeof(*entry->sizes));
 if (!entry->sizes) return -ENOMEM;
 for (uint32_t i = 0; i < opts->func_info_cnt; ++i) {
  const struct bpf_func_info *info = (const void *)((const char *)opts->func_info + i * opts->func_info_rec_size);
  const struct btf_type *type = btf__type_by_id(bpf_object__btf(object->bpf), info->type_id);
  if (!type || !btf_is_func(type)) goto kernel_frames;
  const char *name = btf__name_by_offset(bpf_object__btf(object->bpf), type->name_off);
  size_t j;
  for (j = 0; j < object->nframes; ++j)
   if (!strcmp(name, object->frames[j].name)) break;
  if (j == object->nframes) {
   fprintf(stderr, "%s: no legacy compiler stack size for %s; kernel checks BTF frames\n", object->path, name);
   goto kernel_frames;
  }
  entry->sizes[i] = object->frames[j].size;
 }
 opts->trusted_stack_sizes = entry->sizes;
 opts->trusted_stack_size_cnt = opts->func_info_cnt;
 return 0;
kernel_frames:
 /* C4 emits complete frame contracts in BTF. Supply no guessed legacy
  * sizes; prepare_trusted_kernel accepts those contracts or rejects. */
 free(entry->sizes);entry->sizes = NULL;
 return 0;
}

static int read_frames(struct object *object)
{
 if (!strcmp(object->frames_path, "-")) return 0;
 FILE *file = fopen(object->frames_path, "r");
 if (!file) {
  fprintf(stderr, "%s: legacy frame file unavailable: %s; kernel checks BTF frames\n",
          object->frames_path, strerror(errno));
  return 0;
 }
 char *line = NULL;size_t length = 0;int rc = 0;
 while (getline(&line, &length, file) >= 0) {
  char *tab = strchr(line, '\t'), *end;
  if (!tab) {rc = -EINVAL;break;}
  *tab++ = 0;errno = 0;
  unsigned long size = strtoul(tab, &end, 10);
  if (errno || end == tab) {rc = -EINVAL;break;}
  struct frame *frames = reallocarray(object->frames, object->nframes + 1, sizeof(*frames));
  if (!frames) {rc = -ENOMEM;break;}
  object->frames = frames;
  char *name = strdup(line);
  if (!name) {rc = -ENOMEM;break;}
  object->frames[object->nframes++] = (struct frame){name, size};
 }
 if (ferror(file)) rc = -EIO;
 free(line);fclose(file);
 if (rc) {
  fprintf(stderr, "%s: legacy frame table unavailable: %s; kernel checks BTF frames\n",
          object->frames_path, strerror(-rc));
  for (size_t i = 0; i < object->nframes; ++i) free(object->frames[i].name);
  free(object->frames);object->frames = NULL;object->nframes = 0;
  return 0;
 }
 return rc;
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
  uint32_t target_id = 0;bool table_only = false;
  if (cursor) {
   char *id = strsep(&cursor, "\t"), *end;errno = 0;
   unsigned long value = strtoul(id, &end, 10);
   if (errno || end == id) {rc = -EINVAL;break;}
   target_id = value;
   if (cursor) {
    table_only = !strcmp(cursor, "table");
   }
  }
  for (size_t i = 0; i < 5; ++i)
   if (!field[i]) rc = -EINVAL;
  if (rc) break;
  unsigned tier = !strcmp(field[3], "trusted") ? BPF_PROG_TIER_TRUSTED : BPF_PROG_TIER_VERIFIED;
  bool automatic = !strcmp(field[3], "auto");
  size_t load_index = count;
  for (size_t i = 0; i < count; ++i) {
   if (!strcmp(entries[i].object->path, field[0]) && !strcmp(entries[i].program, field[1])) {
    load_index = entries[i].load_index;
   }
  }
  struct object *object;
  for (object = objects; object; object = object->next)
   if (!strcmp(object->path, field[0])) break;
  if (!object) {
   object = calloc(1, sizeof(*object));
   if (!object) {rc = -ENOMEM;break;}
   object->next = objects;objects = object;
   object->path = strdup(field[0]);object->frames_path = strdup(field[4]);
   if (!object->path || !object->frames_path) {rc = -ENOMEM;break;}
  }
  struct entry *grown = reallocarray(entries, count + 1, sizeof(*entries));
  if (!grown) {rc = -ENOMEM;break;}
  entries = grown;
  entries[count] = (struct entry){.object = object, .program = strdup(field[1]),
                 .target = strdup(field[2]), .tier = tier, .automatic = automatic,
                 .target_id = target_id, .table_only = table_only, .fd = -1,
                 .execution_tier = tier, .load_index = load_index};
  ++count;
  if (!entries[count-1].program || !entries[count-1].target) {rc = -ENOMEM;break;}
 }
 if (ferror(file)) rc = -EIO;
 free(line);fclose(file);
 if (!rc) {
  char *authority_path = NULL;
  const char *slash = strrchr(path, '/');
  if (asprintf(&authority_path, "%.*sfield-authority.tsv",
               slash ? (int)(slash-path+1) : 0, path) < 0) return -ENOMEM;
  ebpfos_field_authority_close(field_authority);field_authority = NULL;
  rc = ebpfos_field_authority_open(authority_path, &field_authority);
  free(authority_path);
  if (rc == -ENOENT) rc = 0; /* Legacy plans carry no source declarations. */
 }
 return rc;
}

/* The image manifest carries the compiler's table fields, not a second layout
 * description. Resolve all objects against the same live provider BTF. */
static int read_tables(void)
{
 FILE *file = fopen("operations.tsv", "r");
 if (!file) return errno == ENOENT ? 0 : -errno;
 char *line = NULL;size_t length = 0;int error = 0;
 while (getline(&line, &length, file) >= 0) {
  line[strcspn(line, "\r\n")] = 0;
  char *cursor = line, *field[7] = {};size_t fields = 0;
  while (cursor && fields < 7) field[fields++] = strsep(&cursor, "\t");
  if (cursor || (fields != 4 && fields != 7) || !field[0] || !*field[0] || !field[1] || !*field[1] ||
      !field[2] || !field[3] || !*field[3]) {error = -EINVAL;break;}
  struct entry *entry = NULL;
  for (size_t i = 0; i < count; ++i)
   if (!strcmp(entries[i].object->path, field[0]) && !strcmp(entries[i].program, field[3])) {entry = &entries[i];break;}
  if (!entry) {error = -ENOENT;break;}
  uint32_t offset = 0;
  if (fields == 7) {
   char *end;errno = 0;unsigned long parsed = strtoul(field[6], &end, 10);
   if (!*field[4] || !*field[5] || !*field[6] || errno || *end || parsed > UINT32_MAX) {error = -EINVAL;break;}
   offset = parsed;
  }
  struct image_table *table;
  for (table = tables; table; table = table->next)
   if (!strcmp(table->name, field[1]) && table->offset == offset &&
       (fields == 4 ? !table->section : table->section && !strcmp(table->section, field[5]))) break;
  if (!table) {
   table = calloc(1, sizeof(*table));if (!table) {error = -ENOMEM;break;}
   table->name = strdup(field[1]);table->section = fields == 7 ? strdup(field[5]) : NULL;
   table->offset = offset;table->fd = -1;table->next = tables;tables = table;
   if (!table->name || (fields == 7 && !table->section)) {error = -ENOMEM;break;}
  }
  struct image_method *methods = reallocarray(table->methods, table->count + 1, sizeof(*methods));
  if (!methods) {error = -ENOMEM;break;}
  table->methods = methods;
  char *name = strdup(field[2]);if (!name) {error = -ENOMEM;break;}
  char *marker = strdup(fields == 7 ? field[4] : field[1]);
  if (!marker) {free(name);error = -ENOMEM;break;}
  table->methods[table->count++] = (struct image_method){name, marker, entry};
 }
 if (ferror(file)) error = -EIO;
 free(line);fclose(file);return error;
}
static int prepare_image_table(struct object *object, struct bpf_map *map)
{
 const char *name = bpf_map__name(map);
 if (!strncmp(name, "__ops_", 6)) name += 6;
 for (struct image_table *table = tables; table; table = table->next) {
  bool used = false;
  for (size_t i = 0; i < table->count; ++i)
   used |= table->methods[i].entry->object == object && !strcmp(table->methods[i].marker, name);
  if (!used) continue;
  if (table->fd >= 0) return bpf_map__reuse_fd(map, table->fd);
  int error = rt_btf_operations_prepare(source_types, source_fd, table->name, table->section, table->offset, map, &table->root, &table->size);
  if (error) return error;
  table->fd = fcntl(bpf_map__fd(map), F_DUPFD_CLOEXEC, 0);
  return table->fd < 0 ? -errno : 0;
 }
 return bpf_map__set_autocreate(map, false);
}
static int populate_image_tables(int **out, size_t *out_count)
{
 size_t number = 0;int first_error = 0;
 for (struct image_table *table = tables; table; table = table->next) ++number;
 int *fds = calloc(number ? number : 1, sizeof(*fds));
 if (!fds) return -ENOMEM;
 *out = fds;*out_count = 0;
 for (struct image_table *table = tables; table; table = table->next) {
  struct rt_btf_method *methods = calloc(table->count ? table->count : 1, sizeof(*methods));
  if (!methods) return -ENOMEM;
  size_t loaded = 0;int error = 0;
  for (size_t i = 0; i < table->count; ++i) {
   if (table->methods[i].entry->fd < 0) continue;
   uint32_t offset;
   error = rt_btf_method_slot(source_types, table->root, table->methods[i].field, &offset, NULL);
   if (error) break;
   methods[loaded++] = (struct rt_btf_method){offset, table->methods[i].entry->fd};
  }
  if (!error && loaded) error = rt_btf_operations_populate(table->fd, table->size, methods, loaded);
  free(methods);
  table->population_error = error;table->populated = !error && loaded;
  if (error) {
   fprintf(stderr, "populate operations %s: %s (%d)\n", table->name, strerror(-error), error);
   if (!first_error) first_error = error;
   continue;
  }
  if (loaded) fds[(*out_count)++] = table->fd;
 }
 return first_error;
}

static int read_object(struct object *object)
{
 /* zlib transparently reads ordinary ELF and packed ELF. Keep one original
  * byte buffer through every verifier/trusted retry, then release it with
  * the libbpf object. Input size follows the producer, with no image quota. */
 gzFile source = gzopen(object->path, "rb");
 if (!source) return errno ? -errno : -ENOMEM;
 size_t capacity = 0;int error = 0;
 for (;;) {
  if (capacity == object->data_size) {
   if (capacity > SIZE_MAX / 2) {error = -ENOMEM;break;}
   size_t next = capacity ? capacity * 2 : 65536;
   void *data = realloc(object->data, next);
   if (!data) {error = -ENOMEM;break;}
   object->data = data;capacity = next;
  }
  size_t space = capacity - object->data_size;
  int bytes = gzread(source, (char *)object->data + object->data_size,
                     space > INT_MAX ? INT_MAX : (unsigned)space);
  if (bytes < 0) {
   int code;const char *message = gzerror(source, &code);
   fprintf(stderr, "%s: %s\n", object->path, message);
   error = code == Z_ERRNO ? -(errno ?: EIO) : -EBADMSG;break;
  }
  if (!bytes) break;
  object->data_size += bytes;
 }
 if (gzclose(source) != Z_OK && !error) error = -EBADMSG;
 /* Retained symbolic identities are non-allocated ELF metadata, not a map
  * or executable input. libbpf continues to own ordinary ELF validation. */
 if (!error && elf_version(EV_CURRENT) != EV_NONE) {
  Elf *elf = elf_memory(object->data, object->data_size);
  size_t strings;
  if (elf && !elf_getshdrstrndx(elf, &strings)) {
   Elf_Scn *section = NULL;GElf_Shdr header;
   while ((section = elf_nextscn(elf, section))) {
    if (!gelf_getshdr(section, &header)) continue;
    const char *name = elf_strptr(elf, strings, header.sh_name);
    if (!name || strcmp(name, ".BPF.koperations")) continue;
    Elf_Data *data = elf_getdata(section, NULL);
    if (data && data->d_size) {
     object->koperations = calloc(1, data->d_size + 1);
     if (!object->koperations) error = -ENOMEM;
     else {memcpy(object->koperations, data->d_buf, data->d_size);object->koperations_size = data->d_size;}
    }
    break;
   }
  }
  elf_end(elf);
 }
 return error;
}

static int load_object_attempt_inner(struct object *object)
{
 int rc = 0;
 /* Libbpf owns both native function section variants and all ordinary
  * program contexts. In particular its standard preparation retains .s.
  */
 struct bpf_program *program;
 char name[BPF_OBJ_NAME_LEN];
 const char *base = strrchr(object->path, '/');
 snprintf(name, sizeof(name), "%s", base ? base + 1 : object->path);
 char *suffix = strchr(name, '.');if (suffix) *suffix = 0;
 struct bpf_object_open_opts options = {.sz=sizeof(options), .object_name=name};
 object->bpf = bpf_object__open_mem(object->data, object->data_size, &options);
 rc = libbpf_get_error(object->bpf);
 if (rc) {object->bpf = NULL;object->load_error = rc;return rc;}
 rc=rt_side_maps_prepare(object->bpf);
 if(rc){object->load_error=rc;return rc;}
 rc = rt_source_native_reuse(object->source_storage, object->bpf);
 if (rc) {object->load_error = rc;return rc;}
 for (size_t i = 0; i < count; ++i)
  if (entries[i].object == object) entries[i].koperations_relocated = false;
 /* In this diagnostic, exact local BTF function IDs select independent
  * prototype verification. Entry IDs, prototypes and instructions stay intact.
  * The verifier still checks every called body after checking the entry.
  */
 object->prototype_functions = 0;
 free(object->prototype_types);object->prototype_types = NULL;
 object->prototype_type_count = 0;
 if (private_prototypes) {
  struct btf *btf = bpf_object__btf(object->bpf);
  object->prototype_type_count = btf ? btf__type_cnt(btf) : 0;
  if (object->prototype_type_count) {
   object->prototype_types = calloc(object->prototype_type_count, 1);
   if (!object->prototype_types) return -ENOMEM;
  }
  for (uint32_t id = 1; btf && id < btf__type_cnt(btf); ++id) {
   struct btf_type *type = (struct btf_type *)btf__type_by_id(btf, id);
   if (!btf_is_func(type) || btf_vlen(type) != BTF_FUNC_STATIC) continue;
   bool entry_type = false;
   bpf_object__for_each_program(program, object->bpf) {
    /* Before relocation, only the object's ELF entry name may be available.
     * This excludes entry definitions; it never rebinds a private call.
     */
    if (!strcmp(btf__name_by_offset(btf, type->name_off), bpf_program__name(program)))
     entry_type = true;
    const struct bpf_func_info *info = bpf_program__func_info(program);
    if (info && !libbpf_get_error(info) && bpf_program__func_info_cnt(program) &&
        info[0].type_id == id) entry_type = true;
   }
   if (entry_type) continue;
   type->info = (type->info & ~0xffffU) | BTF_FUNC_GLOBAL;
   object->prototype_types[id] = 1;
   ++object->prototype_functions;
  }
 }
 /* Table markers use the same provider-BTF layout as component versions. */
 struct bpf_map *map;
 bpf_object__for_each_map(map, object->bpf) {
  if (bpf_map__type(map) == BPF_MAP_TYPE_OPERATIONS) {
   rc = prepare_image_table(object, map);if (rc) return rc;
  }
 }
 bpf_object__for_each_program(program, object->bpf) bpf_program__set_autoload(program, false);
 for (size_t i = 0; i < count; ++i) {
  struct entry *entry = &entries[i];
  if (entry->object != object || entry->load_index != i || entry->load_error) continue;
  program = bpf_object__find_program_by_name(object->bpf, entry->program);
  if (!program) return -ENOENT;
  bpf_program__set_autoload(program, true);
  rc = bpf_program__set_prepare_load_fn(program, prepare_program, (long)entry);
  if (rc) return rc;
  /* The image path takes every definition through the one trusted load, so the
   * verifier's verdict is a label in the measurement and never a byte of the image
   *. Before this,
   * the flag followed the entry's tier, so a verdict moving between verified and
   * trusted changed this program's flags, hence the image and its JIT output.
   *
   * A verify-only run is the exception, and it must stay one: it asks for the
   * verifier's answer, and load_object forces those entries to VERIFIED for exactly
   * that reason. Forcing the trusted flag there would skip the proof KOPS and
   * VERIFIED are measuring. */
  /* A verdict labels the body. Only an explicit verification run requests
   * another normal load; publication does not add an admission policy. */
  unsigned trusted_flag = ((verification_only && !verify_trusted) ||
                          (load_verified_tiers && entry->tier != BPF_PROG_TIER_TRUSTED))
                          ? 0 : BPF_F_TRUSTED_KERNEL;
  unsigned program_flags = bpf_program__flags(program) | BPF_F_EBPFOS_COMPONENT | trusted_flag;
  if (load_verified_tiers && entry->tier != BPF_PROG_TIER_TRUSTED)
   program_flags &= ~BPF_F_TRUSTED_KERNEL;
  bpf_program__set_flags(program, program_flags);
  /* One reusable buffer bounds memory independently of image size. Preserve
   * each rejected program's raw log before reopening the object for retry. */
  if (transaction_loads || entry->automatic || entry->tier == BPF_PROG_TIER_VERIFIED) {
   bpf_program__set_log_buf(program, object->log, VERIFIER_LOG_BYTES);
   /* Stats plus unconditional diagnostics retain scope uses and failures
    * without an instruction trace that can overflow on a successful proof. */
   bpf_program__set_log_level(program, object->diagnostic == entry ? rejection_log_level : 4);
  }
  if (bpf_program__type(program) == BPF_PROG_TYPE_TRACING &&
      bpf_program__expected_attach_type(program) == BPF_TRACE_REPLACE) {
   /* An attach target is for a load that still runs the verifier. On the image path
    * every entry is trusted, so none needs it; a verify-only run keeps the manifest
    * split. The block below still resolves this entry's source identity
    * (`field_proto`, `target_id`), which publication reads. */
   const char *target = entry->target;
   if (entry->table_only) {
    const char *section = bpf_program__section_name(program);
    const char *source = rt_component_source(section);
    if (!source) source = target;
    /* A prepared target/ID is a hint. It can name a peer source method
     * after native symbol renaming; retain this program's source identity. */
    int id = rt_btf_callable_target(source_types, bpf_object__btf(object->bpf), source);
    if (id < 0) {
     uint32_t preferred = 0;
     for (struct image_table *table = tables; table && !entry->field_proto; table = table->next)
      for (size_t m = 0; table->fd >= 0 && m < table->count; ++m) {
       if (table->methods[m].entry != entry) continue;
       uint32_t offset, prototype;
       rc = rt_btf_method_slot(source_types, table->root, table->methods[m].field, &offset, &prototype);
       if (rc) continue; /* Publication diagnoses an invalid binding after load. */
       preferred = rt_btf_prefer_method(source_types,preferred,prototype,bpf_object__btf(object->bpf),source);
       if (rt_btf_method_matches_source(source_types,preferred,bpf_object__btf(object->bpf),source)) {
        entry->field_proto = true;break;
       }
      }
     if (preferred) {
      entry->target_id = preferred;entry->field_proto = true;
     }
    }
    if (entry->field_proto) continue;
    if (id < 0) id = entry->target_id ?: rt_btf_callable_target(source_types, bpf_object__btf(object->bpf), target);
    const struct btf_type *function = id > 0 ? btf__type_by_id(source_types, id) : NULL;
    if (function && btf_is_func(function)) {
     entry->target_id = id;target = btf__name_by_offset(source_types, function->name_off);
    }
   }
   if ((verification_only || load_verified_tiers) && entry->tier != BPF_PROG_TIER_TRUSTED) {
    rc = bpf_program__set_attach_target(program, 0, target);
    if (rc) return rc;
   }
  }
 }
 object->loading = NULL;
 object->log[0] = 0;
 object->load_error = rc = bpf_object__load(object->bpf);
 /* A log the kernel filled to the last byte has no terminator of its own. */
 object->log[VERIFIER_LOG_BYTES - 1] = 0;
 if (rc) return rc;
 if (object->loading && (object->loading->automatic || verification_only)) {
  free(object->loading->verification);
  object->loading->verification = log_text(object->log);
  if (!object->loading->verification) return -ENOMEM;
 }
 object->loading = NULL;
 for (size_t i = 0; i < count; ++i) {
  struct entry *entry = &entries[i];
  if (entry->object != object) continue;
  struct entry *loaded = &entries[entry->load_index];
  /* entry->tier is the manifest's verdict, which the measurement reports by
  * name (docs/measurement.md) and which therefore stays the label. What the
  * kernel actually ran is read below from bpf_prog_info, since those two now
  * differ for every definition the exporter marked verified. Before this, the
  * receipt called the label the loaded tier, so a trusted execution of a
  * verified-labelled body was counted as "verified loaded" (18:40). */
  entry->program_type = loaded->program_type;entry->attach_type = loaded->attach_type;
  entry->program_flags = loaded->program_flags;entry->attach_id = loaded->attach_id;
  entry->prototype_entry_changed = loaded->prototype_entry_changed;
  if (entry != loaded) {
   entry->verified_error = loaded->verified_error;
   entry->rejection_log_level = loaded->rejection_log_level;
   free(entry->rejection);free(entry->verification);
   entry->rejection = loaded->rejection ? strdup(loaded->rejection) : NULL;
   entry->verification = loaded->verification ? strdup(loaded->verification) : NULL;
   if ((loaded->rejection && !entry->rejection) || (loaded->verification && !entry->verification)) return -ENOMEM;
  }
  entry->load_error = loaded->load_error;
  if (entry->load_error) {entry->fd = -1;entry->program_id = 0;continue;}
  entry->fd = bpf_program__fd(bpf_object__find_program_by_name(object->bpf, entry->program));
  struct bpf_prog_info info = {};uint32_t size = sizeof(info);
  if (bpf_prog_get_info_by_fd(entry->fd, &info, &size)) return -errno;

  /* The kernel's answer, not the manifest's label: BPF_PROG_INFO carries the
   * tier the program actually runs at, which is what a receipt about execution
   * must report. The `loaded` line below already prints this same value. */
  entry->execution_tier = info.tier == BPF_PROG_TIER_TRUSTED
                          ? BPF_PROG_TIER_TRUSTED : BPF_PROG_TIER_VERIFIED;
  /* Every entry of this object shares the object's programs, so a non-first
   * row must record its tier too; the printf below stays first-row only. */
  entry->program_id = info.id;
  if (!info.jited_prog_len) {
   object->native_error = -EOPNOTSUPP;
   return object->native_error;
  }
  if (entry->load_index != i) continue;
  printf("loaded\t%s\t%s\t%u\t%u\n", entry->target,
         info.tier == BPF_PROG_TIER_TRUSTED ? "trusted" : "verified", info.id, info.jited_prog_len);
  if (observe_jit) {
   struct rt_bpf_jit_location location;
   int observed = rt_bpf_jit_metadata(entry->fd, entry->program, &location);
   printf("jit\t%s\t%u\t%llx\t%u\t%s\t%d\n", entry->program, info.id,
          (unsigned long long)location.address, location.length,
          location.identity ? location.identity : "unavailable", observed);
  }
 }
 return 0;
}

/* Libbpf can fail while resolving an ELF/BTF extern, before any program's
 * verifier callback runs. Retain its last warning beside the unchanged errno;
 * the existing print callback still receives the original message. */
static struct object *diagnostic_object;
static libbpf_print_fn_t diagnostic_previous_print;
static int record_object_load_warning(enum libbpf_print_level level,
                                     const char *format, va_list arguments)
{
 if (diagnostic_object && level == LIBBPF_WARN) {
  va_list copy;va_copy(copy, arguments);char *message = NULL;
  int written = vasprintf(&message, format, copy);va_end(copy);
  if (written >= 0) {
   free(diagnostic_object->load_diagnostic);
   diagnostic_object->load_diagnostic = message;
  }
 }
 return diagnostic_previous_print ? diagnostic_previous_print(level, format, arguments) : 0;
}
static int load_object_attempt(struct object *object)
{
 /* Borrowed AOT/census protocols keep their own logger and diagnostics. */
 if (!transaction_loads) return load_object_attempt_inner(object);
 free(object->load_diagnostic);object->load_diagnostic = NULL;
 diagnostic_object = object;
 diagnostic_previous_print = libbpf_set_print(record_object_load_warning);
 int result = load_object_attempt_inner(object);
 libbpf_set_print(diagnostic_previous_print);
 diagnostic_previous_print = NULL;diagnostic_object = NULL;
 return result;
}

static int load_object_attempt_disposable(struct object *object)
{
 bool verifier = false;
 for (size_t i = 0; i < count; ++i)
  if (entries[i].object == object && entries[i].tier != BPF_PROG_TIER_TRUSTED) verifier = true;
 if (!load_verified_tiers || !verifier) return load_object_attempt(object);
 if (!attempt) {
  attempt = mmap(NULL, sizeof(*attempt), PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
  if (attempt == MAP_FAILED) {attempt = NULL;return -errno;}
  oom_score_adjust("-1000");
 }
 attempt->rc = -ECHILD;attempt->entry = -1;attempt->load_error = 0;attempt->native_error = 0;
 fflush(stdout);fflush(stderr);
 pid_t child = fork();
 if (child < 0) return -errno;
 if (!child) {
  oom_score_adjust("1000");
  attempt_child = true;
  if (!freopen("/dev/null", "w", stdout) || !freopen("/dev/null", "w", stderr)) _exit(1);
  int rc = load_object_attempt(object);
  attempt->load_error = object->load_error;
  attempt->native_error = object->native_error;
  if (object->loading) attempt->entry = (int)(object->loading - entries);
  attempt->rc = rc;
  _exit(0);
 }
 int status;
 while (waitpid(child, &status, 0) < 0) if (errno != EINTR) return -errno;
 int rc = attempt->rc;
 if (WIFSIGNALED(status))
  fprintf(stderr, "load child\t%s\tended by signal %d\n", object->path, WTERMSIG(status));
 if (!rc) return load_object_attempt(object);
 object->loading = attempt->entry >= 0 ? &entries[attempt->entry] : NULL;
 object->load_error = attempt->load_error ?: rc;
 object->native_error = attempt->native_error;
 return rc;
}

static bool retain_native_object(struct object *object, int rc)
{
 /* Only an observed missing JIT image permits native retention. A generic
  * libbpf/load errno cannot identify a JIT failure: relocation, contracts,
  * missing inputs and resource failures must remain raised pipeline bugs. */
 if (!object->native_error || object->native_error != rc) return false;
 object->native_rejection = *object->log ? log_text(object->log) : strdup(strerror(-rc));
 if (!object->native_rejection) return false;
 object->native_error = rc;
 for (size_t i = 0; i < count; ++i)
  if (entries[i].object == object) entries[i].fd = -1;
 return true;
}

static int load_object(struct object *object)
{
 int rc = read_object(object);
 if (rc) {object->load_error = rc;goto done;}
 /* Allocate Source data once, before opening its consumers. Retried loads
  * and paired exports use the same allocation, with freshly read symbols
  * rebound to its addresses. Its program FD stays open through publication
  * and the existing whole-version FD-holder handoff. */
 rc = object->source_storage ?
  rt_source_native_relocate(object->source_storage, object->data, object->data_size) :
  rt_source_native_prepare(object->data, object->data_size, &object->source_storage);
 if (rc) {object->load_error = rc;goto done;}
 if (verification_only)
  for (size_t i = 0; i < count; ++i) if (entries[i].object == object) {
   entries[i].tier = BPF_PROG_TIER_VERIFIED;entries[i].automatic = false;
  }
 bool frames_read = object->nframes != 0;
 for (size_t i = 0; i < count; ++i)
  if (entries[i].object == object && entries[i].tier == BPF_PROG_TIER_TRUSTED) {
   rc = frames_read ? 0 : read_frames(object);frames_read = true;break;
  }
 if (rc) goto done;
 object->log = mmap(NULL, VERIFIER_LOG_BYTES, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
 if (object->log == MAP_FAILED) {object->log = NULL;rc = -errno;goto done;}
 for (;;) {
  object->load_error = 0;
  rc = load_object_attempt_disposable(object);
  struct entry *failed = object->loading;
  if (!rc || !failed)
   break;
  if (failed->tier != BPF_PROG_TIER_VERIFIED) {
   if (!transaction_loads || verification_only) break;
   /* The trusted load has now answered for this actual entry. Keep its
    * error, and let the same object try every remaining program. No name,
    * size or diagnostic classifier decides which program can publish. */
   failed->load_error = rc;
   free(failed->load_rejection);
   failed->load_rejection = *object->log ? log_text(object->log) : strdup(strerror(-rc));
   if (!failed->load_rejection) {rc = -ENOMEM;break;}
   fprintf(stderr, "program load failure\t%s\t%d\n%s\n", failed->program, rc, failed->load_rejection);
   bool remaining = false;
   for (size_t i = 0; i < count; ++i)
    if (entries[i].object == object && entries[i].load_index == i && !entries[i].load_error)
     remaining = true;
   if (!remaining) break;
   bpf_object__close(object->bpf);object->bpf = NULL;
   object->native_error = 0;
   continue;
  }
  /* Every normal attempt retains its actual failure and diagnostic.
   * Automatic tier selection alone determines whether a retry follows. */
  failed->verified_error = rc;
  failed->rejection_log_level = 4;
  free(failed->rejection);
  failed->rejection = *object->log ? log_text(object->log) : strdup(strerror(-rc));
  if (!failed->rejection) {rc = -ENOMEM;break;}
  /* A failed automatic program-load attempt receives the privileged retry.
   * An errno whitelist cannot distinguish verifier refusal from other load
   * failures. Preserve the real first error; the trusted loader/JIT decides
   * whether the same compiled program can load without the safety proof. */
  if (rejection_log_level != 4) {
   /* The first load owns the tier verdict. A second normal load records
    * only this rejected entry's rotating instruction tail; even ENOSPC
    * here cannot turn a successful proof into a trusted program. */
   bpf_object__close(object->bpf);object->bpf = NULL;
   object->diagnostic = failed;
   int diagnostic_rc = load_object_attempt_disposable(object);
   object->diagnostic = NULL;
   object->native_error = 0;
   if (diagnostic_rc && object->loading == failed && *object->log) {
    char *detail = log_text(object->log);
    if (detail) {
     free(failed->rejection);failed->rejection = detail;
     failed->rejection_log_level = rejection_log_level;
     failed->rejection_log_truncated = diagnostic_rc == -ENOSPC;
    }
   }
  }
  if (verification_only) {object->loading = failed;break;}
  fprintf(stderr, "verified rejection\t%s\t%d\n%s\n", failed->target, rc, failed->rejection);
  failed->tier = BPF_PROG_TIER_TRUSTED;
  bpf_object__close(object->bpf);object->bpf = NULL;
  if (!frames_read) {
   object->load_error = 0;
   rc = read_frames(object);frames_read = true;
   if (rc) break;
  }
 }
 if (!rc) {
  object->loading = NULL;
  rc = rt_source_initializers(object->bpf, object->data, object->data_size);
  if (!rc) rc = rt_source_native_initializers(object->source_storage, object->bpf,
                                             object->data, object->data_size);
 }
 if (rc && *object->log) fprintf(stderr, "load diagnostic\t%s\t%d\n%s\n", object->path, rc, object->log);
 if (rc && keep_native_components && retain_native_object(object, rc)) {
  fprintf(stderr, "retained native component\t%s\t%d\n", object->path, rc);
  bpf_object__close(object->bpf);object->bpf = NULL;
  rc = 0;
 }
done:
 if (object->log) munmap(object->log, VERIFIER_LOG_BYTES);
 object->log = NULL;
 free(object->prototype_types);object->prototype_types = NULL;object->prototype_type_count = 0;
 /* Frame names and load-option arrays are consumed by the synchronous
  * load callbacks, including all verifier/trusted retries above. */
 for (size_t i = 0; i < object->nframes; ++i) free(object->frames[i].name);
 free(object->frames);object->frames = NULL;object->nframes = 0;
 for (size_t i = 0; i < count; ++i) if (entries[i].object == object) {
  free(entries[i].sizes);entries[i].sizes = NULL;
 }
 return rc;
}

static int source_btf(const char *module, struct btf **types)
{
 struct btf *base = btf__load_vmlinux_btf();
 int error = libbpf_get_error(base);
 if (error) return error;
 int fd = rt_btf_source_open(module,base,types);
 if (fd < 0) btf__free(base);
 else if (!*types) *types = base;
 return fd;
}

#include "image_tiers.h"

/* The workload runs behind this loader, so the script's shutdown signal would
 * otherwise reach the loader only: it must arrive at the workload, which is
 * what acts on it (ROS 2 nodes shut down on SIGINT and exit non-zero on the
 * default action). */
static volatile sig_atomic_t forwarded_child;

static void forward_signal(int signal_number)
{
 if (forwarded_child > 0) kill(forwarded_child, signal_number);
}

static void forward_signals(void)
{
 static const int numbers[] = {SIGINT, SIGTERM, SIGHUP, SIGQUIT};
 struct sigaction action = {.sa_handler = forward_signal};
 size_t i;
 sigemptyset(&action.sa_mask);
 action.sa_flags = SA_RESTART;
 for (i = 0; i < sizeof numbers / sizeof *numbers; ++i) sigaction(numbers[i], &action, NULL);
}

int main(int argc, char **argv)
{
 transaction_loads = true;
 const char *module = NULL;char *cgroup = NULL, *result_path = NULL;
 uint64_t process_tree = 0;bool process_scope = false, object_scope = false;
 int arg = 1, rc = 0, link = -1, btf_fd = -1, cgroup_fd = -1;
 struct btf *types = NULL;uint32_t *targets = NULL;int *programs = NULL, *operations = NULL;size_t operations_count = 0;
 struct rlimit workload_files;
 bool restore_files = false;
 bool published = false, restored = false, publication_attempted = false;
 int publication_error = 0, restoration_error = 0, load_error = 0;
 size_t linked_count = 0;
 if (argc > 3 && !strcmp(argv[arg], "--result")) {
  result_path = absolute_result_path(argv[arg+1]);
  if (!result_path) {perror("result path");return 1;}
  arg += 2;
 }
 if (argc > arg && !strcmp(argv[arg], "--compact-receipt")) {compact_receipt = true;++arg;}
 if (argc > arg && !strcmp(argv[arg], "--jit-metadata")) {observe_jit = true;++arg;}
 if (argc > arg && !strcmp(argv[arg], "--load-verified-tiers")) {load_verified_tiers = true;++arg;}
 if (argc > arg && !strcmp(argv[arg], "--keep-native")) {keep_native_components = true;++arg;}
 /* Accept the old spelling without restoring its withdrawn publication gate. */
 if (argc > arg && !strcmp(argv[arg], "--verified-only")) ++arg;
 unsigned reclamation_seconds = 0;
 if (argc > arg+1 && !strcmp(argv[arg], "--reclaim-after")) {
  reclamation_seconds = (unsigned)strtoul(argv[arg+1], NULL, 10);arg += 2;
 }
 if (argc > arg+1 && !strcmp(argv[arg], "--module")) {module = argv[arg+1];arg += 2;}
 if (argc > arg+1 && !strcmp(argv[arg], "--cgroup")) {
  cgroup = realpath(argv[arg+1], NULL);
  if (!cgroup) {perror("cgroup");return 1;}
  arg += 2;
 }
 if (argc > arg+1 && !strcmp(argv[arg], "--process-tree")) {
  process_scope = true;process_tree = strtoull(argv[arg+1], NULL, 10);arg += 2;
 }
 if (argc > arg && !strcmp(argv[arg], "--objects")) {object_scope = true;++arg;}
 if (argc < arg+3 || strcmp(argv[arg+1], "--")) {
  fprintf(stderr, "usage: image-link [--result PATH] [--compact-receipt] [--jit-metadata] [--load-verified-tiers] [--keep-native] [--verified-only] [--reclaim-after SECONDS] [--module NAME] [--cgroup PATH] [--process-tree PID] [--objects] IMAGE.tsv -- COMMAND [ARG...]\n");free(cgroup);return 2;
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
 rc = read_function_members();
 if (rc) goto done;
 btf_fd = source_btf(module, &types);
 if (btf_fd < 0) {rc = btf_fd;goto done;}
 source_fd = btf_fd;source_types = types;
 rc = read_tables();if (rc) goto done;
 if (cgroup) {
  cgroup_fd = open(cgroup, O_RDONLY | O_DIRECTORY | O_CLOEXEC);
  if (cgroup_fd < 0) {rc = -errno;goto done;}
 }
 targets = calloc(count, sizeof(*targets));programs = calloc(count, sizeof(*programs));
 if (!targets || !programs || count > UINT32_MAX) {rc = -ENOMEM;goto done;}
 size_t loaded_objects = 0;
 for (struct object *object = objects; object; object = object->next) {
  printf("loading\t%s\n", object->path);
  rc = load_object(object);
  if (rc) {
   /* One object's load failure is that object's result, not the batch's.
    * Its entries keep no program, so the per-function receipt reports them
    * as pipeline bugs with this errno, and the next object still loads.
    * Before this the first failing object ended the whole batch: in the
    * 2026-11-15 isolation live run one bad object of fourteen left twelve
    * definitions without a result, so one guest per batch could discover
    * only one bad object and the measurement had to bisect to single
    * definitions (audit 2026-11-15 23:00, finding 1). A batch whose every
    * object fails stays fatal: there is nothing to publish. */
   fprintf(stderr, "pipeline bug: load %s: %s (%d)\n", object->path, strerror(-rc), rc);
   if (!load_error) load_error = rc;
   object->load_error = rc;
   /* An info-query failure can follow successful loads. libbpf closes
    * those descriptors below, so discard them before another object can
    * reuse their numbers and before writing per-definition receipts. */
   for (size_t i = 0; i < count; ++i) if (entries[i].object == object) {
    entries[i].fd = -1;entries[i].program_id = 0;
   }
   rc = 0;
   bpf_object__close(object->bpf);object->bpf = NULL;
   free(object->data);object->data = NULL;
   continue;
  }
  ++loaded_objects;
  for (size_t i = 0; i < count; ++i)
   if (entries[i].object == object && entries[i].load_error && !load_error)
    load_error = entries[i].load_error;
  /* Keep each finished object's answer on disk: the receipt below is
   * written once, at the end, so a guest killed by its own OOM killer
   * (2,404 of 11-15's 8,808 live guests) exported none, and every
   * definition in the piece lost its result. A per-object write costs the
   * piece's own size each time, which the tmpfs output holds for a
   * thousand definitions. Publication below updates it once more. */
  if (result_path && receipt_due())
   write_tier_result(result_path, rc, false, false, (cgroup || process_scope || object_scope) ? "kernel_rule" : "entry_link",
                     false, 0, 0);
  if (object->native_error) {free(object->data);object->data = NULL;continue;}
  /* The program descriptors retain the kernel programs, maps and BTF. Drop
   * libbpf's userspace relocation/type data before opening the next object;
   * retaining a vmlinux BTF copy per component does not scale to the image. */
  for (size_t i = 0; i < count; ++i) if (entries[i].object == object) {
   /* An entry whose program did not load has no fd; duping -1 failed with
    * EBADF and ended the whole piece, so a batch of 924 definitions whose
    * four healthy sibling objects had loaded published nothing
    * (aot/batch-000-c00, 2026-11-15). Only a real fd is duped. */
   if (entries[i].fd < 0) continue;
   int fd = fcntl(entries[i].fd, F_DUPFD_CLOEXEC, 0);
   if (fd < 0) {rc = -errno;goto done;}
   entries[i].fd = fd;entries[i].fd_owned = true;
  }
  bpf_object__close(object->bpf);object->bpf = NULL;
  free(object->data);object->data = NULL;
 }
 /* A link publishes programs; a batch that loaded none has nothing to
  * publish and keeps the first object's failure as its own result. */
 if (!loaded_objects) {rc = load_error ?: -EINVAL;goto done;}
 for (size_t i = 0; i < count; ++i) {
  if (entries[i].fd < 0 || entries[i].table_only) continue;
  entries[i].target_binding_attempted = true;
  int id = entries[i].target_id ?: btf__find_by_name_kind(types, entries[i].target, BTF_KIND_FUNC);
  if (id < 0) {
   /* One unbound target is that definition's result, not the batch's: the
    * receipt names its target_binding error and every other definition in
    * the same piece still publishes. Ending the batch on it left a whole
    * piece unlinked in 2026-11-15 (aot/batch-000-c00: 5 objects loaded,
    * 4 published, 924 definitions with no publication at all). */
   fprintf(stderr, "native target %s: %s (%d)\n", entries[i].target, strerror(-id), id);
   entries[i].target_binding_error = id;
   continue;
  }
  targets[i] = id;
  entries[i].target_id = id;
 }
 for (size_t i = 0; i < count; ++i) if (entries[i].fd >= 0 && !entries[i].table_only &&
                                         !entries[i].target_binding_error) {
  targets[linked_count] = targets[i];programs[linked_count++] = entries[i].fd;
 }
 rc = populate_image_tables(&operations, &operations_count);
 /* A failed operations table keeps its diagnostic and is omitted. Text
  * entries and independently populated tables still publish together. */
 if (rc) {if (!load_error) load_error = rc;rc = 0;}
 /* Operations-only versions deliberately have no task-entry replacement. */
 if (cgroup || process_scope || object_scope) {
  struct bpf_kernel_rule_function *functions = calloc(linked_count ? linked_count : 1,sizeof(*functions));
  if (!functions) {rc = -ENOMEM;goto done;}
  for (size_t i = 0; i < linked_count; ++i)
   functions[i] = (struct bpf_kernel_rule_function){.btf_obj_fd=btf_fd,.btf_id=targets[i],.prog_fd=programs[i]};
  struct bpf_kernel_rule_version version = {.function_count=linked_count,
#ifdef BPF_KERNEL_RULE_SCOPED_FUNCTIONS
   /* Earlier captured kernels require this bit with their matching UAPI. */
   .function_flags=BPF_KERNEL_RULE_SCOPED_FUNCTIONS,
#endif
   .function_btf_ids=(uintptr_t)functions,
   .operations_count=operations_count,.operations_fds=(uintptr_t)operations};
  publication_attempted = true;
  int64_t begin = observe_jit ? observation_ns() : -1;
  link = object_scope ? rt_object_rule_create(process_scope ? "bpf_kernel_rule_task_under" : NULL,
                         process_tree, &version, 1, cgroup ? cgroup_fd : 0, NULL, 0) :
         process_scope ? rt_process_rule_create(process_tree, &version, 1, cgroup ? cgroup_fd : 0, NULL, 0) :
                        rt_cgroup_rule_create(cgroup_fd, &version, 1, NULL, 0);
  if (observe_jit) observe_control("publish", begin);
  free(functions);
 } else {
  struct rt_entry_objects objects = {.target_fd=btf_fd,.targets=targets,.programs=programs,
   .count=linked_count,.operations=operations,.operations_count=operations_count};
  publication_attempted = true;
  int64_t begin = observe_jit ? observation_ns() : -1;
  link = rt_entry_objects_link(&objects);
  if (observe_jit) observe_control("publish", begin);
 }
 if (link < 0) {rc = publication_error = -errno;goto done;}
 printf("linked\t%zu\n", linked_count);
 published = true;
 /* The child announces readiness after this receipt describes the actual
  * published tables. A controller can retain their existing map FDs before
  * detaching the staging scope, just as it retains the program FDs. */
 if (result_path) write_tier_result(result_path, 0, true, false,
     (cgroup || process_scope || object_scope) ? "kernel_rule" : "entry_link", true, 0, 0);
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
 forwarded_child = child;
 forward_signals();
 int status;
 while (waitpid(child, &status, 0) < 0) if (errno != EINTR) {rc = -errno;goto done;}
 forwarded_child = 0;
 rc = WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
done:
 /* Successful siblings still publish and restore, while the batch retains
  * its failing exit status and each failed definition's load error. */
 if (!rc && load_error) rc = load_error;
 if (link >= 0) {
  int64_t begin = observe_jit ? observation_ns() : -1;
  if (bpf_link_detach(link)) {restoration_error = -errno;perror("detach");if (!rc) rc = restoration_error;}
  else {printf("restored\t%zu\n", linked_count);restored = true;}
  if (observe_jit) observe_control("detach", begin);
  close(link);
 }
 if (result_path) {
  int report = write_tier_result(result_path, rc, published, restored,
                               (cgroup || process_scope || object_scope) ? "kernel_rule" : "entry_link",
                               publication_attempted, publication_error, restoration_error);
  if (report && !rc) rc = report;
 }
 free_function_members();
 ebpfos_field_authority_close(field_authority);field_authority = NULL;
 for (size_t i = 0; i < count; ++i) {
  if (entries[i].fd_owned) close(entries[i].fd);
  free(entries[i].program);free(entries[i].target);
  free(entries[i].rejection);free(entries[i].verification);
  free(entries[i].load_rejection);
 }
 for (struct object *object = objects, *next; object; object = next) {
  next = object->next;bpf_object__close(object->bpf);free(object->data);
  rt_source_native_close(object->source_storage);
  free(object->native_rejection);free(object->load_diagnostic);free(object->koperations);
  free(object->path);free(object->frames_path);free(object);
 }
 for (struct image_table *table = tables, *next; table; table = next) {
  next = table->next;
  if (table->fd >= 0) close(table->fd);
  for (size_t i = 0; i < table->count; ++i) {free(table->methods[i].field);free(table->methods[i].marker);}
  free(table->methods);free(table->name);free(table->section);free(table);
 }
 free(operations);free(targets);free(programs);free(koperation_shifts);
 struct btf *base = module && types && !libbpf_get_error(types) ? (struct btf *)btf__base_btf(types) : NULL;
 if (!libbpf_get_error(types)) btf__free(types);
 btf__free(base);if (btf_fd > 0) close(btf_fd);
 if (cgroup_fd >= 0) close(cgroup_fd);
 free(cgroup);free(result_path);
 /* All references held by this loader are closed. A successful ID lookup
  * observes some remaining kernel reference; absence alone does not prove
  * the executable allocation has passed its final reclamation grace period. */
 if (observe_jit) for (size_t i = 0; i < count; ++i)
  if (entries[i].program_id && entries[i].load_index == i) {
   int fd = bpf_prog_get_fd_by_id(entries[i].program_id);
   int query = fd < 0 ? -errno : 0;
   if (fd >= 0) close(fd);
   printf("program_id_lookup\t%u\t%d\n", entries[i].program_id, query);
  }
 if (observe_jit && reclamation_seconds) for (size_t i = 0; i < count; ++i)
  if (entries[i].program_id && entries[i].load_index == i) {
   /* A released program's id disappears after its final grace period; a
    * live reference keeps it findable. Waiting outside every loader
    * reference is what distinguishes the two. */
   int64_t wait = observation_ns();
   sleep(reclamation_seconds);
   int fd = bpf_prog_get_fd_by_id(entries[i].program_id);
   int query = fd < 0 ? -errno : 0;
   if (fd >= 0) close(fd);
   printf("program_id_reclaimed\t%u\t%d\t%lld\n", entries[i].program_id, query,
          (long long)((observation_ns() - wait) / 1000000));
  }
 free(entries);
 if (rc < 0) {fprintf(stderr, "image-link: %s (%d)\n", strerror(-rc), rc);return 1;}
 return rc;
}
