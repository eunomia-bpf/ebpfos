// SPDX-License-Identifier: GPL-2.0-only
// Stock BTF validation diagnostic, not a component execution claim.
#include <bpf/btf.h>
struct bpf_ebpfos_field_access;
#include <bpf/libbpf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char **argv)
{
    if (argc != 2 && !(argc == 3 && (!strcmp(argv[2], "--names") ||
                                    !strcmp(argv[2], "--inventory")))) return 2;
    struct btf *btf = btf__parse(argv[1], NULL);
    if (libbpf_get_error(btf)) return 1;
    if (argc == 3 && !strcmp(argv[2], "--names")) {
        printf("name\tid\ttype\n");
        for (unsigned id = 1; id < btf__type_cnt(btf); ++id) {
            const struct btf_type *type = btf__type_by_id(btf, id);
            if (btf_is_var(type)) printf("%s\t%u\t%u\n",
                    btf__name_by_offset(btf, type->name_off), id, type->type);
        }
        btf__free(btf);
        return 0;
    }
    unsigned variables = 0, sections = 0, overlaps = 0;
    for (unsigned id = 1; id < btf__type_cnt(btf); ++id) {
        const struct btf_type *type = btf__type_by_id(btf, id);
        variables += btf_is_var(type);
        if (!btf_is_datasec(type)) continue;
        ++sections;
        const struct btf_var_secinfo *values = btf_var_secinfos(type);
        unsigned end = 0, previous = 0;
        for (unsigned index = 0; index < btf_vlen(type); ++index) {
            if (values[index].offset < end) {
                ++overlaps;
                fprintf(stderr, "BTF_OVERLAP section=%s variable=%s offset=%u previous_end=%u previous=%s\n",
                        btf__name_by_offset(btf, type->name_off),
                        btf__name_by_offset(btf, btf__type_by_id(btf, values[index].type)->name_off),
                        values[index].offset, end,
                        btf__name_by_offset(btf, btf__type_by_id(btf, previous)->name_off));
            }
            end = values[index].offset + values[index].size;
            previous = values[index].type;
        }
    }
    printf("BTF_INVENTORY types=%u variables=%u sections=%u overlaps=%u\n",
           btf__type_cnt(btf) - 1, variables, sections, overlaps);
    if (argc == 3) {
        btf__free(btf);
        return overlaps ? 1 : 0;
    }
    int error = btf__load_into_kernel(btf);
    printf("BTF_STOCK_LOAD status=%d\n", error);
    btf__free(btf);
    return error ? 1 : 0;
}
