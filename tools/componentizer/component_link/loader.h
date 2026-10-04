/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef LK_LOADER_H
#define LK_LOADER_H
#include <stddef.h>
#include <bpf/libbpf.h>
/* Manifest symbol/prototype/type-version binding must precede this operation.
 * The stock verifier also checks the actual object-to-target BTF signature.
 * One loaded extension can be attached to several compatible target stubs.
 */
struct lk_export {
    struct bpf_object *object;
    struct bpf_program *program;
};
int lk_export_load(struct lk_export *export, const char *path, const char *entry,
                   int target_fd, const char *symbol, char *log, size_t log_size);
struct bpf_link *lk_export_bind(const struct lk_export *export, int target_fd,
                                const char *symbol);
void lk_export_close(struct lk_export *export);
#endif
