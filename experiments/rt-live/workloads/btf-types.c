// SPDX-License-Identifier: GPL-2.0-only
// Emit only requested image types for public-API BPF workload builds.
#include <stdarg.h>
#include <stdio.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
static void output(void *context, const char *format, va_list args)
{
    (void)context;
    vprintf(format, args);
}
int main(int argc, char **argv)
{
    if (argc < 3) return 2;
    struct btf *btf = btf__parse(argv[1], NULL);
    if (libbpf_get_error(btf)) return 3;
    struct btf_dump *dump = btf_dump__new(btf, output, NULL, NULL);
    if (libbpf_get_error(dump)) {btf__free(btf); return 4;}
    puts("#ifndef EBPFOS_BTF_TYPES\n#define EBPFOS_BTF_TYPES");
    int rc = 0;
    for (int i = 2; i < argc; ++i) {
        int id = btf__find_by_name(btf, argv[i]);
        if (id <= 0 || btf_dump__dump_type(dump, id)) {rc = 5; break;}
    }
    puts("#endif");
    btf_dump__free(dump);
    btf__free(btf);
    return rc;
}
