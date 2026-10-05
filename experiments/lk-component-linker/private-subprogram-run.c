// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic: compare the MC-lifted division fixture with native arithmetic.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

struct sample { uint64_t high, low, divisor, quotient, remainder; };
static char verifier[4 * 1024 * 1024];
static void require(int ok, const char *why)
{
    if (!ok) { fprintf(stderr, "LK_PRIVATE_RUN_FAIL %s\n", why); exit(1); }
}
int main(int argc, char **argv)
{
    setbuf(stdout, NULL);
    require(argc == 2 && sysconf(_SC_NPROCESSORS_ONLN) == 4, "object and four vCPUs");
    struct bpf_object *object = bpf_object__open_file(argv[1], NULL);
    require(object && !libbpf_get_error(object), "object open");
    struct bpf_program *program = bpf_object__next_program(object, NULL);
    require(program && !bpf_object__next_program(object, program), "one fixture program");
    require(!bpf_program__set_log_level(program, 4) &&
            !bpf_program__set_log_buf(program, verifier, sizeof(verifier)), "statistics log");
    int error = bpf_object__load(object);
    printf("LK_PRIVATE_RUN_VERIFIER_BEGIN\n%s\nLK_PRIVATE_RUN_VERIFIER_END\n", verifier);
    require(!error, "stock admission");
    struct bpf_prog_info info = {};
    unsigned info_bytes = sizeof(info);
    require(!bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &info_bytes) &&
            info.btf_id && info.nr_func_info == 2, "loaded fixture and helper BTF");
    uint64_t seed = 0x8ae765cd43;
    for (unsigned i = 0; i < 2000; ++i) {
        seed = seed * UINT64_C(6364136223846793005) + 1;
        struct sample frame = {.low = seed, .divisor = seed | 1};
        frame.high = (seed >> 3) % frame.divisor;
        __uint128_t dividend = ((__uint128_t)frame.high << 64) | frame.low;
        uint64_t quotient = dividend / frame.divisor, remainder = dividend % frame.divisor;
        LIBBPF_OPTS(bpf_test_run_opts, opts, .ctx_in = &frame, .ctx_size_in = sizeof(frame));
        int rc = bpf_prog_test_run_opts(bpf_program__fd(program), &opts);
        if (rc || opts.retval)
            fprintf(stderr, "LK_PRIVATE_INVOCATION rc=%d errno=%d retval=%u case=%u\n",
                    rc, errno, opts.retval, i);
        require(!rc && !opts.retval, "fixture invocation");
        require(frame.quotient == quotient && frame.remainder == remainder, "native arithmetic differential");
    }
    puts("LK_PRIVATE_RUN_PASS programs_loaded=1 fixture_functions=1 compared=2000 "
         "per_call_cost=unmeasured busybox_composed=0");
    bpf_object__close(object);
    return 0;
}
