// SPDX-License-Identifier: GPL-2.0-only
#include "loader.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <errno.h>
#include <string.h>

/* Stock freplace permits some scalar width conversions. The component
 * contract requires equal function types, so compare those before loading.
 * Pointee layouts/versions are checked by the manifest binding stage.
 */
static int same_type(const struct btf *a, unsigned ai, const struct btf *b,
                      unsigned bi, unsigned depth)
{
    if (!ai || !bi) return ai == bi;
    if (depth > 64) return 0;
    const struct btf_type *at = btf__type_by_id(a, ai), *bt = btf__type_by_id(b, bi);
    if (!at || !bt || btf_kind(at) != btf_kind(bt)) return 0;
    switch (btf_kind(at)) {
    case BTF_KIND_INT:
        return at->size == bt->size && btf_int_encoding(at) == btf_int_encoding(bt) &&
               btf_int_bits(at) == btf_int_bits(bt) && btf_int_offset(at) == btf_int_offset(bt);
    case BTF_KIND_PTR: {
        const struct btf_type *ap = btf__type_by_id(a, at->type), *bp = btf__type_by_id(b, bt->type);
        if (ap && bp && (btf_is_struct(ap) || btf_is_union(ap)) && btf_kind(ap) == btf_kind(bp))
            return ap->size == bp->size && !strcmp(btf__name_by_offset(a, ap->name_off),
                                                  btf__name_by_offset(b, bp->name_off));
        return same_type(a, at->type, b, bt->type, depth + 1);
    }
    case BTF_KIND_CONST: case BTF_KIND_VOLATILE: case BTF_KIND_RESTRICT:
    case BTF_KIND_TYPEDEF: case BTF_KIND_TYPE_TAG:
        return !strcmp(btf__name_by_offset(a, at->name_off), btf__name_by_offset(b, bt->name_off)) &&
               same_type(a, at->type, b, bt->type, depth + 1);
    case BTF_KIND_FUNC: return same_type(a, at->type, b, bt->type, depth + 1);
    case BTF_KIND_FUNC_PROTO: {
        if (btf_vlen(at) != btf_vlen(bt) || !same_type(a, at->type, b, bt->type, depth + 1)) return 0;
        const struct btf_param *ap = btf_params(at), *bp = btf_params(bt);
        for (unsigned i = 0; i < btf_vlen(at); i++)
            if (!same_type(a, ap[i].type, b, bp[i].type, depth + 1)) return 0;
        return 1;
    }
    default: return 0; // unsupported contracts are refused, never guessed.
    }
}

static int check_prototype(const struct lk_export *export, const char *entry,
                            int target_fd, const char *symbol)
{
    struct bpf_prog_info info = {};
    unsigned size = sizeof(info);
    if (bpf_obj_get_info_by_fd(target_fd, &info, &size)) return -errno;
    if (!info.btf_id) return -ENODATA;
    struct btf *target = btf__load_from_kernel_by_id(info.btf_id);
    if (!target) return -errno;
    int error = libbpf_get_error(target);
    if (error) return error;
    const struct btf *source = bpf_object__btf(export->object);
    int ai = source ? btf__find_by_name_kind(source, entry, BTF_KIND_FUNC) : -ENOENT;
    int bi = btf__find_by_name_kind(target, symbol, BTF_KIND_FUNC);
    error = ai > 0 && bi > 0 && same_type(source, ai, target, bi, 0) ? 0 : -EPROTOTYPE;
    btf__free(target);
    return error;
}

void lk_export_close(struct lk_export *export)
{
    bpf_object__close(export->object);
    memset(export, 0, sizeof(*export));
}

int lk_export_load(struct lk_export *export, const char *path, const char *entry,
                   int target_fd, const char *symbol, char *log, size_t log_size)
{
    memset(export, 0, sizeof(*export));
    export->object = bpf_object__open_file(path, NULL);
    if (!export->object) return -errno;
    int error = libbpf_get_error(export->object);
    if (error) { export->object = NULL; return error; }
    export->program = bpf_object__find_program_by_name(export->object, entry);
    if (!export->program) { error = -ENOENT; goto fail; }
    struct bpf_program *program;
    bpf_object__for_each_program(program, export->object)
        bpf_program__set_autoload(program, program == export->program);
    bpf_program__set_type(export->program, BPF_PROG_TYPE_EXT);
    bpf_program__set_log_level(export->program, 6);
    bpf_program__set_log_buf(export->program, log, log_size);
    error = check_prototype(export, entry, target_fd, symbol);
    if (!error) error = bpf_program__set_attach_target(export->program, target_fd, symbol);
    if (!error) error = bpf_object__load(export->object);
    if (!error) return 0;
fail:
    lk_export_close(export);
    return error;
}

struct bpf_link *lk_export_bind(const struct lk_export *export, int target_fd,
                                const char *symbol)
{
    int error = check_prototype(export, bpf_program__name(export->program), target_fd, symbol);
    if (error) { errno = -error; return NULL; }
    return bpf_program__attach_freplace(export->program, target_fd, symbol);
}
