// SPDX-License-Identifier: GPL-2.0-only
// Load the existing executable form; never attach, rewrite or substitute it.
struct bpf_ebpfos_field_access;
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <stdio.h>
#include <stdlib.h>
#include "../../runtime/field_access.h"

static char log_buffer[4 * 1024 * 1024];

int main(int argc, char **argv)
{
    struct bpf_object *object;
    struct bpf_program *program;
    int error, programs = 0;

    if (argc != 2)
        return 2;
    object = bpf_object__open_file(argv[1], NULL);
    error = libbpf_get_error(object);
    if (error) {
        fprintf(stderr, "OPEN_FAIL %d\n", error);
        return 1;
    }
    bpf_object__for_each_program(program, object) {
        programs++;
        bpf_program__set_log_level(program, 1);
        bpf_program__set_log_buf(program, log_buffer, sizeof(log_buffer));
        if (getenv("E1_COMPONENT")) {
            // The typed lease is non-sleepable FENTRY. Syscall entries sleep.
            unsigned flags = 1U << 10;
            if (bpf_program__type(program) == BPF_PROG_TYPE_SYSCALL)
                flags |= BPF_F_SLEEPABLE;
            error = bpf_program__set_flags(program, flags);
            if (error) {
                fprintf(stderr, "COMPONENT_FLAGS_FAIL %d\n", error);
                bpf_object__close(object);
                return 1;
            }
        }
    }
    error = programs ? component_object_load(object, argv[1]) : -1;
    printf("VERIFIER_LOG_BEGIN\n%s\nVERIFIER_LOG_END\n", log_buffer);
    bpf_object__for_each_program(program, object)
        printf("PROGRAM %s %s fd=%d\n", bpf_program__name(program),
               error ? "FAIL" : "PASS", bpf_program__fd(program));
    printf("LOAD_RESULT %d\n", error);
    bpf_object__close(object);
    return error != 0;
}
