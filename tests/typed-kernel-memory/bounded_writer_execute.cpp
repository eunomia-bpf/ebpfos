// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#ifdef CONSTRUCTOR_WRITER
#define WRITER constructor_writer
#define WRITER_NAME "constructor_writer"
#elif defined(GUARDED_WRITER)
#define WRITER guarded_writer
#define WRITER_NAME "guarded_writer"
#else
#define WRITER bounded_writer
#define WRITER_NAME "bounded_writer"
#endif
#ifdef NATIVE
extern "C" int WRITER(void *);
#else
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#endif
int main(int argc, char **argv) {
    if (argc != 3) return 2;
#ifndef NATIVE
    std::vector<char> log(8 << 20);
    LIBBPF_OPTS(bpf_object_open_opts, opts, .kernel_log_buf=log.data(),
                .kernel_log_size=log.size(), .kernel_log_level=4);
    auto *object=bpf_object__open_file(argv[1], &opts);
    if (libbpf_get_error(object)) return 3;
    int rc=bpf_object__load(object);
    std::ofstream("/output/execute.verifier") << log.data();
    if (rc) return 4;
    auto *program=bpf_object__find_program_by_name(object,WRITER_NAME);
    if (!program) return 5;
#endif
    FILE *file=fopen(argv[2],"rb");
    if (!file) return 6;
    unsigned cases=0;
    uint64_t data[9],before[9];
    while (fread(data,sizeof(data),1,file)==1) {
        memcpy(before,data,sizeof(data));
#ifdef NATIVE
        if (WRITER(data)) return 7;
#else
        LIBBPF_OPTS(bpf_test_run_opts, run, .ctx_in=data, .ctx_size_in=sizeof(data));
        if (bpf_prog_test_run_opts(bpf_program__fd(program),&run) || run.retval) return 7;
#endif
        unsigned selected=unsigned(before[0])&1;
        uint64_t expected[2]={before[1],before[2]};
#ifdef CONSTRUCTOR_WRITER
        expected[0]=before[0];expected[1]=0;
#elif defined(GUARDED_WRITER)
        if (before[0]) expected[selected]=before[0];
#else
        expected[selected]=0;
#endif
        if (memcmp(data,before,5*sizeof(uint64_t)) ||
            data[5]!=expected[0] || data[6]!=expected[1] ||
            data[7]!=before[3] || data[8]!=before[4]) return 8;
        printf("ARRAY,%u,%u,%llu,%llu,%llu,%llu\n",cases,selected,
               (unsigned long long)data[5],(unsigned long long)data[6],
               (unsigned long long)data[7],(unsigned long long)data[8]);
        ++cases;
    }
    if (ferror(file)) return 9;
    printf("CASES %u\n",cases);
    return 0;
}
