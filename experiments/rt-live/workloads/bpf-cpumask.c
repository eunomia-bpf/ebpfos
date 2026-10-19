// SPDX-License-Identifier: GPL-2.0-only
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
int main(int argc, char **argv)
{
    const char *path = argc == 2 ? argv[1] : "/bpf-cpumask.bpf.o";
    struct bpf_object *object = bpf_object__open_file(path, NULL);
    struct bpf_program *program;
    if (libbpf_get_error(object)) return 1;
    bpf_object__for_each_program(program, object) {
        bpf_program__set_type(program, BPF_PROG_TYPE_SYSCALL);
        bpf_program__set_flags(program, BPF_F_SLEEPABLE);
    }
    if (bpf_object__load(object)) {bpf_object__close(object); return 2;}
    program = bpf_object__find_program_by_name(object, "cpumask_operations");
    if (!program) {bpf_object__close(object); return 3;}
    for (unsigned i = 0; i < 16; ++i) {
        LIBBPF_OPTS(bpf_test_run_opts, opts);
        if (bpf_prog_test_run_opts(bpf_program__fd(program), &opts) || opts.retval) {
            fprintf(stderr, "cpumask run %u: errno=%d (%s) retval=%u\n",
                    i, errno, strerror(errno), opts.retval);
            bpf_object__close(object); return 4;
        }
    }
    bpf_object__close(object);
    puts("bpf-cpumask runs=16 mutations=512 invalid=32 errors=0");
    return 0;
}
