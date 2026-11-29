// SPDX-License-Identifier: GPL-2.0-only
// Bootstrap/compiler use of libbpf's standard BPF static linker.
#include <bpf/libbpf.h>
#include <cstdio>

int main(int argc, char **argv)
{
 if (argc < 4) { fprintf(stderr, "usage: elf-link OUTPUT.o INPUT.o INPUT.o ...\n"); return 2; }
 auto *linker = bpf_linker__new(argv[1], nullptr);
 if (libbpf_get_error(linker)) return 1;
 int error = 0;
 for (int i = 2; i < argc && !error; ++i) error = bpf_linker__add_file(linker, argv[i], nullptr);
 if (!error) error = bpf_linker__finalize(linker);
 bpf_linker__free(linker);
 return error ? 1 : 0;
}
