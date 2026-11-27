/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef UC1_BLOCK_INDEX_FORMAT_H
#define UC1_BLOCK_INDEX_FORMAT_H
#include <stdint.h>
#define IX_BLOCK 4096U
#define IX_FANOUT 16U
#define IX_LEVELS 5U
#define IX_LEAF_KEYS 32U
#define IX_KEYS (65536ULL * IX_LEAF_KEYS)
#define IX_NODES 69905ULL
#define IX_QUERIES 4096U
#define IX_WORKERS 4U
#define IX_MAGIC 0x5543314254524545ULL
#define IX_ALIAS_BASE (IX_NODES + 1ULL)
struct ix_record { uint64_t key; unsigned char value[64]; };
struct ix_branch { uint64_t end_key, sector; };
struct ix_header {
 uint64_t magic;
 uint32_t level, count;
 uint64_t first_key, query_key, query_root, next_leaf;
 unsigned char reserved[16];
};
struct ix_node {
 struct ix_header h;
 union {
  struct ix_branch branch[IX_FANOUT];
  struct ix_record record[IX_LEAF_KEYS];
  unsigned char padding[IX_BLOCK - sizeof(struct ix_header)];
 } u;
};
_Static_assert(sizeof(struct ix_node) == IX_BLOCK, "one aligned node");
static inline uint64_t ix_query_key(unsigned int index)
{ return ((uint64_t)index * 104729ULL + 17ULL) % IX_KEYS; }
#endif
