// SPDX-License-Identifier: GPL-2.0-only
/* Transaction receipts. No code here runs on a kernel call path. */
#include <sys/mman.h>
#include <sys/stat.h>

struct function_member { char *name, *reason; const char *scope; size_t scope_size; struct entry *entry; };
static struct function_member *function_members;
static size_t nfunction_members;
static char *function_member_data;
static size_t function_member_size;

static char *absolute_result_path(const char *path)
{
 if (*path == '/') return strdup(path);
 char *cwd = getcwd(NULL, 0), *result = NULL;
 if (cwd && asprintf(&result, "%s/%s", cwd, path) < 0) result = NULL;
 free(cwd);return result;
}

static void json_string(FILE *file, const char *value)
{
 fputc('"', file);
 for (const unsigned char *p = (const void *)(value ?: ""); *p; ++p) {
  if (*p == '"' || *p == '\\') {fputc('\\', file);fputc(*p, file);}
  else if (*p < 32 || *p >= 127) fprintf(file, "\\u%04x", *p);
  else fputc(*p, file);
 }
 fputc('"', file);
}

static int compare_members(const void *left, const void *right)
{
 const struct function_member *a = left, *b = right;
 return strcmp(a->name, b->name);
}

static int append_member(const char *name, struct entry *entry, const char *reason, const char *scope, size_t scope_size)
{
 struct function_member *grown = reallocarray(function_members, nfunction_members + 1, sizeof(*grown));
 if (!grown) return -ENOMEM;
 function_members = grown;
 struct function_member *member = &function_members[nfunction_members++];
 *member = (struct function_member){.name=strdup(name), .reason=strdup(reason),
  .scope=scope, .scope_size=scope_size, .entry=entry};
 return member->name && member->reason ? 0 : -ENOMEM;
}

static int read_function_members(void)
{
 FILE *file = fopen("functions.tsv", "re");
 if (!file) {
  if (errno != ENOENT) return -errno;
  for (size_t i = 0; i < count; ++i) {
   int rc = append_member(entries[i].target, &entries[i], "", NULL, 0);
   if (rc) return rc;
  }
 } else {
  struct stat info;
  if (fstat(fileno(file), &info)) {int rc = -errno;fclose(file);return rc;}
  function_member_size = info.st_size;
  if (function_member_size) {
   /* The staged metadata is immutable. Reference its file pages instead of
    * retaining another heap copy of every source-scope JSON record. */
   function_member_data = mmap(NULL, function_member_size, PROT_READ, MAP_PRIVATE, fileno(file), 0);
   if (function_member_data == MAP_FAILED) {
    int rc = -errno;function_member_data = NULL;fclose(file);return rc;
   }
  }
  char *line = NULL;int rc = 0;size_t offset = 0;
  while (offset < function_member_size) {
   const char *begin = function_member_data + offset, *end = function_member_data + function_member_size;
   const char *next = memchr(begin, '\n', end-begin);
   if (!next) next = end;
   const char *row_end = memchr(begin, '\r', next-begin);
   if (!row_end) row_end = next;
   const char *scope = begin;
   for (unsigned i = 0; i < 4; ++i) {
    scope = memchr(scope, '\t', row_end-scope);
    if (!scope) break;
    ++scope;
   }
   /* New rows identify the target as well as the shared callable. Legacy
    * rows end the prefix here; JSON escapes tabs, so its opaque suffix
    * cannot be mistaken for another manifest field. */
   const char *target_end = scope ? memchr(scope, '\t', row_end-scope) : NULL;
   if (target_end) scope = target_end + 1;
   /* Only the short binding prefix needs the mutable field parser. The
    * potentially large JSON suffix stays in the staged file mapping. */
   free(line);line = strndup(begin, (scope ?: row_end)-begin);
   if (!line) {rc = -ENOMEM;break;}
   char *cursor = line, *name = strsep(&cursor, "\t"), *object = strsep(&cursor, "\t"),
        *program = strsep(&cursor, "\t"), *reason = strsep(&cursor, "\t"),
        *target = target_end ? strsep(&cursor, "\t") : NULL;
   if (!name || !*name || !object || !program || !reason) {rc = -EINVAL;break;}
   struct entry *entry = NULL;
   if (strcmp(object, "-")) {
    for (size_t i = 0; i < count; ++i)
     if (!strcmp(entries[i].object->path, object) && !strcmp(entries[i].program, program) &&
         (!target || !strcmp(entries[i].target, target))) {entry = &entries[i];break;}
    if (!entry) {rc = -ENOENT;break;}
   }
   rc = append_member(name, entry, reason, scope, scope ? row_end-scope : 0);
   if (rc) break;
   offset = next-function_member_data + (next < end);
  }
  free(line);fclose(file);
  if (rc) return rc;
 }
 qsort(function_members, nfunction_members, sizeof(*function_members), compare_members);
 return 0;
}

static unsigned member_tier(const struct function_member *member)
{
 if (!member->entry) return 2;
 if (member->entry->fd < 0) {
  if (member->entry->object->native_error) return 2;
  return 3;
 }
 return member->entry->tier == BPF_PROG_TIER_TRUSTED ? 1 : 0;
}

static bool entry_bound(const struct entry *entry)
{
 if (entry->fd < 0) return false;
 /* A target the image's BTF could not bind has no publication of its own;
  * the loader names its binding error and publishes its siblings. */
 if (entry->target_binding_error) return false;
 if (!entry->table_only) return true;
 for (struct image_table *table = tables; table; table = table->next)
  for (size_t i = 0; table->fd >= 0 && i < table->count; ++i)
   if (table->methods[i].entry == entry) return true;
 return false;
}

static void entry_receipt(FILE *file, const struct entry *entry,
 const char *mechanism, bool attempted, bool published, bool restored)
{
 fprintf(file, "{\"target\":");json_string(file, entry->target);
 fputs(",\"object\":", file);json_string(file, entry->object->path);
 const struct entry *loaded = &entries[entry->load_index];
 fprintf(file, ",\"load_error\":%d", loaded->load_error ?: entry->object->load_error);
 fprintf(file, ",\"program\":");json_string(file, entry->program);
 fprintf(file, ",\"program_id\":%u,\"target_btf_id\":%u", entry->program_id, entry->target_id);
 fputs(",\"target_binding\":", file);
 if (!entry->target_binding_attempted) fputs("null", file);
 else fprintf(file, "{\"error\":%d}", entry->target_binding_error);
 /* A load verdict alone says nothing about publication. A callable can
  * join through a prepared table field without a text target. An unbound
  * load still has no publication evidence. The transaction outcome follows
  * actual table population and link creation, including workload failures. */
 fputs(",\"publication\":", file);
 if (!attempted || !entry_bound(entry)) fputs("null", file);
 else {
  fputs("{\"mechanism\":", file);json_string(file, mechanism);
  fprintf(file, ",\"published\":%s,\"restored\":%s}",
   published && entry->fd >= 0 ? "true" : "false",
   restored && entry->fd >= 0 ? "true" : "false");
 }
 fprintf(file, ",\"tier\":");json_string(file, entry->fd < 0 ?
         entry->object->native_error ? "native" :
         "pipeline_bug" :
         entry->tier == BPF_PROG_TIER_TRUSTED ? "trusted" : "verified");
 /* The verdict label above is the ledger. The kernel's own answer is reported
  * beside it, because since every definition loads trusted the two differ and
  * only this one says what executed (USECASE, 2026-11-14 18:40). */
 if (entry->fd >= 0) {
  fprintf(file, ",\"execution_tier\":");
  json_string(file, entry->execution_tier == BPF_PROG_TIER_TRUSTED ? "trusted" : "verified");
 }
 fprintf(file, ",\"context\":{\"program_type\":%u,\"attach_type\":%u,\"flags\":%u,\"attach_btf_id\":%u}",
         entry->program_type, entry->attach_type, entry->program_flags, entry->attach_id);
 fprintf(file, ",\"verified_error\":%d,\"rejection\":", entry->verified_error);
 if (entry->rejection) json_string(file, entry->rejection);else fputs("null", file);
 fputs(",\"verifier_log\":", file);
 if (entry->verification) json_string(file, entry->verification);else fputs("null", file);
 fputs(",\"load_rejection\":", file);
 const char *load_rejection = loaded->load_rejection;
 if (!load_rejection && (loaded->load_error || entry->object->load_error))
  load_rejection = entry->object->load_diagnostic;
 if (load_rejection) json_string(file, load_rejection);else fputs("null", file);
 fprintf(file, ",\"native_error\":%d,\"native_rejection\":", entry->object->native_error);
 if (entry->object->native_rejection) json_string(file, entry->object->native_rejection);else fputs("null", file);
 fputc('}', file);
}

static int write_tier_result(const char *path, int rc, bool published, bool restored,
 const char *mechanism, bool attempted, int publication_error, int restoration_error)
{
 FILE *file = fopen(path, "we");
 if (!file) return -errno;
 const char *tiers[] = {"verified", "trusted", "native", "pipeline_bug", "refused"};
 size_t counts[5] = {}, loaded[2] = {}, bound = 0;
 for (size_t i = 0; i < count; ++i) {
  if (entries[i].fd >= 0 && entries[i].load_index == i)
   /* What the load answered, not the manifest's label: this count says what
    * ran, and since every definition loads trusted the two now differ.
    * USECASE found this reporting verified 1 / trusted 0 for runs whose
    * programs all executed trusted (2026-11-14 18:40). */
   ++loaded[entries[i].execution_tier == BPF_PROG_TIER_TRUSTED ? 1 : 0];
  if (entry_bound(&entries[i])) ++bound;
 }
 size_t operation_tables = 0;
 for (struct image_table *table = tables; table; table = table->next) {
  if (table->populated) ++operation_tables;
 }
 fprintf(file, "{\"linked_operations\":%zu,\"restored_operations\":%zu,",
         published ? operation_tables : 0, restored ? operation_tables : 0);
 fprintf(file, "\"returncode\":%d,\"linked_entries\":%zu,\"restored_entries\":%zu,"
         "\"loaded_programs\":{\"verified\":%zu,\"trusted\":%zu}",
         rc, published ? bound : 0, restored ? bound : 0, loaded[0], loaded[1]);
 fprintf(file, ",\"publication_attempted\":%s,\"publication_error\":%d,\"restoration_error\":%d,\"operations_tables\":[",
         attempted ? "true" : "false", publication_error, restoration_error);
 bool first_table = true;
 for (struct image_table *table = tables; table; table = table->next) {
  struct bpf_map_info info = {};uint32_t bytes = sizeof(info);
  int query = table->fd < 0 ? -EBADF : bpf_map_get_info_by_fd(table->fd, &info, &bytes);
  if (!first_table) fputc(',', file);first_table = false;
  fputs("{\"name\":", file);json_string(file, table->name);
  fprintf(file, ",\"target_id\":%u,\"map_id\":%u,\"populated\":%s,\"population_error\":%d,\"map_info_error\":%d}",
      table->root, info.id, table->populated ? "true" : "false", table->population_error,
      table->fd < 0 ? -EBADF : query ? -errno : 0);
 }
 fputs("]", file);
 if (compact_receipt) {
  fputs(",\"entry_loads\":[", file);
  for (size_t i = 0; i < count; ++i) {
   if (i) fputc(',', file);
   entry_receipt(file, &entries[i], mechanism, attempted, published, restored);
  }
  fputs("]", file);
 }
 fputs(",\"functions\":[", file);
 for (size_t i = 0; i < nfunction_members;) {
  size_t end = i + 1;unsigned tier = member_tier(&function_members[i]);
  while (end < nfunction_members && !strcmp(function_members[i].name, function_members[end].name)) {
   unsigned copy = member_tier(&function_members[end++]);
   if (copy > tier) tier = copy;
  }
  ++counts[tier];
  if (i) fputc(',', file);
  fputs("{\"function\":", file);json_string(file, function_members[i].name);
  fputs(",\"tier\":", file);json_string(file, tiers[tier]);
  fputs(",\"copies\":[", file);
  for (size_t j = i; j < end; ++j) {
   if (j != i) fputc(',', file);
   if (function_members[j].entry) {
    if (compact_receipt)
     fprintf(file,"{\"load_ref\":%zu",(size_t)(function_members[j].entry-entries));
    else {
     fputs("{\"load\":", file);entry_receipt(file, function_members[j].entry, mechanism, attempted, published, restored);
    }
    if (*function_members[j].reason) {
     fputs(",\"reason\":", file);json_string(file, function_members[j].reason);
    }
    fputs(",\"scope_record\":", file);
    if (function_members[j].scope) fwrite(function_members[j].scope, 1, function_members[j].scope_size, file);
    else fputs("null", file);
    fputc('}', file);
   }
   else {fputs("{\"tier\":\"native\",\"reason\":", file);json_string(file, function_members[j].reason);fputc('}', file);}
  }
  fputs("]}", file);i = end;
 }
 fprintf(file, "],\"function_counts\":{\"verified\":%zu,\"trusted\":%zu,\"native\":%zu},\"refused\":%zu,\"pipeline_bugs\":%zu}\n",
         counts[0], counts[1], counts[2], counts[4], counts[3]);
 int result = ferror(file) ? -EIO : 0;
 if (fclose(file) && !result) result = -errno;
 printf("functions\tverified\t%zu\ttrusted\t%zu\tnative\t%zu\tpipeline_bugs\t%zu\trefused\t%zu\n",
        counts[0], counts[1], counts[2], counts[3], counts[4]);
 return result;
}

static void free_function_members(void)
{
 for (size_t i = 0; i < nfunction_members; ++i) {free(function_members[i].name);free(function_members[i].reason);}
 free(function_members);
 if (function_member_data) munmap(function_member_data, function_member_size);
}
