// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#ifdef NATIVE
extern "C" int argument_reader(void *);
#else
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#endif
int main(int argc, char **argv) {
    if (argc != 3) return 2;
#ifndef NATIVE
    std::vector<char> log(8 << 20);
    LIBBPF_OPTS(bpf_object_open_opts, options, .kernel_log_buf=log.data(),
        .kernel_log_size=log.size(), .kernel_log_level=2);
    auto *object = bpf_object__open_file(argv[1], &options);
    if (libbpf_get_error(object)) return 3;
    int rc = bpf_object__load(object);
    std::ofstream("/output/execute.verifier") << log.data();
    if (rc) return 4;
    if (!std::strcmp(argv[2], "--load-only")) {
        std::printf("LOAD_ONLY admitted=1 executed=0\n");
        bpf_object__close(object);
        return 0;
    }
    auto *program = bpf_object__find_program_by_name(object, "argument_reader");
    if (!program) return 5;
#endif
    FILE *input = std::fopen(argv[2], "rb");
    if (!input) return 6;
    unsigned cases = 0; uint64_t data[2];
    while (std::fread(data, sizeof(data), 1, input) == 1) {
        uint64_t value = data[0];
#ifdef NATIVE
        if (argument_reader(data)) return 7;
#else
        LIBBPF_OPTS(bpf_test_run_opts, run, .ctx_in=data, .ctx_size_in=sizeof(data));
        if (bpf_prog_test_run_opts(bpf_program__fd(program), &run) || run.retval) return 7;
#endif
        uint64_t selected = value;
#ifdef SELECTED_POINTER
        if (value & 1) selected ^= 0xd5b61fe2019a7c43ULL;
#endif
        uint64_t expected = (selected << 17) ^ (selected >> 11) ^ (selected * 33);
#ifdef RETURN_ONLY
        if (data[0] != value || data[1] != 0) return 8;
        std::printf("CHECK,%u,%llu,return=0,guard=%llu\n", cases,
            (unsigned long long)value, (unsigned long long)data[1]);
#else
        if (data[0] != value || data[1] != expected) return 8;
        std::printf("READ,%u,%llu,%llu\n", cases,
            (unsigned long long)value, (unsigned long long)data[1]);
#endif
        ++cases;
    }
    if (std::ferror(input)) return 9;
    std::printf("CASES %u\n", cases);
    return 0;
}
