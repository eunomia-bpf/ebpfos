/* SPDX-License-Identifier: GPL-2.0-only */
/* Real ELF import/definition controls; only the negative declaration reorders. */
struct shared_cell {
#ifdef RT_GLOBAL_REORDER
 unsigned int second,first;
#else
 unsigned int first,second;
#endif
};
#ifdef RT_GLOBAL_PROVIDER
struct shared_cell shared_cell;
#else
extern struct shared_cell shared_cell;
__attribute__((section("syscall"),used)) int global_reader(void *unused)
{ (void)unused;return shared_cell.first; }
#endif
