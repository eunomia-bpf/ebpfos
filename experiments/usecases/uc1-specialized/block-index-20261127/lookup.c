/* SPDX-License-Identifier: GPL-2.0-only */
#define _GNU_SOURCE
#include "format.h"
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

static uint64_t now_ns(void)
{ struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec; }
static void value_for(uint64_t key, unsigned char value[64])
{
 for (unsigned int i = 0; i < 8; i++) {
  uint64_t word = key + (i + 1ULL) * 0x0101010101010101ULL;
  memcpy(value + 8 * i, &word, 8);
 }
}
static int block_read(int fd, struct ix_node *node, uint64_t sector)
{
 ssize_t n = pread(fd, node, IX_BLOCK, (off_t)(sector * 512));
 return n == IX_BLOCK ? 0 : (n < 0 ? errno : EIO);
}
static int lookup(int fd, unsigned int index, struct ix_node *node,
                  unsigned char value[64], int completion, uint64_t *reads)
{
 uint64_t key = ix_query_key(index), sector = (IX_ALIAS_BASE + index) * 8;
 for (unsigned int step = 0; step < IX_LEVELS; step++) {
  int error = block_read(fd, node, sector);
  (*reads)++;
  if (error) return error;
  if (node->h.magic != IX_MAGIC) return EILSEQ;
  if (!node->h.level) {
   if (node->h.count != IX_LEAF_KEYS || key < node->h.first_key ||
       key - node->h.first_key >= IX_LEAF_KEYS) return EILSEQ;
   struct ix_record *r = &node->u.record[key - node->h.first_key];
   if (r->key != key) return EILSEQ;
   memcpy(value, r->value, 64);
   return 0;
  }
  if (completion) return ENODATA; /* The requested offload did not return a leaf. */
  if (node->h.count != IX_FANOUT) return EILSEQ;
  unsigned int child;
  for (child = 0; child < IX_FANOUT; child++)
   if (key < node->u.branch[child].end_key) break;
  if (child == IX_FANOUT) return EILSEQ;
  sector = node->u.branch[child].sector;
 }
 return ELOOP;
}
struct worker {
 int fd, completion, error;
 unsigned int id;
 uint64_t count, completed, reads, mismatches;
 const unsigned char *oracle;
 uint64_t *latency;
 unsigned char *oracle_out;
};
static void *lookups(void *opaque)
{
 struct worker *w = opaque;
 struct ix_node *node = NULL;
 w->error = posix_memalign((void **)&node, IX_BLOCK, IX_BLOCK);
 if (w->error) return NULL;
 for (uint64_t i = w->id; i < w->count; i += IX_WORKERS) {
  unsigned int key_index = i % IX_QUERIES;
  unsigned char value[64], expected[64];
  uint64_t before = now_ns();
  int error = lookup(w->fd, key_index, node, value, w->completion, &w->reads);
  if (w->latency) w->latency[i] = now_ns() - before;
  if (error) { w->error = error; break; }
  if (w->oracle_out) {
   value_for(ix_query_key(key_index), expected);
   if (memcmp(value, expected, 64)) w->mismatches++;
   memcpy(w->oracle_out + 64 * key_index, value, 64);
  } else if (memcmp(value, w->oracle + 64 * key_index, 64)) w->mismatches++;
  w->completed++;
 }
 free(node);
 return NULL;
}
struct creator { int fd, error; unsigned int id; };
static void *create_nodes(void *opaque)
{
 struct creator *c = opaque;
 struct ix_node *node = NULL;
 c->error = posix_memalign((void **)&node, IX_BLOCK, IX_BLOCK);
 if (c->error) return NULL;
 uint64_t first = 0, width = 1, span = IX_KEYS;
 for (unsigned int depth = 0; depth < IX_LEVELS; depth++) {
  for (uint64_t pos = c->id; pos < width; pos += IX_WORKERS) {
   uint64_t id = first + pos;
   memset(node, 0, IX_BLOCK);
   node->h.magic = IX_MAGIC; node->h.level = IX_LEVELS - depth - 1;
   node->h.first_key = pos * span;
   node->h.count = node->h.level ? IX_FANOUT : IX_LEAF_KEYS;
   if (node->h.level) {
    for (unsigned int k = 0; k < IX_FANOUT; k++) {
     node->u.branch[k].end_key = node->h.first_key + (k + 1) * (span / IX_FANOUT);
     node->u.branch[k].sector = (id * IX_FANOUT + 2 + k) * 8;
    }
   } else {
    node->h.next_leaf = pos + 1 < width ? (id + 2) * 8 : 0;
    for (unsigned int k = 0; k < IX_LEAF_KEYS; k++) {
     node->u.record[k].key = node->h.first_key + k;
     value_for(node->u.record[k].key, node->u.record[k].value);
    }
   }
   if (pwrite(c->fd, node, IX_BLOCK, (off_t)((id + 1) * IX_BLOCK)) != IX_BLOCK) {
    c->error = errno ? errno : EIO; free(node); return NULL;
   }
  }
  first += width; width *= IX_FANOUT; span /= IX_FANOUT;
 }
 free(node);
 return NULL;
}
static int create(const char *path)
{
 int fd = open(path, O_CREAT | O_RDWR | O_TRUNC, 0600);
 if (fd < 0) return errno;
 uint64_t bytes = (IX_ALIAS_BASE + IX_QUERIES) * IX_BLOCK;
 if (ftruncate(fd, bytes)) return errno;
 pthread_t threads[IX_WORKERS]; struct creator c[IX_WORKERS]; int error = 0;
 for (unsigned int i = 0; i < IX_WORKERS; i++) {
  c[i] = (struct creator){ .fd = fd, .id = i };
  int e = pthread_create(&threads[i], NULL, create_nodes, &c[i]);
  if (e) { fprintf(stderr, "pthread_create: %s\n", strerror(e)); exit(1); }
 }
 for (unsigned int i = 0; i < IX_WORKERS; i++) {
  pthread_join(threads[i], NULL); if (c[i].error) error = c[i].error;
 }
 struct ix_node *root = NULL;
 if (!error) error = posix_memalign((void **)&root, IX_BLOCK, IX_BLOCK);
 if (!error) error = block_read(fd, root, 8);
 for (unsigned int i = 0; !error && i < IX_QUERIES; i++) {
  root->h.query_key = ix_query_key(i); root->h.query_root = 1;
  if (pwrite(fd, root, IX_BLOCK, (off_t)((IX_ALIAS_BASE + i) * IX_BLOCK)) != IX_BLOCK)
   error = errno ? errno : EIO;
 }
 if (!error && fsync(fd)) error = errno;
 free(root); close(fd);
 printf("{\"bytes\":%" PRIu64 ",\"levels\":%u,\"fanout\":%u,\"keys\":%llu,\"query_keys\":%u,\"error\":%d}\n",
        bytes, IX_LEVELS, IX_FANOUT, IX_KEYS, IX_QUERIES, error);
 return error;
}
static int compare(const void *a, const void *b)
{ uint64_t x = *(const uint64_t *)a, y = *(const uint64_t *)b; return (x > y) - (x < y); }
int main(int argc, char **argv)
{
 if (argc == 3 && !strcmp(argv[1], "--create")) return create(argv[2]) ? 1 : 0;
 int oracle_mode = argc == 4 && !strcmp(argv[1], "--oracle");
 if (!oracle_mode && !(argc == 7 && !strcmp(argv[1], "--run"))) {
  fprintf(stderr, "usage: --create FILE | --oracle DEVICE VALUES | --run DEVICE VALUES plain|completion COUNT LABEL\n");
  return 2;
 }
 if (!oracle_mode && strcmp(argv[4], "plain") && strcmp(argv[4], "completion")) return 2;
 int fd = open(argv[2], O_RDONLY | O_DIRECT);
 if (fd < 0) { perror("open O_DIRECT"); return 1; }
 unsigned char *oracle = calloc(IX_QUERIES, 64);
 if (!oracle) return 1;
 uint64_t count = oracle_mode ? IX_QUERIES : strtoull(argv[5], NULL, 10);
 if (!count || count > 16777216) return 2;
 if (!oracle_mode) {
  int input = open(argv[3], O_RDONLY);
  if (input < 0 || read(input, oracle, IX_QUERIES * 64) != IX_QUERIES * 64) return 1;
  close(input);
 }
 prctl(PR_SET_NAME, "btree-kv", 0, 0, 0);
 uint64_t *latency = oracle_mode ? NULL : calloc(count, sizeof(*latency));
 if (!oracle_mode && !latency) return 1;
 pthread_t threads[IX_WORKERS]; struct worker w[IX_WORKERS]; uint64_t begin = now_ns();
 for (unsigned int i = 0; i < IX_WORKERS; i++) {
  w[i] = (struct worker){ .fd = fd, .id = i, .count = count,
    .completion = !oracle_mode && !strcmp(argv[4], "completion"),
    .oracle = oracle, .oracle_out = oracle_mode ? oracle : NULL, .latency = latency };
  int e = pthread_create(&threads[i], NULL, lookups, &w[i]);
  if (e) { fprintf(stderr, "pthread_create: %s\n", strerror(e)); return 1; }
 }
 uint64_t completed = 0, reads = 0, mismatches = 0; int error = 0;
 for (unsigned int i = 0; i < IX_WORKERS; i++) {
  pthread_join(threads[i], NULL); reads += w[i].reads; mismatches += w[i].mismatches;
  completed += w[i].completed;
  if (w[i].error) error = w[i].error;
 }
 uint64_t elapsed = now_ns() - begin;
 if (oracle_mode && !error && !mismatches) {
  int output = open(argv[3], O_CREAT | O_WRONLY | O_TRUNC, 0600);
  if (output < 0 || write(output, oracle, IX_QUERIES * 64) != IX_QUERIES * 64) error = EIO;
  if (output >= 0) close(output);
 }
 uint64_t p99 = 0;
 if (!oracle_mode && !error) { qsort(latency, count, sizeof(*latency), compare); p99 = latency[(count - 1) * 99 / 100]; }
 printf("{\"label\":\"%s\",\"requested\":%" PRIu64 ",\"lookups\":%" PRIu64 ",\"reads\":%" PRIu64 ",\"elapsed_ns\":%" PRIu64 ",\"lookups_per_second\":%.6f,\"p99_ns\":%" PRIu64 ",\"mismatches\":%" PRIu64 ",\"error\":%d}\n",
        oracle_mode ? "oracle" : argv[6], count, completed, reads, elapsed, (double)completed * 1e9 / elapsed, p99, mismatches, error);
 free(latency); free(oracle); close(fd);
 return error || mismatches ? 1 : 0;
}
