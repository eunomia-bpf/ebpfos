// SPDX-License-Identifier: MIT
/* Load a source-derived restricted callback through the guest's stock verifier. */
#include <bpf/libbpf.h>
#include <stdio.h>

int main(void)
{
    struct bpf_object *object;
    struct bpf_program *program;
    int count = 0;
    int error;

    setvbuf(stdout, NULL, _IONBF, 0);
    object = bpf_object__open_file("/restricted.bpf.o", NULL);
    error = libbpf_get_error(object);
    if (error) {
        printf("M3_RESTRICTED_OPEN_FAIL error=%d\n", error);
        return 1;
    }
    bpf_object__for_each_program(program, object) {
        printf("M3_RESTRICTED_PROGRAM name=%s type=%d\n",
               bpf_program__name(program), bpf_program__type(program));
        if (bpf_program__type(program) != BPF_PROG_TYPE_RAW_TRACEPOINT)
            error = 1;
        count++;
    }
    if (!error)
        error = bpf_object__load(object);
    if (error) {
        printf("M3_RESTRICTED_LOAD_FAIL error=%d\n", error);
        bpf_object__close(object);
        return 1;
    }
    bpf_object__for_each_program(program, object) {
        printf("M3_RESTRICTED_FD name=%s fd=%d\n",
               bpf_program__name(program), bpf_program__fd(program));
        if (bpf_program__fd(program) < 0)
            error = 1;
    }
    if (!error && count)
        printf("M3_RESTRICTED_LOAD_PASS programs=%d\n", count);
    bpf_object__close(object);
    return error || count == 0;
}
