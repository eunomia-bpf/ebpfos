// SPDX-License-Identifier: GPL-2.0-only
// Execute the compiler-emitted return leaf with the stock verifier and JIT.
#include <bpf/bpf.h>
struct bpf_ebpfos_field_access;
#include <bpf/libbpf.h>
#include <stdio.h>
int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    struct bpf_object *object = bpf_object__open_file(argv[1], NULL);
    if (libbpf_get_error(object)) return 1;
    struct bpf_program *program = bpf_object__find_program_by_name(object, "program");
    if (!program) return 1;
    bpf_program__set_flags(program, BPF_F_SLEEPABLE);
    int error = bpf_object__load(object);
    printf("RETURN_LEAF_LOAD status=%d\n", error);
    if (error) return 1;
    LIBBPF_OPTS(bpf_test_run_opts, test);
    error = bpf_prog_test_run_opts(bpf_program__fd(program), &test);
    printf("RETURN_LEAF_EXECUTE status=%d retval=%u\n", error, test.retval);
    bpf_object__close(object);
    return error || test.retval;
}
